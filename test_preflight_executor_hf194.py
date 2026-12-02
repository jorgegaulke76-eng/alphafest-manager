"""HF194: hardening do executor privado com arquivos ficticios."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).parent / "scripts" / "gerar_inventario_backup_hf193.py"
spec = importlib.util.spec_from_file_location("gerar_inventario_backup_hf193", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


@unittest.skipUnless(os.name == "posix", "Permissoes POSIX exigidas")
class PreflightPrivadoHF194(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pasta = Path(self.tmp.name)
        self.relatorio = self.pasta / "relatorio.json"
        self.objeto = self.pasta / "arquivo.bin"
        self.objeto.write_bytes(b"apenas bytes ficticios")
        self.objeto.chmod(0o600)
        self.dados = {"versao": 1, "tabelas": [{"nome": "public.teste", "linhas": 1}],
                      "buckets": ["privado"], "objetos": [{
                          "bucket": "privado", "nome": "arquivo.bin",
                          "arquivo_local": str(self.objeto)}]}
        self.salvar()

    def salvar(self):
        self.relatorio.write_text(json.dumps(self.dados), encoding="utf-8")
        self.relatorio.chmod(0o600)

    def gerar(self, saida="inventario.json"):
        return mod.gerar_inventario_hf193(
            self.relatorio, self.pasta / saida, papel="origem",
            snapshot="a" * 64, chave=bytes(range(32)),
        )

    def test_arquivos_privados_geram_inventario_sem_nomes(self):
        resultado = self.gerar()
        self.assertTrue(resultado["inventario_gerado"])
        self.assertFalse(resultado["restauracao_comprovada"])
        inventario = self.pasta / "inventario.json"
        self.assertEqual(inventario.stat().st_mode & 0o777, 0o600)
        self.assertNotIn("arquivo.bin", inventario.read_text(encoding="utf-8"))

    def test_relatorio_legivel_por_terceiros_e_recusado(self):
        self.relatorio.chmod(0o644)
        with self.assertRaisesRegex(ValueError, "relatorio_nao_privado"):
            self.gerar()
        self.assertFalse((self.pasta / "inventario.json").exists())

    def test_arquivo_do_storage_legivel_por_terceiros_e_recusado(self):
        self.objeto.chmod(0o644)
        with self.assertRaisesRegex(ValueError, "objeto_nao_privado"):
            self.gerar()
        self.assertFalse((self.pasta / "inventario.json").exists())

    def test_arquivo_do_storage_em_pasta_publica_e_recusado(self):
        sub = self.pasta / "publica"
        sub.mkdir(mode=0o755)
        arquivo = sub / "arquivo.bin"
        arquivo.write_bytes(b"conteudo ficticio")
        arquivo.chmod(0o600)
        self.dados["objetos"][0]["arquivo_local"] = str(arquivo)
        self.salvar()
        with self.assertRaisesRegex(ValueError, "pasta_objeto_nao_privada"):
            self.gerar()

    def test_relatorio_link_nao_aceito(self):
        alvo = self.pasta / "relatorio-real.json"
        self.relatorio.rename(alvo)
        self.relatorio.symlink_to(alvo)
        with self.assertRaisesRegex(ValueError, "relatorio_invalido"):
            self.gerar()

    def test_nao_sobrescrever_destino(self):
        saida = self.pasta / "inventario.json"
        saida.write_text("existente", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "destino_ja_existe"):
            self.gerar()
        self.assertEqual(saida.read_text(encoding="utf-8"), "existente")


if __name__ == "__main__":
    unittest.main()
