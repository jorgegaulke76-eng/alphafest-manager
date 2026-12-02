"""HF193: entrada ficticia privada, sem rede, sem dados ou chaves reais."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).parent / "scripts" / "gerar_inventario_backup_hf193.py"
spec = importlib.util.spec_from_file_location("gerar_inventario_backup_hf193", SCRIPT)
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)

COMP = Path(__file__).parent / "scripts" / "comparar_inventarios_backup_hf192.py"
spec_cmp = importlib.util.spec_from_file_location("comparar_inventarios_backup_hf192", COMP)
comparador = importlib.util.module_from_spec(spec_cmp)
spec_cmp.loader.exec_module(comparador)


class GeradorInventarioHF193(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.p = Path(self.tmp.name)
        self.arquivo_objeto = self.p / "imagem.bin"
        self.arquivo_objeto.write_bytes(b"conteudo de teste gerado localmente")
        self.arquivo_objeto.chmod(0o600)
        self.relatorio = self.p / "relatorio.json"
        self.dados = {
            "versao": 1, "tabelas": [{"nome": "public.teste", "linhas": 2}],
            "buckets": ["privado"], "objetos": [
                {"bucket": "privado", "nome": "aniversario/imagem.png",
                 "arquivo_local": str(self.arquivo_objeto)},
            ],
        }
        self.chave = bytes(range(32))
        self.snapshot = "1" * 64
        self.salvar()

    def salvar(self):
        self.relatorio.write_text(json.dumps(self.dados), encoding="utf-8")
        self.relatorio.chmod(0o600)

    def gerar(self, nome, papel):
        destino = self.p / nome
        resultado = gen.gerar_inventario_hf193(
            self.relatorio, destino, papel=papel, snapshot=self.snapshot, chave=self.chave
        )
        return destino, resultado

    def test_geracao_compatibilidade_com_hf192(self):
        origem, r = self.gerar("origem.json", "origem")
        copia, _ = self.gerar("copia.json", "copia")
        self.assertEqual(r["objetos"], 1)
        self.assertFalse(r["restauracao_comprovada"])
        a = comparador.comparar_inventarios_hf192(origem, copia, tabelas=1, buckets=1, objetos=1)
        self.assertTrue(a["inventarios_iguais"])
        self.assertFalse(a["restauracao_comprovada"])

    def test_nao_revela_nomes_ou_caminhos_em_saida(self):
        arquivo, _ = self.gerar("origem.json", "origem")
        texto = arquivo.read_text(encoding="utf-8")
        for segredo in ("public.teste", "privado", "aniversario/imagem.png", str(self.arquivo_objeto)):
            self.assertNotIn(segredo, texto)
        self.assertEqual(arquivo.stat().st_mode & 0o777, 0o600)

    def test_mudanca_em_bytes_e_detectada(self):
        origem, _ = self.gerar("origem.json", "origem")
        self.arquivo_objeto.write_bytes(b"arquivo modificado")
        copia, _ = self.gerar("copia.json", "copia")
        a = comparador.comparar_inventarios_hf192(origem, copia, tabelas=1, buckets=1, objetos=1)
        self.assertIn("conteudo_ou_tamanho_divergente", a["erros"])

    def test_rejeita_duplicatas_e_bucket_inexistente(self):
        self.dados["objetos"].append(copy.deepcopy(self.dados["objetos"][0]))
        self.salvar()
        with self.assertRaisesRegex(ValueError, "identificador_duplicado"):
            self.gerar("destino.json", "origem")
        self.assertFalse((self.p / "destino.json").exists())
        self.dados["objetos"][1]["bucket"] = "outro"
        self.salvar()
        with self.assertRaisesRegex(ValueError, "objeto_invalido"):
            self.gerar("destino.json", "origem")

    def test_nao_sobrescreve_e_rejeita_symlink(self):
        self.gerar("destino.json", "origem")
        with self.assertRaisesRegex(ValueError, "destino_ja_existe"):
            self.gerar("destino.json", "origem")
        self.dados["objetos"][0]["arquivo_local"] = str(self.p / "link.bin")
        (self.p / "link.bin").symlink_to(self.arquivo_objeto)
        self.salvar()
        with self.assertRaisesRegex(ValueError, "objeto_link_inseguro"):
            self.gerar("novo.json", "copia")

    def test_rejeita_chave_ou_snapshot_invalidos(self):
        with self.assertRaisesRegex(ValueError, "chave_invalida"):
            gen.gerar_inventario_hf193(self.relatorio, self.p / "x.json",
                                      papel="origem", snapshot=self.snapshot, chave=b"curta")
        with self.assertRaisesRegex(ValueError, "parametros_invalidos"):
            gen.gerar_inventario_hf193(self.relatorio, self.p / "x.json",
                                      papel="origem", snapshot="invalid", chave=self.chave)

    def test_rejeita_pasta_nao_privada(self):
        sub = self.p / "inseguro"
        sub.mkdir(mode=0o755)
        with self.assertRaisesRegex(ValueError, "diretorio_nao_privado"):
            gen.gerar_inventario_hf193(self.relatorio, sub / "saida.json",
                                      papel="origem", snapshot=self.snapshot, chave=self.chave)


if __name__ == "__main__":
    unittest.main()
