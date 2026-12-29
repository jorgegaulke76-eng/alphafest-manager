"""HF140: acesso manual ao filtro da subcategoria prioritária."""
from catalogo.catalogo_3d_foco_hf140 import (
    subcategorias_prioritarias_hf140, aplicar_foco_subcategoria_hf140,
)


def mostrar_atalho_subcategoria_hf140(st, resumo):
    opcoes = subcategorias_prioritarias_hf140(resumo)
    if not opcoes:
        return False
    with st.expander("🎯 Abrir produtos da subcategoria prioritária (HF140)", expanded=False):
        st.caption(
            "Escolha uma subcategoria com pendências. O atalho ajusta os filtros "
            "da Central, sem alterar cadastros, preços ou sincronizar produtos."
        )
        escolhida = st.selectbox(
            "Subcategoria prioritária",
            opcoes,
            key="hf140_subcategoria_prioritaria",
        )
        if st.button("Ver produtos pendentes desta subcategoria", key="hf140_ver_pendentes"):
            if aplicar_foco_subcategoria_hf140(st.session_state, escolhida, resumo):
                st.rerun()
                return True
    return False
