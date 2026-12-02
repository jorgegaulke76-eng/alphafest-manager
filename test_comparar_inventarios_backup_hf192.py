"""HF192 - inventarios ficticios somente em memoria e arquivos temporarios."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).parent / "scripts" / "comparar_inventarios_backup_hf192.py"
spec = importlib.util.spec_from_file_location("comparar_inventarios_backup_hf192", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def digito(caractere):
    return caractere * 64


class CompararInventariosHF192(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        raiz = Path(self.temp.name)
        self.origem = raiz / "origem.json"
        self.copia = raiz / "copia.json"
        self.itens = [
            {"tipo": "tabela", "id_hmac": digito("a"), "linhas": 45},
            {"tipo": "tabela", "id_hmac": digito("b"), "linhas": 1211},
            {"tipo": "bucket", "id_hmac": digito("c")},
            {"tipo": "bucket", "id_hmac": digito("d")},
            {"tipo": "objeto", "id_hmac": digito("e"), "bucket_hmac": digito("c"),
             "bytes": 800, "sha256": digito("1")},
            {"tipo": "objeto", "id_hmac": digito("f"), "bucket_hmac": digito("d"),
             "bytes": 150, "sha256": digito("2")},
        ]
        self.salvar()

    def salvar(self, alteracao=None, origem=None, copia=None):
        origem_items = copy.deepcopy(self.itens) if origem is None else origem
        copia_items = copy.deepcopy(self.itens) if copia is None else copia
        if alteracao is not None:
            alteracao(copia_items)
        self.origem.write_text(json.dumps({"versao": 1, "papel": "origem",
                                            "snapshot": digito("0"), "itens": origem_items}), encoding="utf-8")
        self.copia.write_text(json.dumps({"versao": 1, "papel": "copia",
                                          "snapshot": digito("0"), "itens": copia_items}), encoding="utf-8")

    def conferir(self, **kw):
        return mod.comparar_inventarios_hf192(
            self.origem, self.copia, tabelas=kw.get("tabelas", 2),
            buckets=kw.get("buckets", 2), objetos=kw.get("objetos", 2),
        )

    def test_iguais_com_dados_ficticios_nao_comprovam_restauracao(self):
        r = self.conferir()
        self.assertTrue(r["inventarios_iguais"])
        self.assertFalse(r["restauracao_comprovada"])
        self.assertEqual(r["tabelas_conferidas"], 2)

    def test_mesma_quantidade_mas_objeto_trocado_e_detectado(self):
        self.salvar(alteracao=lambda itens: itens[4].update({"id_hmac": digito("9")}))
        self.assertIn("identificadores_diferentes", self.conferir()["erros"])

    def test_mesmo_objeto_mas_bytes_divergentes(self):
        self.salvar(alteracao=lambda itens: itens[4].update({"sha256": digito("3")}))
        self.assertIn("conteudo_ou_tamanho_divergente", self.conferir()["erros"])
        self.salvar(alteracao=lambda itens: itens[4].update({"bytes": 8000}))
        self.assertIn("conteudo_ou_tamanho_divergente", self.conferir()["erros"])

    def test_tabelas_mesma_contagem_com_linhas_diferentes(self):
        self.salvar(alteracao=lambda itens: itens[1].update({"linhas": 1200}))
        self.assertIn("conteudo_ou_tamanho_divergente", self.conferir()["erros"])

    def test_contagem_externa_independente(self):
        self.assertIn("contagem_objeto_divergente", self.conferir(objetos=3)["erros"])
        self.assertIn("contagem_tabela_divergente", self.conferir(tabelas=3)["erros"])

    def test_bloqueia_duplicados_e_objetos_que_nao_pertencem_a_bucket(self):
        self.salvar(alteracao=lambda itens: itens.append(copy.deepcopy(itens[-1])))
        self.assertIn("identificador_duplicado", self.conferir()["erros"])
        self.salvar(alteracao=lambda itens: itens[-1].update({"bucket_hmac": digito("9")}))
        self.assertIn("objeto_sem_bucket", self.conferir()["erros"])

    def test_detecta_snapshot_diferente(self):
        dados = json.loads(self.copia.read_text(encoding="utf-8"))
        dados["snapshot"] = digito("1")
        self.copia.write_text(json.dumps(dados), encoding="utf-8")
        self.assertIn("snapshots_diferentes", self.conferir()["erros"])

    def test_mantem_nomes_privados_fora_do_resultado(self):
        self.salvar(alteracao=lambda itens: itens[4].update({"sha256": digito("7")}))
        resultado = json.dumps(self.conferir())
        self.assertNotIn(digito("e"), resultado)
        self.assertNotIn(digito("7"), resultado)

    def test_arquivo_ausente_nao_virar_sucesso(self):
        self.copia.unlink()
        r = self.conferir()
        self.assertEqual(r["erros"], ["inventario_ausente"])
        self.assertFalse(r["inventarios_iguais"])

    def test_entrada_tipo_invalido_e_inventario_ilegivel(self):
        self.salvar(alteracao=lambda itens: itens.append({"tipo": "desconhecido", "id_hmac": digito("8")}))
        self.assertIn("identificador_invalido", self.conferir()["erros"])
        self.copia.write_text("{invalido", encoding="utf-8")
        self.assertIn("inventario_ilegivel", self.conferir()["erros"])


if __name__ == "__main__":
    unittest.main()
