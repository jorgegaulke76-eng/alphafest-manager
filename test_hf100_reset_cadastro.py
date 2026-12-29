"""HF100: garantir uma ficha limpa apenas apos salvamento confirmado."""
import ast
from pathlib import Path
import unittest

from catalogo.biblioteca_3d_ficha_reset_service import (
    FICHA_3D_WIDGET_KEYS,
    FICHA_3D_AUTOMACAO_KEYS,
    RESET_PENDENTE_KEY,
    UPLOAD_GERACAO_KEY,
    aplicar_reset_pendente,
    solicitar_nova_ficha,
)
from catalogo.biblioteca_3d_ficha_service import ficha_sugerida, aplicar_sugestoes


class TestHF100NovoCadastro(unittest.TestCase):
    def test_nao_limpa_quando_nao_houve_sucesso(self):
        state = {"biblioteca3d_nome_hf98": "Modelo anterior", "biblioteca3d_preco_novo_hf100": "20,00"}
        self.assertFalse(aplicar_reset_pendente(state))
        self.assertEqual(state["biblioteca3d_nome_hf98"], "Modelo anterior")
        self.assertEqual(state["biblioteca3d_preco_novo_hf100"], "20,00")

    def test_reset_limpa_widgets_e_automacao_sem_tocar_em_busca(self):
        state = {key: "antigo" for key in (*FICHA_3D_WIDGET_KEYS, *FICHA_3D_AUTOMACAO_KEYS)}
        state["biblioteca3d_busca"] = "registro existente"
        state[UPLOAD_GERACAO_KEY] = 3
        solicitar_nova_ficha(state)
        self.assertTrue(aplicar_reset_pendente(state))
        self.assertEqual(state[UPLOAD_GERACAO_KEY], 4)
        self.assertEqual(state["biblioteca3d_busca"], "registro existente")
        for key in (*FICHA_3D_WIDGET_KEYS, *FICHA_3D_AUTOMACAO_KEYS):
            self.assertNotIn(key, state)
        self.assertNotIn(RESET_PENDENTE_KEY, state)
        self.assertFalse(aplicar_reset_pendente(state))

    def test_proximo_arquivo_preenche_dados_novos(self):
        state = {key: "antigo" for key in FICHA_3D_WIDGET_KEYS}
        solicitar_nova_ficha(state)
        aplicar_reset_pendente(state)
        fields = {
            "nome": "biblioteca3d_nome_hf98",
            "descricao_curta": "biblioteca3d_descricao_curta_hf97",
        }
        aplicar_sugestoes(state, fields, ficha_sugerida("suporte-celular.3mf"), "auto_")
        self.assertEqual(state["biblioteca3d_nome_hf98"], "suporte celular")
        self.assertIn("suporte celular", state["biblioteca3d_descricao_curta_hf97"])

    def test_integracao_nao_apaga_antes_do_sucesso(self):
        src = Path(__file__).with_name("app.py").read_text(encoding="utf-8")
        ast.parse(src)
        start = src.index('with st.expander("➕ Salvar novo modelo 3D"')
        end = src.index('st.markdown("### 📚 Arquivos salvos")', start)
        block = src[start:end]
        success = block.index('if save_document("biblioteca_3d_db"')
        schedule = block.index('_b3d_solicitar_reset(st.session_state)')
        rerun = block.index('st.rerun()', schedule)
        self.assertLess(success, schedule)
        self.assertLess(schedule, rerun)
        self.assertIn('key=_b3d_upload_key', block)
        self.assertIn('on_change=_b3d_ao_trocar_modelo', block)
        self.assertIn('f"biblioteca3d_imagem_upload_hf100_{_b3d_upload_geracao}_{st.session_state.get(_b3d_imagem_geracao_key, 0)}"', block)
        prefix = src[src.index('from catalogo.biblioteca_3d_ficha_reset_service import'):start]
        self.assertIn('_b3d_aplicar_reset(st.session_state)', prefix)
        for key in FICHA_3D_WIDGET_KEYS:
            if key.startswith("biblioteca3d_"):
                self.assertIn(key, block)


if __name__ == "__main__":
    unittest.main()
