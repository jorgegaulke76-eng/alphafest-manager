"""Regressao: galeria publica nao deve exibir itens sem classificacao."""
import unittest

from site_alphafest.site_galeria_service import selecionar_trabalhos_site


class TestGaleriaClassificacao(unittest.TestCase):
    def test_publica_apenas_trabalhos_classificados(self):
        base = {
            "arquivado": False,
            "autorizado_publicacao": True,
            "selecionado_site": True,
            "fotos": ["foto-exemplo.png"],
            "produto": "Topo personalizado",
        }
        registros = [
            dict(base, id="pendente", categoria="A CLASSIFICAR"),
            dict(base, id="vazio", categoria=" "),
            dict(base, id="sem-categoria", categoria="Sem categoria"),
            dict(base, id="aprovado", categoria="IMPRESSAO 3D"),
        ]
        selecionados = selecionar_trabalhos_site(registros)
        self.assertEqual([x["id"] for x in selecionados], ["aprovado"])
        self.assertEqual(len(registros), 4)
        self.assertEqual(registros[0]["categoria"], "A CLASSIFICAR")

    def test_mantem_demais_regras_de_publicacao(self):
        base = {
            "categoria": "PERSONALIZADOS",
            "fotos": ["foto-exemplo.png"],
            "arquivado": False,
            "autorizado_publicacao": True,
            "selecionado_site": True,
        }
        registros = [
            dict(base, id="aprovado"),
            dict(base, id="nao-autorizado", autorizado_publicacao=False),
            dict(base, id="nao-selecionado", selecionado_site=False),
            dict(base, id="arquivado", arquivado=True),
            dict(base, id="sem-fotos", fotos=[]),
        ]
        self.assertEqual([x["id"] for x in selecionar_trabalhos_site(registros)], ["aprovado"])


if __name__ == "__main__":
    unittest.main()
