"""HF139: painel de prioridades dentro da Central de Pendencias 3D."""
from catalogo.catalogo_3d_prioridades_hf139 import prioridades_subcategorias_hf139


def mostrar_prioridades_hf139(st, resumo):
    prioridades = prioridades_subcategorias_hf139(resumo)
    with st.expander("📌 Onde concentrar a revisão 3D (HF139)", expanded=False):
        st.caption(
            "Ordenação consultiva: quantidade de produtos pendentes, depois "
            "produtos com ficha e sincronização pendentes. Não representa "
            "urgência contratual, prazo ou previsão de vendas."
        )
        if prioridades:
            st.dataframe(prioridades, hide_index=True, use_container_width=True)
            st.caption(
                "Para abrir uma ficha, use o filtro de subcategoria e o Guia HF137 "
                "na Central. Apenas salvar manualmente confirma a correção."
            )
        else:
            st.info("Não há subcategorias com pendências obrigatórias nesta leitura.")
    return prioridades
