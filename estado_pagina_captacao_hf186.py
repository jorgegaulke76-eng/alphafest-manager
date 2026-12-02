"""HF186: manter a pagina da fila consistente com os filtros atuais.

Sem Streamlit, banco, rede ou escrita em atendimentos.
"""


def ajustar_pagina_filtros_hf186(pagina, contexto_anterior, contexto_atual, total_paginas):
    """Reinicia na primeira pagina quando pesquisa/canal/etapa mudam.

    Caso contrario, preserva a pagina valida. Dados de clientes nao entram
    no contexto: apenas o texto digitado e as escolhas dos filtros.
    """
    if type(total_paginas) is not int or total_paginas < 1:
        raise ValueError("Quantidade de paginas invalida.")
    if contexto_anterior != contexto_atual:
        return 1
    if type(pagina) is not int or not 1 <= pagina <= total_paginas:
        return 1
    return pagina
