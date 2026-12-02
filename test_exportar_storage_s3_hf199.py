"""HF199: cliente S3 simulado; nenhuma rede, credencial ou dado empresarial."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace

SCRIPT = Path(__file__).parent / "scripts" / "exportar_storage_s3_privado_hf199.py"
spec = importlib.util.spec_from_file_location("exportar_storage_s3_privado_hf199", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class ClienteS3Ficticio:
    def __init__(self, *, alterar=False, duplicar=False, bucket_extra=False, erro=False):
        self.chamadas = []
        self.alterar = alterar
        self.duplicar = duplicar
        self.bucket_extra = bucket_extra
        self.erro = erro

    def __call__(self, cmd, **kwargs):
        self.chamadas.append(cmd)
        assert "storage.supabase.co/storage/v1/s3" in cmd[2]
        op = cmd[4]
        if op == "list-buckets":
            nomes = ["a", "b"] + (["inesperado"] if self.bucket_extra else [])
            resposta = {"Buckets": [{"Name": n} for n in nomes]}
        elif op == "list-objects-v2":
            bucket = cmd[cmd.index("--bucket") + 1]
            token = cmd[cmd.index("--continuation-token") + 1] if "--continuation-token" in cmd else None
            if bucket == "a" and token is None:
                resposta = {"IsTruncated": True, "NextContinuationToken": "pagina2",
                             "Contents": [{"Key": "fotos/01.png", "Size": 4}]}
            elif bucket == "a":
                key = "fotos/01.png" if self.duplicar else "fotos/02.png"
                resposta = {"IsTruncated": False, "Contents": [{"Key": key, "Size": 5}]}
            else:
                resposta = {"IsTruncated": False, "Contents": []}
        elif op == "get-object":
            if self.erro:
                return SimpleNamespace(returncode=1, stdout="", stderr="secret")
            key = cmd[cmd.index("--key") + 1]
            caminho = Path(cmd[cmd.index("--key") + 2])
            dados = b"abcd" if key.endswith("01.png") else b"efghi"
            if self.alterar:
                dados += b"x"
            caminho.write_bytes(dados)
            resposta = {"ContentLength": len(dados)}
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

    def test_duas_paginas_download_e_hashes_ficticios(self):
        cli = ClienteS3Ficticio()
        r = self.executar(cli)
        self.assertTrue(r["download_executado"])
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
        self.assertEqual(sum("list-objects-v2" in c for c in cli.chamadas), 3)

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
