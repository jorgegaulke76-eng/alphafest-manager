"""HF137: guia consultivo para abrir o editor existente, sem gravar produtos."""
from catalogo.catalogo_3d_guia_hf137 import pendencias_por_tipo_hf137


def mostrar_guia_hf137(st, linhas, ids_validos):
    grupos = pendencias_por_tipo_hf137(linhas, ids_validos)
    with st.expander("🧭 Guia de correção por tipo de pendência (HF137)", expanded=False):
        st.caption("Respeita os filtros da Central. Escolher um produto não salva nem sincroniza arquivos.")
        tipos = [tipo for tipo, produtos in grupos.items() if produtos]
        if not tipos:
            st.info("Nenhuma pendência editável na seleção atual.")
            return ""
        tipo = st.selectbox("Tipo de pendência", tipos, key="hf137_tipo_pendencia")
        produtos = grupos[tipo]
        por_id = {p["ID"]: p for p in produtos}
        selecionado = st.selectbox(
            "Produto para conferir",
            list(por_id),
            format_func=lambda codigo: f'{por_id[codigo]["Produto"]} · {codigo}',
            key="hf137_produto_pendente",
        )
        st.info(por_id[selecionado]["Orientações"])
        if tipo in ("Ficha e sincronização", "Sincronização"):
            st.caption("A sincronização deve ser conferida separadamente; abrir a ficha não publica o produto.")
        if st.button("✏️ Abrir ficha deste produto", key="hf137_abrir_ficha"):
            st.session_state["_biblioteca3d_editar_id"] = selecionado
            st.session_state["_biblioteca3d_destacar_id_hf124"] = selecionado
            st.session_state["_biblioteca3d_retornar_central_hf133"] = True
            st.rerun()
        return selecionado
