"""HF214 — teste de caminhos ficticios; nao carrega segredos."""
import importlib.util
from pathlib import Path
import unittest

p = Path(__file__).parent / "scripts" / "gate_artefatos_privados_hf214.py"
spec = importlib.util.spec_from_file_location("hf214", p)
hf214 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hf214)


class GateArtefatosHF214(unittest.TestCase):
    def test_py_e_documentos_publicos_permitidos(self):
        paths = ["app.py", "scripts/exemplo.py", "README.md",
                 ".github/workflows/teste.yml", "HF213_RELATORIO_PRONTIDAO.md"]
        out = hf214.auditar_nomes_rastreados(paths)
        self.assertEqual(out["arquivos_privados_detectados"], 0)

    def test_pem_bloqueado(self):
        self.assertTrue(hf214._is_private("chaves/publica.pem"))

    def test_age_bloqueado(self):
        self.assertTrue(hf214._is_private("arquivo.age"))

    def test_env_bloqueado(self):
        self.assertTrue(hf214._is_private(".env"))
        self.assertTrue(hf214._is_private(".env.production"))

    def test_secrets_bloqueado(self):
        self.assertTrue(hf214._is_private(".streamlit/secrets.toml"))

    def test_db_bloqueado(self):
        self.assertTrue(hf214._is_private("data/contabilidade.sqlite3"))

    def test_inventario_privado_bloqueado(self):
        self.assertTrue(hf214._is_private("tmp/inventarios_privados/resumo.json"))

    def test_comprovantes_bloqueados(self):
        self.assertTrue(hf214._is_private("comprovantes/pessoa.txt"))

    def test_backups_bloqueados(self):
        self.assertTrue(hf214._is_private("backups/arquivo.enc"))

    def test_traversal_bloqueado(self):
        self.assertTrue(hf214._is_private("../fora"))

    def test_relatorio_nao_imprime_caminhos(self):
        data = hf214.auditar_nomes_rastreados(
            ["comprovantes/segredo-do-cliente.pdf", "app.py"])
        self.assertEqual(data["arquivos_privados_detectados"], 1)
        self.assertNotIn("segredo-do-cliente", str(data))
        self.assertFalse(data["caminhos_ou_conteudos_publicados"])

    def test_listagem_invalida(self):
        with self.assertRaisesRegex(ValueError, "lista_invalida"):
            hf214.auditar_nomes_rastreados("nao-lista")

    def test_case_insensitive(self):
        self.assertTrue(hf214._is_private("Privado/Dados.PEM"))

    def test_arquivos_do_repo_nao_confundem_nome_criptografico(self):
        self.assertFalse(hf214._is_private("scripts/verificar_assinatura_origem_hf212.py"))
        self.assertFalse(hf214._is_private("HF212_ASSINATURA_ORIGEM.md"))


if __name__ == "__main__":
    unittest.main()
