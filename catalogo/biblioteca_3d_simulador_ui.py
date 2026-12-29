"""HF107: painel opcional de simulacao 3D, sem persistencia.

Para integrar ao Manager: importar renderizar_simulador_3d e chama-la
na secao de catalogo 3D. Nenhum preco e salvo automaticamente.
"""
from __future__ import annotations

from decimal import Decimal
from catalogo.biblioteca_3d_custos_service import Calculo3DError, simular_custo_3d


def _moeda(valor: Decimal) -> str:
    return "R$ " + f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def renderizar_simulador_3d(st) -> None:
    """Mostra apenas uma simulacao, alimentada por valores do operador."""
    with st.expander("🧮 Simulador de custo para impressão 3D", expanded=False):
        st.caption(
            "Simulação independente: use o peso e o tempo estimados no fatiador. "
            "Valores não são extraídos automaticamente do STL/3MF nem salvos no catálogo."
        )
        with st.form("hf107_simulador_custo_3d"):
            a, b, c = st.columns(3)
            peso = a.text_input("Filamento (g) *", key="hf107_peso", placeholder="Ex.: 85")
            filamento = b.text_input("Filamento (R$/kg) *", key="hf107_filamento", placeholder="Ex.: 99,90")
            horas = c.text_input("Impressão (horas) *", key="hf107_horas", placeholder="Ex.: 3,5")
            d, e, f = st.columns(3)
            potencia = d.text_input("Potência média (W) *", key="hf107_potencia", placeholder="Valor medido")
            tarifa = e.text_input("Energia (R$/kWh) *", key="hf107_tarifa", placeholder="Valor da conta")
            maquina = f.text_input("Máquina (R$/hora) *", key="hf107_maquina", placeholder="Custo definido")
            g, h = st.columns(2)
            mao_min = g.text_input("Trabalho manual (min) *", key="hf107_mao_min", placeholder="Ex.: 15")
            mao_hora = h.text_input("Mão de obra (R$/hora) *", key="hf107_mao_hora", placeholder="Custo definido")
            i, j, k, l = st.columns(4)
            consumiveis = i.text_input("Consumíveis (R$)", value="0", key="hf107_consumiveis")
            outros = j.text_input("Outros custos (R$)", value="0", key="hf107_outros")
            perdas = k.text_input("Perdas (%)", value="0", key="hf107_perdas")
            margem = l.text_input("Margem (%)", value="0", key="hf107_margem")
            calcular = st.form_submit_button("Calcular estimativa", type="primary")
        if not calcular:
            return
        try:
            resultado = simular_custo_3d(
                peso_gramas=peso, custo_filamento_kg=filamento, horas_impressao=horas,
                potencia_media_watts=potencia, tarifa_kwh=tarifa, custo_maquina_hora=maquina,
                minutos_mao_obra=mao_min, custo_mao_obra_hora=mao_hora,
                consumiveis=consumiveis, outros_custos=outros,
                perdas_percentual=perdas, margem_percentual=margem,
            )
        except Calculo3DError as erro:
            st.warning(str(erro))
            return
        total, preco = st.columns(2)
        total.metric("Custo estimado", _moeda(resultado["custo_total"]))
        preco.metric("Preço sugerido", _moeda(resultado["preco_sugerido"]))
        st.caption("Estimativa não salva. Confira impostos, taxas de venda e sua política comercial antes de utilizar.")
