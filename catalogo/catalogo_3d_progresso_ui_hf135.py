"""HF135: componente de visualizacao do progresso do Catalogo 3D.

Chamado pela Central depois de obter as linhas atuais; nao salva registros.
"""
from catalogo.catalogo_3d_progresso_hf135 import progresso_revisao_3d


def renderizar_progresso_revisao_3d(st, linhas):
    resumo = progresso_revisao_3d(linhas)
    st.markdown("**Progresso da revisão do Catálogo 3D**")
    conferidos, pendentes, percentual = st.columns(3)
    conferidos.metric("Produtos conferidos", resumo["Conferidos"])
    pendentes.metric("Produtos pendentes", resumo["Pendentes"])
    percentual.metric("Revisão concluída", f'{resumo["Progresso (%)"]:.1f}%')
    st.progress(resumo["Progresso (%)"] / 100.0)
    st.caption(
        "Contagem global, independente dos filtros. Produto conferido não tem "
        "pendências obrigatórias de ficha ou sincronização. "
        "A barra não confirma publicação no site."
    )
    return resumo
