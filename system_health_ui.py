"""UI isolada de diagnóstico/boot do AlphaFest Manager.

HF26 — segunda etapa da organização interna gradual do app.py. Este módulo
apenas renderiza as abas de Saúde do sistema e Boot Manager já existentes.
Não altera persistência, regras operacionais nem feature flags.
"""
from __future__ import annotations

from typing import Callable, Any
from datetime import datetime, timezone
from time import perf_counter
from hf245_release_local_service import conferir_release_local_hf245
from pathlib import Path
from operacao.operacao_integrada_hf221_225 import (
    alertas_hf221, registrar_amostra_hf221, desempenho_hf222,
    integracoes_hf224,
)

import pandas as pd
import streamlit as st

from saude_sistema_hf216 import resumir_saude_sistema_hf216, verificar_site_publico_hf216


def render_system_health_tab(*, diagnostico_sistema: Callable[[], dict[str, Any]]) -> None:
    """Renderiza Configurações → Núcleo Profissional → Saúde do sistema."""
    iniciou_hf222 = perf_counter()
    diag = diagnostico_sistema()
    medida_hf222 = desempenho_hf222(perf_counter() - iniciou_hf222)
    st.caption(
        "HF222 — tempo desta consulta ao diagnostico interno: "
        + (f"{medida_hf222['duracao_ms']} ms" if medida_hf222["duracao_ms"] is not None
           else "nao verificavel")
        + ". Medicao pontual, nao avalia o desempenho completo."
    )
    # HF223: duas colunas de indicadores, que se empilham em telas estreitas.
    st.markdown(
        "<style>@media(max-width:640px){"
        "div[data-testid='stMetric']{min-width:0;overflow-wrap:anywhere;}"
        "div[data-testid='stDataFrame']{max-width:100%;overflow-x:auto;}"
        "}</style>", unsafe_allow_html=True
    )
    saude_hf216 = resumir_saude_sistema_hf216(diag)
    d1, d2 = st.columns(2)
    d3, d4 = st.columns(2)
    d1.metric("Supabase", saude_hf216["supabase_rotulo"])
    d2.metric("Integridade", saude_hf216["integridade_rotulo"])
    # HF167: registro interno recente não comprova restauração integral.
    from backup.estado_backup_saude_hf167 import estado_backup_saude_hf167
    backup_hf167 = estado_backup_saude_hf167(diag)
    d3.metric("Backup interno", backup_hf167["rotulo"])
    st.caption(backup_hf167["descricao"])
    st.caption(
        "A cópia interna depende de uma execução do Manager após o horário programado; "
        "não é tarefa independente nem substitui backup externo do banco e do Storage."
    )
    d4.metric("Estrutura de dados", saude_hf216["schema_rotulo"])
    # Mensagens de conexão e integridade podem conter exceções com URL/chaves;
    # nenhum texto arbitrário do backend é apresentado nesta tela.
    st.caption(saude_hf216["supabase_detalhe"])
    if saude_hf216["backup_idade_horas"] is not None:
        st.caption(
            f"Último registro interno há aproximadamente "
            f"{saude_hf216['backup_idade_horas']:.1f} hora(s); recuperação não comprovada."
        )
    total_problemas = saude_hf216["problemas_total"]
    if total_problemas is None:
        st.warning("Integridade: detalhes do diagnóstico não verificáveis.")
    elif total_problemas or saude_hf216["integridade_rotulo"] != "🟢 Indicador OK":
        st.error(
            f"Integridade exige atenção ({total_problemas} alerta(s) reportados). "
            "Consulte os dados e a auditoria em área administrativa."
        )
    else:
        st.success("Estruturas principais válidas segundo a checagem interna.")
    auditorias = saude_hf216["auditorias"]
    lixeira = saude_hf216["lixeira"]
    st.write(
        f"Registros de auditoria: **{auditorias if auditorias is not None else 'Não verificado'}** • "
        f"Itens recuperáveis na lixeira: **{lixeira if lixeira is not None else 'Não verificado'}**"
    )
    st.subheader("HF245 — Conferência da versão deste processo")
    release_local_hf245 = conferir_release_local_hf245(Path(__file__).resolve().parent)
    st.caption("Versão lida dos arquivos locais do processo em execução; não comprova publicação externa.")
    st.write(f"Versão local: **{release_local_hf245['versao']}**")
    if release_local_hf245["situacao"] == "Arquivos locais coerentes":
        st.info("Arquivos locais coerentes; a publicação e a navegação real ainda exigem conferência.")
    else:
        st.warning("Arquivos da release não verificáveis ou divergentes nesta instância.")
    st.caption(release_local_hf245["detalhe"])

    st.subheader("Conectividade e integrações — HF216")
    st.caption(
        "Indicadores de alcance não garantem funcionamento completo das integrações. "
        "Nenhuma mensagem, token ou senha é exibido ou enviado nesta verificação."
    )
    st.dataframe(pd.DataFrame(saude_hf216["integracoes"]), width="stretch", hide_index=True)
    if st.button("🌐 Verificar resposta do site público", key="hf216_probe_site", width="stretch"):
        st.session_state["hf216_site_probe"] = verificar_site_publico_hf216()
    resultado_site = st.session_state.get("hf216_site_probe")
    if isinstance(resultado_site, dict):
        rotulo = resultado_site.get("rotulo", "Não verificado")
        codigo = resultado_site.get("codigo_http")
        sufixo = f" (HTTP {codigo})" if type(codigo) is int else ""
        st.info(
            f"Site público: {rotulo}{sufixo}. Apenas resposta HTTP; "
            "conteúdo, compras e WhatsApp não testados."
        )
    st.subheader("Seguranca operacional e backups — HF220")
    st.caption(
        "Acompanhamento somente leitura. Registro interno nao comprova "
        "integridade, copia externa nem restauracao isolada."
    )
    from seguranca_operacional_hf220 import consolidar_seguranca_hf220
    seguranca_hf220 = consolidar_seguranca_hf220(diag)
    st.dataframe(
        pd.DataFrame(seguranca_hf220["itens"]),
        width="stretch",
        hide_index=True,
    )
    st.warning(f"Proxima verificacao: {seguranca_hf220['prioridade']}")

    st.subheader("HF221 — Alertas e historico da sessao")
    alertas = alertas_hf221(diag)
    if alertas:
        st.dataframe(pd.DataFrame(alertas), width="stretch", hide_index=True)
    else:
        st.info("Nenhum alerta explicito neste diagnostico; integracoes nao verificadas permanecem desconhecidas.")
    if st.button("Registrar leitura no historico desta sessao", key="hf221_registrar", width="stretch"):
        st.session_state["hf221_historico"] = registrar_amostra_hf221(
            st.session_state.get("hf221_historico"), diag, datetime.now(timezone.utc)
        )
    historico = st.session_state.get("hf221_historico", [])
    if historico:
        st.caption(f"{len(historico)} leitura(s) em memoria nesta sessao, maximo 20. Sem gravacao persistente.")
        st.dataframe(pd.DataFrame([
            {"Instante UTC": linha["instante"], "Alertas": len(linha["eventos"])}
            for linha in historico
        ]), width="stretch", hide_index=True)

    st.subheader("HF224 — Escopo real das integracoes")
    st.dataframe(pd.DataFrame(integracoes_hf224(diag, resultado_site)),
                 width="stretch", hide_index=True)
    st.caption("Cloudflare, Telegram e Analytics permanecem nao verificados; nenhuma consulta ou envio automatico.")

    if st.button("🔄 Executar diagnóstico novamente", key="health_refresh", width="stretch"):
        st.rerun()


def render_boot_manager_tab(
    *,
    diagnostico_boot: Callable[[], dict[str, Any]],
    feature_flags: Callable[[], dict[str, Any]],
) -> None:
    """Renderiza Configurações → Núcleo Profissional → Boot Manager."""
    st.subheader("🚦 Boot Manager 14.2.5")
    st.caption("Diagnóstico exclusivo da Central do Jorge. Nenhuma configuração da Central da Anna é alterada.")
    registros_boot = diagnostico_boot()
    linhas_boot = []
    for nome_etapa, info_etapa in registros_boot.items():
        status_etapa = str(info_etapa.get("status", "ok"))
        icone = "🟢" if status_etapa == "ok" else ("🟡" if status_etapa in {"contingencia", "isolado"} else "🔴")
        linhas_boot.append({
            "Etapa": nome_etapa,
            "Estado": f"{icone} {status_etapa}",
            "Tempo (s)": round(float(info_etapa.get("duracao", 0.0) or 0.0), 3),
            "Detalhe": str(info_etapa.get("detalhe", "")),
        })
    st.dataframe(pd.DataFrame(linhas_boot), width="stretch", hide_index=True)
    flags_boot = feature_flags()
    st.markdown("#### Chaves de segurança")
    st.json(flags_boot, expanded=False)
    st.info("Preview, IA e Campanha Mestre permanecem desligados até homologação na Central do Jorge.")
    if st.button("🔄 Atualizar diagnóstico do boot", key="boot1424_refresh", width="stretch"):
        st.rerun()
