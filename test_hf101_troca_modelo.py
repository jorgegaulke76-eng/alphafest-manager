"""HF101: selecionar Garfield apos Hulk deve renovar ficha sem salvar."""
import ast
from io import BytesIO
from pathlib import Path
import unittest
from catalogo.biblioteca_3d_ficha_reset_service import (
    FICHA_3D_WIDGET_KEYS, IMAGEM_GERACAO_KEY, ULTIMO_MODELO_SELECIONADO_KEY,
    assinatura_arquivo_3d, iniciar_ficha_ao_trocar_arquivo,
)
from catalogo.biblioteca_3d_ficha_service import ficha_sugerida, aplicar_sugestoes


class _Upload:
    def __init__(self, name, payload):
        self.name = name
        self.payload = payload
    def getbuffer(self):
        return memoryview(self.payload)


class TestHF101TrocaDeModelo(unittest.TestCase):
    def test_troca_hulk_para_garfield_zera_campos_e_auto_preenche(self):
        state = {}
        campos = {"nome": "biblioteca3d_nome_hf98",
                  "descricao_curta": "biblioteca3d_descricao_curta_hf97",
                  "descricao_completa": "biblioteca3d_descricao_completa_hf98",
                  "palavras_chave": "biblioteca3d_palavras_hf98"}
        hulk = assinatura_arquivo_3d(_Upload("Chaveiro_Hulk.3mf", b"hulk"))
        garfield = assinatura_arquivo_3d(_Upload("Cats 3D Studio Flexi Garfield.3mf", b"garfield"))
        self.assertTrue(iniciar_ficha_ao_trocar_arquivo(state,hulk))
        aplicar_sugestoes(state,campos,ficha_sugerida("Chaveiro_Hulk.3mf"),"auto_")
        state["biblioteca3d_nome_hf98"] = "Chaveiro Hulk personalizado"
        state["biblioteca3d_preco_novo_hf100"] = "25,00"
        state["biblioteca3d_material_novo_hf100"] = "PLA"
        self.assertTrue(iniciar_ficha_ao_trocar_arquivo(state,garfield))
        self.assertNotIn("biblioteca3d_nome_hf98",state)
        self.assertNotIn("biblioteca3d_preco_novo_hf100",state)
        self.assertNotIn("biblioteca3d_material_novo_hf100",state)
        aplicar_sugestoes(state,campos,ficha_sugerida("Cats 3D Studio Flexi Garfield.3mf"),"auto_")
        self.assertIn("Garfield",state["biblioteca3d_nome_hf98"])
        self.assertNotIn("Hulk",state["biblioteca3d_descricao_curta_hf97"])
        self.assertEqual(state[IMAGEM_GERACAO_KEY],2)

    def test_nao_limpa_por_rerun_ou_mesmo_arquivo(self):
        state={"biblioteca3d_nome_hf98":"Nome manual"}
        file=_Upload("exemplo.3mf",b"abc")
        sig=assinatura_arquivo_3d(file)
        self.assertTrue(iniciar_ficha_ao_trocar_arquivo(state,sig))
        state["biblioteca3d_nome_hf98"]="Editado"
        self.assertFalse(iniciar_ficha_ao_trocar_arquivo(state,sig))
        self.assertEqual(state["biblioteca3d_nome_hf98"],"Editado")
        self.assertFalse(iniciar_ficha_ao_trocar_arquivo(state,None))
        self.assertEqual(state["biblioteca3d_nome_hf98"],"Editado")

    def test_mesmo_nome_tamanho_mas_conteudo_diferente(self):
        a=assinatura_arquivo_3d(_Upload("modelo.3mf",b"12345"))
        b=assinatura_arquivo_3d(_Upload("modelo.3mf",b"54321"))
        self.assertNotEqual(a,b)

    def test_callback_antes_da_renderizacao_e_sem_escrita(self):
        src=Path(__file__).with_name("app.py").read_text(encoding="utf-8")
        ast.parse(src)
        start=src.index("def _b3d_ao_trocar_modelo():")
        end=src.index('with st.expander("➕ Salvar novo modelo 3D"',start)
        callback=src[start:end]
        self.assertIn("_b3d_iniciar_novo_modelo(",callback)
        self.assertNotIn("save_document(",callback)
        self.assertNotIn("upload_private_3d_file(",callback)
        upload=src.index('arquivo_b3d = bc2.file_uploader(',end)
        form=src.index('with st.form("biblioteca_3d_novo_form"',upload)
        self.assertIn("on_change=_b3d_ao_trocar_modelo",src[upload:form])
        self.assertIn("st.session_state.get(_b3d_imagem_geracao_key, 0)",src[end:upload])
        self.assertLess(start,upload)
        self.assertLess(upload,form)


if __name__=="__main__":
    unittest.main()
