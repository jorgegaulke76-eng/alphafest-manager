"""HF141: atalho manual para o proximo produto pendente da subcategoria."""
from catalogo.catalogo_3d_proximo_subcategoria_hf141 import proximo_pendente_subcategoria_hf141


def mostrar_proximo_subcategoria_hf141(st, linhas, ids_validos, subcategoria):
    escolha = str(subcategoria or "").strip()
    if not escolha or escolha == "Todas":
        st.caption("HF141: selecione uma subcategoria para revisar suas pendências em sequência.")
        return ""
    proximo = proximo_pendente_subcategoria_hf141(
        linhas, ids_validos, escolha,
        st.session_state.get("_biblioteca3d_ultimo_revisado_hf134", ""),
    )
    st.caption(f"HF141: revisão sequencial de pendências — {escolha}.")
    if st.button(
        "✏️ Abrir próximo pendente desta subcategoria",
        key="hf141_proximo_subcategoria",
        disabled=not bool(proximo),
    ):
        st.session_state["_biblioteca3d_editar_id"] = proximo
        st.session_state["_biblioteca3d_destacar_id_hf124"] = proximo
        st.session_state["_biblioteca3d_retornar_central_hf133"] = True
        st.rerun()
    return proximo
