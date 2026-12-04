"""HF196: somente dados sinteticos e simulacao de runner. Nao testa cifra age."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace

SCRIPT = Path(__file__).parent / "scripts" / "empacotar_backup_privado_hf196.py"
spec = importlib.util.spec_from_file_location("empacotar_backup_privado_hf196", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class EmpacotadorPrivadoHF196(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pasta = Path(self.tmp.name)
        self.entrada = self.pasta / "entrada"
        self.destino = self.pasta / "saida"
        self.entrada.mkdir(mode=0o700)
        self.destino.mkdir(mode=0o700)
        self.pg = self.entrada / "postgres.sql"
        self.pg.write_bytes(b"teste do banco ficticio")
        self.pg.chmod(0o600)
        self.storage = self.entrada / "storage.tar"
        self.storage.write_bytes(b"objeto ficticio")
        self.storage.chmod(0o600)
        self.spec = {"versao": 1, "arquivos": [
            {"tipo": "postgres", "id": "db",
             "arquivo_local": str(self.pg), "app_data_rows": 1},
            {"tipo": "storage", "id": "objetos",
             "arquivo_local": str(self.storage), "bucket": "teste", "objetos": 1}
        ]}
        self.recipient = "age1" + "a" * 58

    def runner_ficticio(self, cmd, *, stdin, stdout, stderr, check):
        self.assertEqual(cmd[:3], ["age", "--encrypt", "-r"])
        stdout.write(b"simulacao-invalida-de-cifra:" + stdin.read())
        return SimpleNamespace(returncode=0)

    def empacotar(self, **kwargs):
        return mod.empacotar_hf196(
            self.spec, self.destino, self.recipient,
            executar=kwargs.get("executar", False),
            runner=kwargs.get("runner", self.runner_ficticio),
        )

    def test_dry_run_sem_criar_arquivos(self):
        r = self.empacotar()
        self.assertTrue(r["escopo_local_valido"])
        self.assertFalse(r["pacote_criado"])
        self.assertFalse(list(self.destino.iterdir()))

    def test_gera_manifesto_e_arquivos_ficticios_sem_restauracao(self):
        r = self.empacotar(executar=True)
        self.assertTrue(r["pacote_criado"])
        self.assertFalse(r["restauracao_comprovada"])
        self.assertFalse(r["autenticidade_manifesto_comprovada"])
        m = json.loads((self.destino / "manifesto.json").read_text(encoding="utf-8"))
        self.assertEqual({it["tipo"] for it in m["arquivos"]}, {"postgres", "storage"})
        self.assertEqual(len(m["arquivos"]), 2)
        for it in m["arquivos"]:
            arquivo = self.destino / it["arquivo"]
            self.assertEqual(arquivo.stat().st_mode & 0o777, 0o600)
            self.assertEqual(arquivo.stat().st_size, it["bytes"])
        self.assertTrue(self.pg.exists())
        self.assertTrue(self.storage.exists())

    def test_rejeita_pasta_publica_e_arquivos_abertos(self):
        self.pg.chmod(0o644)
        with self.assertRaisesRegex(ValueError, "arquivo_nao_privado"):
            self.empacotar()
        self.pg.chmod(0o600)
        self.destino.chmod(0o755)
        with self.assertRaisesRegex(ValueError, "destino_inseguro"):
            self.empacotar()

    def test_rejeita_destino_com_conteudo_ou_duplicate_bucket(self):
        (self.destino / "preexistente").write_text("preservar")
        with self.assertRaisesRegex(ValueError, "destino_inseguro"):
            self.empacotar(executar=True)
        self.assertEqual((self.destino / "preexistente").read_text(), "preservar")
        (self.destino / "preexistente").unlink()
        self.spec["arquivos"][1]["bucket"] = "x"
        self.spec["arquivos"].append(dict(self.spec["arquivos"][1], id="outro"))
        with self.assertRaisesRegex(ValueError, "bucket_invalido"):
            self.empacotar()

    def test_hf256_bloqueia_destino_dentro_git(self):
        repo = self.pasta / "repo"
        repo.mkdir(mode=0o700)
        (repo / ".git").mkdir(mode=0o700)
        saida = repo / "cifrado"
        saida.mkdir(mode=0o700)
        with self.assertRaisesRegex(ValueError, "destino_em_repositorio_git"):
            mod.empacotar_hf196(self.spec, saida, self.recipient,
                               executar=True, runner=self.runner_ficticio)
        self.assertFalse(list(saida.iterdir()))

    def test_hf256_bloqueia_origem_em_worktree(self):
        (self.entrada / ".git").write_text("gitdir: /simulado", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "origem_em_repositorio_git"):
            self.empacotar(executar=True)
        self.assertFalse(list(self.destino.iterdir()))

    def test_hf256_bloqueia_arquivos_iguais_via_hardlink(self):
        import os
        self.storage.unlink()
        os.link(self.pg, self.storage)
        with self.assertRaisesRegex(ValueError, "arquivo_fisico_duplicado"):
            self.empacotar(executar=True)
        self.assertFalse(list(self.destino.iterdir()))

    def test_hf256_bloqueia_destino_dentro_pasta_de_origem(self):
        saida = self.entrada / "cifrados"
        saida.mkdir(mode=0o700)
        with self.assertRaisesRegex(ValueError, "origem_destino_sobrepostos"):
            mod.empacotar_hf196(self.spec, saida, self.recipient,
                               executar=True, runner=self.runner_ficticio)
        self.assertFalse(list(saida.iterdir()))

    def test_hf256_nao_impede_cifragem_local_com_arquivos_distintos(self):
        resultado = self.empacotar(executar=True)
        self.assertTrue(resultado["pacote_criado"])
        self.assertFalse(resultado["restauracao_comprovada"])

    def test_falha_na_cifragem_limpa_apenas_saidas(self):
        def falhar(cmd, *, stdin, stdout, stderr, check):
            stdout.write(b"parcial")
            return SimpleNamespace(returncode=1)
        with self.assertRaisesRegex(ValueError, "falha_na_cifragem"):
            self.empacotar(executar=True, runner=falhar)
        self.assertFalse(list(self.destino.iterdir()))
        self.assertTrue(self.pg.exists())
        self.assertTrue(self.storage.exists())


if __name__ == "__main__":
    unittest.main()
