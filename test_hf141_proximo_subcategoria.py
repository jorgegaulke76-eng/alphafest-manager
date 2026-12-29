"""HF141: sequencia de revisao por subcategoria respeita dados e filtros."""
import copy
import unittest
from unittest.mock import MagicMock
from catalogo.catalogo_3d_proximo_subcategoria_hf141 import proximo_pendente_subcategoria_hf141
from catalogo.catalogo_3d_proximo_subcategoria_ui_hf141 import mostrar_proximo_subcategoria_hf141

class TestHF141(unittest.TestCase):
    def setUp(self):
        self.linhas = [
            {"ID":"a","Subcategoria":"Chaveiros","Prioridade":"Ficha comercial"},
            {"ID":"b","Subcategoria":"Miniaturas","Prioridade":"Sincronizacao"},
            {"ID":"c","Subcategoria":"Chaveiros","Prioridade":"Sincronizacao e ficha"},
            {"ID":"d","Subcategoria":"Chaveiros","Prioridade":"Sem pendencia obrigatoria"},
            {"ID":"c","Subcategoria":"Chaveiros","Prioridade":"Ficha comercial"},
            {"ID":"z","Subcategoria":"Chaveiros","Prioridade":"Sincronizacao"},
            {"ID":"","Subcategoria":"Chaveiros","Prioridade":"Sincronizacao"},
        ]
        self.ids={"a":"A","b":"B","c":"C","d":"D"}
    def test_sequencia_e_escopo_sem_mutacao(self):
        antigo=copy.deepcopy(self.linhas)
        fn=proximo_pendente_subcategoria_hf141
        self.assertEqual(fn(self.linhas,self.ids,"Chaveiros"),"a")
        self.assertEqual(fn(self.linhas,self.ids,"Chaveiros","a"),"c")
        self.assertEqual(fn(self.linhas,self.ids,"Chaveiros","c"),"")
        self.assertEqual(fn(self.linhas,self.ids,"Chaveiros","d"),"a")
        self.assertEqual(fn(self.linhas,self.ids,"Miniaturas"),"b")
        self.assertEqual(fn(self.linhas,self.ids,"Todas"),"")
        self.assertEqual(self.linhas,antigo)
    def test_sem_pendentes(self):
        self.assertEqual(proximo_pendente_subcategoria_hf141([],{}, "Chaveiros"),"")
        self.assertEqual(proximo_pendente_subcategoria_hf141(self.linhas,{}, "Chaveiros"),"")
    def test_atalho_sem_clique_nao_navega(self):
        st=MagicMock()
        st.session_state={}
        st.button.return_value=False
        self.assertEqual(mostrar_proximo_subcategoria_hf141(st,self.linhas,self.ids,"Chaveiros"),"a")
        st.rerun.assert_not_called()
        self.assertNotIn("_biblioteca3d_editar_id",st.session_state)
    def test_atalho_com_clique_abre_editor_existente(self):
        st=MagicMock()
        st.session_state={}
        st.button.return_value=True
        self.assertEqual(mostrar_proximo_subcategoria_hf141(st,self.linhas,self.ids,"Chaveiros"),"a")
        self.assertEqual(st.session_state["_biblioteca3d_editar_id"],"a")
        st.rerun.assert_called_once()
    def test_todas_nao_tem_botao(self):
        st=MagicMock()
        st.session_state={}
        self.assertEqual(mostrar_proximo_subcategoria_hf141(st,self.linhas,self.ids,"Todas"),"")
        st.button.assert_not_called()

if __name__=="__main__":
    unittest.main()
