"""HF200: integracao offline com exportacoes inteiramente ficticias."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tarfile
import tempfile
import unittest

SCRIPT = Path(__file__).parent / "scripts" / "preparar_pacotes_backup_hf200.py"
sp = importlib.util.spec_from_file_location("preparar_pacotes_backup_hf200", SCRIPT)
mod = importlib.util.module_from_spec(sp)
sp.loader.exec_module(mod)

SCRIPT196 = Path(__file__).parent / "scripts" / "empacotar_backup_privado_hf196.py"
sp196 = importlib.util.spec_from_file_location("empacotar_backup_privado_hf196", SCRIPT196)
hf196 = importlib.util.module_from_spec(sp196)
sp196.loader.exec_module(hf196)


class IntegracaoHF200(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        raiz = Path(self.t.name)
        self.db = raiz / "sql"
        self.storage = raiz / "storage"
        self.saida = raiz / "pacotes"
        for p in (self.db, self.storage, self.saida):
            p.mkdir(mode=0o700)
        for nome in mod.SQL:
            p = self.db / nome
            p.write_bytes((nome + " ficticio").encode())
            p.chmod(0o600)
        self.objeto = self.storage / "dado.bin"
        self.objeto.write_bytes(b"imagens totalmente ficticias")
        self.objeto.chmod(0o600)
        self.indice = self.storage / "inventario_storage.json"
        self.documento = {"versao": 1, "buckets": ["a", "b"], "objetos": [
            {"bucket": "a", "nome": "clientes/foto.png",
             "arquivo_local": str(self.objeto),
             "bytes": self.objeto.stat().st_size,
             "sha256": hashlib.sha256(self.objeto.read_bytes()).hexdigest()}
        ]}
        self.salvar()

    def salvar(self):
        self.indice.write_text(json.dumps(self.documento), encoding="utf-8")
        self.indice.chmod(0o600)

    def gerar(self, executar=False):
        return mod.preparar_pacotes_hf200(
            self.db, self.indice, self.saida, app_rows=5, executar=executar)

    def test_dry_run_nao_grava_nem_contata_rede(self):
        r = self.gerar()
        self.assertTrue(r["entradas_conferidas"])
        self.assertFalse(r["pacotes_criados"])
        self.assertFalse(r["backup_completo"])
        self.assertFalse(list(self.saida.iterdir()))

    def test_pacotes_sql_storage_e_especificacao_compativel_hf196(self):
        r = self.gerar(executar=True)
        self.assertTrue(r["pacotes_criados"])
        self.assertEqual(r["pacotes"], 3)
        self.assertFalse(r["restauracao_comprovada"])
        with tarfile.open(self.saida / "postgres.tar") as tar:
            self.assertEqual(set(tar.getnames()), set(mod.SQL))
            self.assertEqual(tar.extractfile("data.sql").read(), b"data.sql ficticio")
        with tarfile.open(self.saida / "bucket-1.tar") as tar:
            self.assertEqual(set(tar.getnames()), {"objetos/0.bin", "indice_privado.json"})
            self.assertEqual(tar.extractfile("objetos/0.bin").read(), self.objeto.read_bytes())
            dados = json.loads(tar.extractfile("indice_privado.json").read())
            self.assertEqual(dados["bucket"], "a")
            self.assertEqual(dados["objetos"][0]["nome"], "clientes/foto.png")
        with tarfile.open(self.saida / "bucket-2.tar") as tar:
            self.assertEqual(tar.getnames(), ["indice_privado.json"])
        spec = json.loads((self.saida / "especificacao_hf196.json").read_text())
        self.assertEqual(len(spec["arquivos"]), 3)
        self.assertEqual([x["objetos"] for x in spec["arquivos"][1:]], [1, 0])
        for p in self.saida.iterdir():
            self.assertEqual(p.stat().st_mode & 0o777, 0o600)
        cifrado = self.saida.parent / "cifrado"
        cifrado.mkdir(mode=0o700)
        conf = hf196.empacotar_hf196(spec, cifrado, "age1" + "a" * 58)
        self.assertTrue(conf["escopo_local_valido"])
        self.assertFalse(conf["pacote_criado"])

    def test_hash_divergente_bloqueia_sem_criar(self):
        self.documento["objetos"][0]["sha256"] = "0" * 64
        self.salvar()
        with self.assertRaisesRegex(ValueError, "objeto_corrompido"):
            self.gerar(executar=True)
        self.assertFalse(list(self.saida.iterdir()))

    def test_rejeita_objeto_duplicado_ou_arquivo_inseguro(self):
        self.documento["objetos"].append(dict(self.documento["objetos"][0]))
        self.salvar()
        with self.assertRaisesRegex(ValueError, "objeto_duplicado"):
            self.gerar()
        self.documento["objetos"].pop()
        self.salvar()
        self.objeto.chmod(0o644)
        with self.assertRaisesRegex(ValueError, "arquivo_origem_nao_privado"):
            self.gerar()

    def test_hf255_nao_cria_pacotes_em_repositorio_git(self):
        root = Path(self.t.name) / "repo"
        root.mkdir(mode=0o700)
        (root / ".git").mkdir(mode=0o700)
        target = root / "saida"
        target.mkdir(mode=0o700)
        with self.assertRaisesRegex(ValueError, "intermediarios_em_repositorio_git"):
            mod.preparar_pacotes_hf200(
                self.db, self.indice, target, app_rows=5, executar=True)
        self.assertFalse(list(target.iterdir()))

    def test_hf255_rejeita_origem_sql_em_worktree(self):
        (self.db / ".git").write_text("gitdir: /worktree/ficticio", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "intermediarios_em_repositorio_git"):
            self.gerar(executar=True)
        self.assertFalse(list(self.saida.iterdir()))

    def test_hf255_rejeita_indice_dentro_da_saida(self):
        out = self.storage / "intermediarios"
        out.mkdir(mode=0o700)
        with self.assertRaisesRegex(ValueError, "origem_destino_sobrepostos"):
            mod.preparar_pacotes_hf200(
                self.db, self.indice, out, app_rows=5, executar=True)
        self.assertFalse(list(out.iterdir()))

    def test_hf255_rejeita_objeto_em_repositorio_git(self):
        repo = Path(self.t.name) / "repositorio-objeto"
        repo.mkdir(mode=0o700)
        (repo / ".git").mkdir(mode=0o700)
        obj = repo / "conteudo.bin"
        obj.write_bytes(b"conteudo-ficticio")
        obj.chmod(0o600)
        self.documento["objetos"][0]["arquivo_local"] = str(obj)
        self.documento["objetos"][0]["bytes"] = obj.stat().st_size
        self.documento["objetos"][0]["sha256"] = hashlib.sha256(obj.read_bytes()).hexdigest()
        self.salvar()
        with self.assertRaisesRegex(ValueError, "intermediarios_em_repositorio_git"):
            self.gerar(executar=True)
        self.assertFalse(list(self.saida.iterdir()))

    def test_preserva_destino_ocupado_e_rejeita_sql_ausente(self):
        existente = self.saida / "original"
        existente.write_bytes(b"preservar")
        with self.assertRaisesRegex(ValueError, "destino_ocupado"):
            self.gerar(executar=True)
        self.assertEqual(existente.read_bytes(), b"preservar")
        existente.unlink()
        (self.db / "roles.sql").unlink()
        with self.assertRaisesRegex(ValueError, "arquivo_origem_ilegivel"):
            self.gerar()


if __name__ == "__main__":
    unittest.main()
