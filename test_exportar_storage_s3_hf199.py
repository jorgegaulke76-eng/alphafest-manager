"""HF199/HF203: cliente S3 fictício com duas listagens, ETag e mudanças."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

SCRIPT = Path(__file__).parent / "scripts" / "exportar_storage_s3_privado_hf199.py"
spec = importlib.util.spec_from_file_location("exportar_storage_s3_privado_hf199", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class ClienteS3Ficticio:
    def __init__(self, *, alterar=False, duplicar=False, bucket_extra=False,
                 erro=False, mudou=False, removido=False, novo=False,
                 etag_download_errado=False):
        self.chamadas = []
        self.alterar, self.duplicar, self.bucket_extra, self.erro = alterar, duplicar, bucket_extra, erro
        self.mudou, self.removido, self.novo = mudou, removido, novo
        self.etag_download_errado = etag_download_errado
        self.listagens_a = 0
        self.buckets_passes = 0

    def __call__(self, cmd, **kwargs):
        self.chamadas.append(cmd)
        assert "storage.supabase.co/storage/v1/s3" in cmd[2]
        op = cmd[4]
        if op == "list-buckets":
            self.buckets_passes += 1
            nomes = ["a", "b"] + (["inesperado"] if self.bucket_extra else [])
            resposta = {"Buckets": [{"Name": n} for n in nomes]}
        elif op == "list-objects-v2":
            bucket = cmd[cmd.index("--bucket") + 1]
            token = cmd[cmd.index("--continuation-token") + 1] if "--continuation-token" in cmd else None
            if bucket == "a" and token is None:
                self.listagens_a += 1
                if self.removido and self.listagens_a == 2:
                    resposta = {"IsTruncated": False, "Contents": []}
                else:
                    etag = '"etag-mudou"' if self.mudou and self.listagens_a == 2 else '"etag-01"'
                    resposta = {"IsTruncated": True, "NextContinuationToken": "pagina2",
                                "Contents": [{"Key": "fotos/01.png", "Size": 4,
                                               "ETag": etag,
                                               "LastModified": "2026-12-02T00:00:00Z"}]}
            elif bucket == "a":
                key = "fotos/01.png" if self.duplicar else "fotos/02.png"
                resposta = {"IsTruncated": False, "Contents": [
                    {"Key": key, "Size": 5, "ETag": '"etag-02"',
                     "LastModified": "2026-12-02T00:00:00Z"},
                    *([{"Key": "fotos/03.png", "Size": 2, "ETag": '"etag-03"',
                         "LastModified": "2026-12-02T00:00:00Z"}]
                      if self.novo and self.listagens_a == 2 else [])
                ]}
            else:
                resposta = {"IsTruncated": False, "Contents": []}
        elif op == "get-object":
            if self.erro:
                return SimpleNamespace(returncode=1, stdout="", stderr="private error")
            key = cmd[cmd.index("--key") + 1]
            path = Path(cmd[cmd.index("--if-match") + 2])
            expected_etag = '"etag-01"' if key.endswith("01.png") else '"etag-02"'
            assert cmd[cmd.index("--if-match") + 1] == expected_etag
            dados = b"abcd" if key.endswith("01.png") else b"efghi"
            if self.alterar:
                dados += b"x"
            path.write_bytes(dados)
            resposta = {"ContentLength": len(dados),
                        "ETag": '"errado"' if self.etag_download_errado else expected_etag}
        else:
            raise AssertionError("Comando S3 inesperado")
        return SimpleNamespace(returncode=0, stdout=json.dumps(resposta), stderr="")


class ExportarStorageHF199(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name) / "privado"
        self.dir.mkdir(mode=0o700)
        self.ref = "a" * 20

    def executar(self, cli, executar=True, buckets=None):
        return mod.exportar_storage_hf199(
            self.ref, buckets or ["a", "b"], self.dir,
            executar=executar, executor=cli,
        )

    def test_dry_run_nao_conecta_nem_escreve(self):
        cli = ClienteS3Ficticio()
        r = self.executar(cli, executar=False)
        self.assertFalse(r["download_executado"])
        self.assertFalse(cli.chamadas)
        self.assertFalse(list(self.dir.iterdir()))

    def test_duas_paginas_duas_passagens_download_e_hashes(self):
        cli = ClienteS3Ficticio()
        r = self.executar(cli)
        self.assertTrue(r["download_executado"])
        self.assertTrue(r["comparacao_duas_listagens"])
        self.assertFalse(r["snapshot_transacional_comprovado"])
        self.assertEqual(r["objetos_copiados"], 2)
        self.assertEqual(r["buckets_copiados"], 2)
        self.assertFalse(r["backup_completo"])
        self.assertFalse(r["restauracao_comprovada"])
        registro = json.loads((self.dir / "inventario_storage.json").read_text(encoding="utf-8"))
        self.assertEqual([x["nome"] for x in registro["objetos"]], ["fotos/01.png", "fotos/02.png"])
        for obj in registro["objetos"]:
            p = Path(obj["arquivo_local"])
            self.assertEqual(p.stat().st_mode & 0o777, 0o600)
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(), obj["sha256"])
        self.assertEqual(sum("list-objects-v2" in c for c in cli.chamadas), 6)
        self.assertEqual(cli.buckets_passes, 2)

    def test_objeto_alterado_na_copia_aborta_e_limpa(self):
        with self.assertRaisesRegex(ValueError, "tamanho_divergente"):
            self.executar(ClienteS3Ficticio(alterar=True))
        self.assertFalse(list(self.dir.iterdir()))

    def test_duplicado_na_paginacao_aborta_e_limpa(self):
        with self.assertRaisesRegex(ValueError, "objeto_duplicado"):
            self.executar(ClienteS3Ficticio(duplicar=True))
        self.assertFalse(list(self.dir.iterdir()))

    def test_bucket_extra_aborta_sem_download(self):
        cli = ClienteS3Ficticio(bucket_extra=True)
        with self.assertRaisesRegex(ValueError, "cobertura_buckets_divergente"):
            self.executar(cli)
        self.assertEqual(len(cli.chamadas), 1)
        self.assertFalse(list(self.dir.iterdir()))

    def test_falha_remota_nao_deixa_parciais(self):
        with self.assertRaisesRegex(ValueError, "erro_storage_s3"):
            self.executar(ClienteS3Ficticio(erro=True))
        self.assertFalse(list(self.dir.iterdir()))

    def test_etag_download_diferente_bloqueia(self):
        with self.assertRaisesRegex(ValueError, "etag_download_divergente"):
            self.executar(ClienteS3Ficticio(etag_download_errado=True))
        self.assertFalse(list(self.dir.iterdir()))

    def test_etag_modificado_entre_listagens_bloqueia(self):
        with self.assertRaisesRegex(ValueError, "inventario_storage_mudou"):
            self.executar(ClienteS3Ficticio(mudou=True))
        self.assertFalse(list(self.dir.iterdir()))

    def test_arquivo_removido_entre_listagens_bloqueia(self):
        with self.assertRaisesRegex(ValueError, "inventario_storage_mudou"):
            self.executar(ClienteS3Ficticio(removido=True))
        self.assertFalse(list(self.dir.iterdir()))

    def test_arquivo_adicionado_entre_listagens_bloqueia(self):
        with self.assertRaisesRegex(ValueError, "inventario_storage_mudou"):
            self.executar(ClienteS3Ficticio(novo=True))
        self.assertFalse(list(self.dir.iterdir()))

    def test_hf254_rejeita_destino_dentro_de_repositorio_git(self):
        raiz_git = Path(self.tmp.name) / "repo"
        raiz_git.mkdir(mode=0o700)
        (raiz_git / ".git").mkdir(mode=0o700)
        destino = raiz_git / "saida"
        destino.mkdir(mode=0o700)
        cli = ClienteS3Ficticio()
        with self.assertRaisesRegex(ValueError, "destino_em_repositorio_git"):
            mod.exportar_storage_hf199(
                self.ref, ["a", "b"], destino, executar=True, executor=cli,
            )
        self.assertEqual(cli.chamadas, [])
        self.assertFalse(list(destino.iterdir()))

    def test_hf254_rejeita_git_em_worktree_com_arquivo(self):
        raiz_git = Path(self.tmp.name) / "worktree"
        raiz_git.mkdir(mode=0o700)
        (raiz_git / ".git").write_text("gitdir: /exemplo/ficticio", encoding="utf-8")
        destino = raiz_git / "saida"
        destino.mkdir(mode=0o700)
        with self.assertRaisesRegex(ValueError, "destino_em_repositorio_git"):
            mod.exportar_storage_hf199(
                self.ref, ["a", "b"], destino, executar=False,
            )

    def test_hf254_espaco_insuficiente_impede_get_object(self):
        cli = ClienteS3Ficticio()
        with patch.object(mod.shutil, "disk_usage", return_value=SimpleNamespace(
            total=100, used=100, free=0
        )):
            with self.assertRaisesRegex(ValueError, "espaco_insuficiente_storage"):
                self.executar(cli)
        self.assertTrue(any("list-objects-v2" in cmd for cmd in cli.chamadas))
        self.assertFalse(any("get-object" in cmd for cmd in cli.chamadas))
        self.assertFalse(list(self.dir.iterdir()))

    def test_hf254_reserva_margem_antes_download(self):
        cli = ClienteS3Ficticio()
        with patch.object(mod.shutil, "disk_usage", return_value=SimpleNamespace(
            total=100000000, used=0, free=64 * 1024 * 1024
        )):
            with self.assertRaisesRegex(ValueError, "espaco_insuficiente_storage"):
                self.executar(cli)
        self.assertFalse(any("get-object" in cmd for cmd in cli.chamadas))
        self.assertFalse(list(self.dir.iterdir()))

    def test_rejeita_destino_ocupado_ou_bucket_repetido(self):
        (self.dir / "preexistente").write_text("manter")
        with self.assertRaisesRegex(ValueError, "destino_nao_privado_ou_ocupado"):
            self.executar(ClienteS3Ficticio())
        self.assertEqual((self.dir / "preexistente").read_text(), "manter")
        (self.dir / "preexistente").unlink()
        with self.assertRaisesRegex(ValueError, "buckets_invalidos"):
            self.executar(ClienteS3Ficticio(), buckets=["a", "a"])


if __name__ == "__main__":
    unittest.main()
