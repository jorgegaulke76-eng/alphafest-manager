"""Central de Oportunidades da Alphafest.

Módulo isolado: qualquer falha aqui não impede o atendimento operacional.
Ele trabalha sobre o mesmo documento de atendimentos, sem migração destrutiva.
"""
from __future__ import annotations

import re
import urllib.parse
from collections import defaultdict
from datetime import datetime

from conferencia_vinculos_hf68 import fila_conferencia_vinculos
from filtros_conferencia_hf69 import filtrar_fila_vinculos
from prioridades_comerciais_hf70 import quadro_prioridades_hf70
from operacao.resumo_diario_hf71 import resumo_diario_hf71
from operacao.roteiro_diario_hf72 import roteiro_diario_hf72, texto_roteiro_hf72
from consulta_roteiro_hf73 import CATEGORIAS, consultar_categoria_hf73
from insights_organicos_hf67 import sugerir_acoes_organicas
from analytics_vendas_produtos_hf66 import consolidar_vendas_e_produtos
from retorno_registrado_hf65 import link_whatsapp_retorno
from encerramento_sem_retorno_hf64 import elegibilidade_encerramento
from retornos_sem_envio_hf63 import listar_sem_registro_envio
from marketing.thu_comercial_service import montar_retornos_comerciais
from propostas.proposal_status import status_bool, proposta_encerrada
from typing import Any, Callable, Dict, List

import pandas as pd
import streamlit as st

CANAIS_CAPTACAO = ["Instagram", "Facebook", "TikTok", "YouTube", "Site / Catálogo", "Google", "Indicação", "Loja física", "Outro"]
TIPOS_CONTEUDO = ["Reel", "Story", "Post", "Comentário", "Short", "Vídeo", "Página do site", "Catálogo", "Anúncio", "Pesquisa Google", "Indicação", "Outro"]
MOTIVOS_CONTATO = ["Pedido de orçamento", "Pedido de catálogo", "Dúvida", "Solicitação de arte", "Balões", "Topo de bolo", "Lembrancinhas", "Locação", "Pós-venda", "Indicação", "Outro"]
ETAPAS_CAPTACAO = [
    "Nova captação", "Convite para WhatsApp enviado", "Aguardando migração",
    "Migrou para WhatsApp", "Em atendimento no WhatsApp", "Orçamento criado",
    "Venda fechada", "Não migrou", "Descartada", "Recusada", "Duplicada", "Spam",
]

ICONE_CANAL = {
    "Instagram": "📸", "Facebook": "📘", "TikTok": "🎵", "YouTube": "▶️",
    "Site / Catálogo": "🌐", "Google": "🔎", "WhatsApp": "🟢",
    "Indicação": "🤝", "Loja física": "🏪", "Outro": "📨",
}


def _agora(now_fn: Callable[[], datetime] | None = None) -> str:
    try:
        return now_fn().strftime("%d/%m/%Y %H:%M") if now_fn else datetime.now().strftime("%d/%m/%Y %H:%M")
    except Exception:
        return datetime.now().strftime("%d/%m/%Y %H:%M")


def _evento(item: Dict[str, Any], descricao: str, now_fn=None) -> None:
    item.setdefault("historico", []).append({"data": _agora(now_fn), "descricao": descricao, "usuario": "Sistema"})
    item["atualizado_em"] = _agora(now_fn)


def _telefone(valor: Any) -> str:
    return re.sub(r"\D", "", str(valor or ""))


def _telefone_chave(valor: Any) -> str:
    """Compara WhatsApp apenas quando existe número suficientemente completo."""
    digitos = _telefone(valor)
    if digitos.startswith("55") and len(digitos) > 11:
        digitos = digitos[2:]
    return digitos if 10 <= len(digitos) <= 11 else ""


def diagnosticar_vinculos_propostas(
    atendimentos: List[Dict[str, Any]],
    historico: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Diagnóstico sem escrita: vínculos ausentes/quebrados e pistas por telefone.

    O telefone serve somente como pista; NUNCA cria ou confirma vínculo sozinho.
    """
    ids = {str(i.get("id") or "").strip() for i in atendimentos if isinstance(i, dict)}
    ids.discard("")
    fontes = defaultdict(list)
    for item in atendimentos:
        if not isinstance(item, dict):
            continue
        chave = _telefone_chave(item.get("telefone") or item.get("whatsapp"))
        if chave:
            fontes[chave].append(item)

    ausentes = []
    invalidos = []
    pistas = []
    for proposta in historico:
        if not isinstance(proposta, dict):
            continue
        aid = str(proposta.get("atendimento_id") or "").strip()
        if aid in ids:
            continue
        if aid:
            invalidos.append(proposta)
        else:
            ausentes.append(proposta)
        chave = _telefone_chave(proposta.get("whatsapp") or proposta.get("cliente_wa"))
        candidatos = fontes.get(chave, []) if chave else []
        if candidatos:
            pistas.append({
                "numero_proposta": str(proposta.get("numero_proposta") or "Sem número"),
                "candidatos": [
                    {"id": str(i.get("id") or ""), "origem": _origem(i)}
                    for i in candidatos
                ],
            })
    return {"sem_vinculo": len(ausentes), "vinculo_invalido": len(invalidos),
            "pistas": pistas}


def _origem(item: Dict[str, Any]) -> str:
    return str(item.get("canal_origem") or item.get("origem") or item.get("canal") or "Outro")


def _eh_captacao_externa(item: Dict[str, Any]) -> bool:
    return _origem(item) not in ("WhatsApp", "Telefone", "Balcão", "Não informado")


def _etapa(item: Dict[str, Any]) -> str:
    etapa = str(item.get("etapa_captacao") or "").strip()
    if etapa:
        return etapa
    if item.get("numero_proposta"):
        return "Orçamento criado"
    status = str(item.get("status", ""))
    if status in ("Pedido aprovado", "Comprovante recebido", "Arte aprovada", "Em produção", "Pronto", "Entregue"):
        return "Venda fechada"
    return "Nova captação"


def _propostas_por_atendimento(historico: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    mapa: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for proposta in historico or []:
        aid = str(proposta.get("atendimento_id") or "").strip()
        if aid:
            mapa[aid].append(proposta)
    return mapa


def _propostas_aprovadas(item: Dict[str, Any], propostas_map: Dict[str, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    """Venda confirmada exige aprovação oficial e vínculo explícito ao atendimento."""
    vinculadas = propostas_map.get(str(item.get("id") or ""), [])
    return [
        p for p in vinculadas
        if status_bool(p, "aprovado") and not proposta_encerrada(p)
    ]


def _tem_orcamento_vinculado(item: Dict[str, Any], propostas_map: Dict[str, List[Dict[str, Any]]]) -> bool:
    return bool(propostas_map.get(str(item.get("id") or "")))


def _tem_venda_confirmada(item: Dict[str, Any], propostas_map: Dict[str, List[Dict[str, Any]]]) -> bool:
    return bool(_propostas_aprovadas(item, propostas_map))


def _valor_proposta(proposta: Dict[str, Any]) -> float:
    for chave in ("total", "valor_total", "total_geral"):
        try:
            if proposta.get(chave) not in (None, ""):
                return float(str(proposta.get(chave)).replace(".", "").replace(",", "."))
        except Exception:
            pass
    total = 0.0
    for item in proposta.get("itens", []) or []:
        try:
            qtd = float(item.get("quantidade", 1) or 1)
            vu = float(str(item.get("valor_unitario", item.get("valor", 0))).replace(".", "").replace(",", "."))
            total += qtd * vu
        except Exception:
            continue
    return total


def render_central_oportunidades(
    dados_at: Dict[str, Any],
    salvar_atendimentos: Callable[[Dict[str, Any]], Any],
    historico: List[Dict[str, Any]] | None = None,
    now_fn: Callable[[], datetime] | None = None,
    abrir_orcamento: Callable[[Dict[str, Any]], Any] | None = None,
    registrar_envio: Callable[[str], Any] | None = None,
    encerrar_sem_retorno: Callable[[str], Any] | None = None,
    registrar_retorno_realizado: Callable[[str], Any] | None = None,
    catalogo_produtos: List[Dict[str, Any]] | None = None,
) -> None:
    itens = dados_at.setdefault("itens", [])
    historico = historico or []
    # HF183: nunca atribuir vendas a IDs ambíguos ou propostas sem número único.
    # A lista completa de propostas continua intocada no Histórico.
    from atribuicao_comercial_hf183 import mapa_atribuicao_hf183
    atribuicao_hf183 = mapa_atribuicao_hf183(itens, historico)
    propostas_map = atribuicao_hf183["mapa"]

    st.subheader("🎯 Central de Oportunidades")
    st.caption("Instagram, Facebook, TikTok, YouTube, site e Google captam o interesse. O atendimento comercial é migrado para o WhatsApp sem perder a origem do conteúdo.")

    captacoes = [i for i in itens if _eh_captacao_externa(i)]
    # HF187: indices locais recalculados por renderizacao; nunca cache persistente.
    from indices_comerciais_hf187 import agrupar_por_origem_hf187, resumir_aprovacoes_hf187
    grupos_origem_hf187 = agrupar_por_origem_hf187(captacoes, _origem)
    resumo_aprovadas_hf187 = resumir_aprovacoes_hf187(
        propostas_map, _propostas_aprovadas, _valor_proposta
    )
    venda_por_id_hf187 = resumo_aprovadas_hf187["venda_por_id"]
    valor_por_id_hf187 = resumo_aprovadas_hf187["valor_por_id"]
    abertas = [i for i in captacoes if _etapa(i) not in ("Venda fechada", "Descartada", "Recusada", "Duplicada", "Spam")]

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Novas", sum(_etapa(i) == "Nova captação" for i in abertas))
    c2.metric("Convites enviados", sum(_etapa(i) in ("Convite para WhatsApp enviado", "Aguardando migração") for i in abertas))
    c3.metric("Migraram ao WhatsApp", sum(_etapa(i) in ("Migrou para WhatsApp", "Em atendimento no WhatsApp", "Orçamento criado", "Venda fechada") for i in captacoes))
    c4.metric("Orçamentos vinculados", sum(_tem_orcamento_vinculado(i, propostas_map) for i in captacoes))
    c5.metric("Vendas confirmadas", sum(_tem_venda_confirmada(i, propostas_map) for i in captacoes))
    st.caption(
        "Orçamentos e vendas confirmadas exigem proposta numerada, identificador único "
        "de atendimento e aprovação oficial da venda. Etapas marcadas manualmente "
        "não aumentam esses totais."
    )
    # HF270: sem integração oficial do WhatsApp, medir apenas respostas
    # confirmadas por ação humana, nunca cliques ou convites como respostas.
    from qualidade_comercial_hf270 import (
        resumo_primeira_resposta,
        cobertura_custos_catalogo,
        registrar_primeira_resposta_manual,
    )
    metricas_resposta_hf270 = resumo_primeira_resposta(captacoes)
    metricas_custo_hf270 = cobertura_custos_catalogo(catalogo_produtos)
    with st.expander("⏱️ Primeira resposta e cobertura de custos — HF270", expanded=False):
        st.caption(
            "Primeira resposta: intervalo entre o cadastro do atendimento e a "
            "confirmação manual de um contato realmente realizado. Não mede o "
            "intervalo desde o clique no site nem monitora conversas do WhatsApp."
        )
        m1, m2, m3 = st.columns(3)
        m1.metric("Respostas confirmadas", metricas_resposta_hf270["respostas_confirmadas"])
        m2.metric("Sem confirmação", metricas_resposta_hf270["sem_registro"])
        mediana_hf270 = metricas_resposta_hf270["mediana_minutos"]
        m3.metric("Mediana desde cadastro", (
            f"{mediana_hf270:.0f} min" if mediana_hf270 is not None
            else "Sem dados"
        ))
        if metricas_resposta_hf270["ids_ambiguos"] or metricas_resposta_hf270["datas_invalidas"]:
            st.warning(
                "Há registros com IDs duplicados ou datas inconsistentes, "
                "excluídos do cálculo. Confira esses dados antes de interpretar o tempo."
            )
        st.divider()
        c1_hf270, c2_hf270 = st.columns(2)
        c1_hf270.metric("Produtos ativos com custo informado", metricas_custo_hf270["com_custo_cadastrado"])
        c2_hf270.metric("Produtos ativos sem custo válido", metricas_custo_hf270["sem_custo_valido"])
        st.caption(
            "O campo Custo do Catálogo é apenas uma referência; não comprova "
            "material, embalagem, mão de obra, perdas nem margem final do pedido. "
            "Não são calculadas margens sem custo completo e confirmado."
        )

    if atribuicao_hf183["total_pendentes"]:
        st.warning(
            f"{atribuicao_hf183['total_pendentes']} proposta(s) sem atribuição segura "
            "à captação. Continuam no Histórico para revisão; não entram nos "
            "totais atribuídos por canal ou conteúdo nesta Central."
        )

    # Diagnóstico da ligação real entre captação, WhatsApp e proposta.
    # Eventos anônimos do site são métricas, não cadastros de clientes.
    sem_whatsapp = [i for i in abertas if not _telefone(i.get("telefone") or i.get("whatsapp"))]
    sem_conteudo = [i for i in abertas if not str(i.get("conteudo_titulo") or "").strip()]
    sem_vinculo = [
        i for i in captacoes
        if _etapa(i) in ("Orçamento criado", "Venda fechada")
        and not _tem_orcamento_vinculado(i, propostas_map)
    ]
    vendas_sem_confirmacao = [
        i for i in captacoes
        if _etapa(i) == "Venda fechada" and not _tem_venda_confirmada(i, propostas_map)
    ]
    with st.expander("🔎 Conferência da origem e dos vínculos comerciais", expanded=False):
        st.caption(
            "Confira os registros de atendimentos reais antes de interpretar o funil. "
            "Visitas e cliques anônimos no site não são clientes, mensagens recebidas, orçamentos ou vendas."
        )
        q1, q2, q3 = st.columns(3)
        q1.metric("Sem WhatsApp no atendimento", len(sem_whatsapp))
        q2.metric("Sem conteúdo de origem", len(sem_conteudo))
        q3.metric("Etapa comercial sem proposta vinculada", len(sem_vinculo))
        st.metric("Vendas marcadas sem aprovação vinculada", len(vendas_sem_confirmacao))
        st.caption(
            "Vínculo seguro exige atendimento_id único e número de proposta não repetido. "
            "Uma etapa marcada manualmente não comprova orçamento ou venda aprovada. "
            "Registros pendentes permanecem disponíveis no Histórico para revisão."
        )
        for registro in sem_vinculo[:10]:
            st.write(
                "• "
                + str(registro.get("cliente") or "Contato sem identificação")
                + " · " + _origem(registro)
                + " · " + _etapa(registro)
                + " — conferir associação da proposta no Histórico"
            )
        if len(sem_vinculo) > 10:
            st.caption("Exibindo os primeiros 10 vínculos a conferir.")
        if not (sem_whatsapp or sem_conteudo or sem_vinculo or vendas_sem_confirmacao):
            st.success("Os atendimentos externos cadastrados não apresentam pendências nessas quatro conferências.")
        diagnostico_propostas = diagnosticar_vinculos_propostas(itens, historico)
        st.markdown("#### 📄 Propostas do Histórico sem vínculo válido")
        v1, v2 = st.columns(2)
        v1.metric("Sem atendimento vinculado", diagnostico_propostas["sem_vinculo"])
        v2.metric("Referência a atendimento não encontrado", diagnostico_propostas["vinculo_invalido"])
        st.caption(
            "Nem todo orçamento precisa ter uma origem digital. Essas contagens não significam erro "
            "nem diminuem vendas confirmadas no Histórico; indicam apenas que não é possível atribuir "
            "a proposta a um atendimento desta Central."
        )
        if diagnostico_propostas["pistas"]:
            st.markdown("**Possíveis correspondências para conferência manual**")
            for pista in diagnostico_propostas["pistas"][:10]:
                candidatos_txt = ", ".join(
                    str(c["id"]) + " (" + str(c["origem"]) + ")"
                    for c in pista["candidatos"][:3]
                )
                st.write(
                    "• Proposta " + pista["numero_proposta"]
                    + " · possível atendimento: " + candidatos_txt
                )
            st.caption(
                "Correspondências usam apenas número de WhatsApp; não comprovam que se trata "
                "do mesmo pedido. Nenhum vínculo é criado por esta conferência."
            )
        st.markdown("#### 🗂️ HF68 — Fila de conferência manual do Histórico")
        fila_hf68 = fila_conferencia_vinculos(itens, historico)
        st.metric("Registros para conferir", fila_hf68["total"])
        st.caption(
            "Somente leitura: identifica registros antigos com vínculo ausente, inválido "
            "ou ambíguo. Telefone é apenas pista. Nenhuma proposta, atendimento, "
            "cliente ou origem é alterado automaticamente."
        )
        if fila_hf68["registros"]:
            st.markdown("**HF69 — Pesquisa e filtros de pendências**")
            filtro_numero_hf69, filtro_situacao_hf69 = st.columns([2, 2])
            numero_hf69 = filtro_numero_hf69.text_input(
                "Pesquisar número do orçamento",
                key="hf69_busca_numero_orcamento",
                placeholder="Digite todo ou parte do número",
            )
            situacoes_hf69 = sorted(fila_hf68["por_situacao"])
            situacao_hf69 = filtro_situacao_hf69.selectbox(
                "Filtrar tipo de pendência",
                ["Todas"] + situacoes_hf69,
                key="hf69_filtro_tipo_pendencia",
            )
            registros_filtrados_hf69 = filtrar_fila_vinculos(
                fila_hf68["registros"], numero_hf69, situacao_hf69
            )
            st.caption(
                f"Exibindo {len(registros_filtrados_hf69)} de "
                f"{fila_hf68['total']} registros para conferência."
            )
            if registros_filtrados_hf69:
                st.dataframe(
                    pd.DataFrame(registros_filtrados_hf69),
                    hide_index=True,
                    use_container_width=True,
                )
            else:
                st.info("Nenhum registro corresponde à pesquisa ou ao filtro selecionado.")
            st.caption(
                "Antes de corrigir qualquer registro no fluxo oficial, confira o "
                "orçamento, o atendimento e a conversa original. Números e IDs "
                "duplicados exigem revisão individual."
            )
        else:
            st.success("Nenhuma pendência de vínculo identificada nesta conferência.")

        st.info(
            "Para novos orçamentos, inicie a proposta pela Caixa unificada, usando a ação "
            "Orçamento no atendimento correspondente. Isso preserva a origem sem precisar "
            "adivinhar a associação depois."
        )

        st.info(
            "Fluxo correto: identificar um contato real → registrar o canal de origem "
            "→ continuar o atendimento no WhatsApp → vincular o orçamento real "
            "→ confirmar a venda somente após aprovação. Nenhuma etapa é avançada automaticamente."
        )

    tab_fila, tab_funil, tab_conteudos, tab_retornos, tab_resultados = st.tabs([
        "📥 Fila de captação", "📊 Conversão por canal",
        "🎬 Conteúdos que geram contatos", "🔔 Retornos de orçamentos",
        "📈 Produtos e vendas aprovadas",
    ])

    with tab_fila:
        # HF180: campo de pesquisa em largura total para evitar corte no celular.
        # Mantém os mesmos filtros e chaves de estado, sem mudar a consulta.
        busca = st.text_input(
            "Pesquisar oportunidade", key="opp_busca",
            placeholder="Cliente, conteúdo, campanha ou produto",
        ).strip().casefold()
        f2, f3 = st.columns(2, gap="small")
        canal = f2.selectbox("Canal de origem", ["Todos"] + CANAIS_CAPTACAO, key="opp_canal")
        etapa_f = f3.selectbox("Etapa", ["Todas"] + ETAPAS_CAPTACAO, key="opp_etapa")

        lista = []
        for item in captacoes:
            texto = " ".join(str(item.get(k, "")) for k in ("cliente", "mensagem", "conteudo_titulo", "campanha", "produto_interesse")).casefold()
            if busca and busca not in texto:
                continue
            if canal != "Todos" and _origem(item) != canal:
                continue
            if etapa_f != "Todas" and _etapa(item) != etapa_f:
                continue
            lista.append(item)
        lista.sort(key=lambda x: (ETAPAS_CAPTACAO.index(_etapa(x)) if _etapa(x) in ETAPAS_CAPTACAO else 99, str(x.get("criado_em", ""))))

        if not lista:
            st.info("Nenhuma oportunidade encontrada.")

        # HF177: pesquisa e filtros abrangem todos os registros.
        # Apenas a renderizacao dos formularios e paginada.
        from paginacao_captacao_hf177 import pagina_fila_hf177
        paginacao_previa_hf177 = pagina_fila_hf177(lista)
        # HF186: filtro/pesquisa alterado volta a pagina 1, mesmo se a pagina
        # anterior ainda existir no novo resultado. Ajusta ANTES do widget.
        from estado_pagina_captacao_hf186 import ajustar_pagina_filtros_hf186
        contexto_filtros_hf186 = (busca, canal, etapa_f)
        st.session_state["hf177_pagina_fila"] = ajustar_pagina_filtros_hf186(
            st.session_state.get("hf177_pagina_fila", 1),
            st.session_state.get("_hf186_contexto_captacao"),
            contexto_filtros_hf186,
            paginacao_previa_hf177["paginas"],
        )
        st.session_state["_hf186_contexto_captacao"] = contexto_filtros_hf186
        if paginacao_previa_hf177["paginas"] > 1:
            # Quando os filtros mudam, uma pagina anteriormente escolhida pode
            # deixar de existir. Corrigir somente o estado da interface.
            if "hf177_pagina_fila" in st.session_state:
                pagina_anterior_hf177 = st.session_state["hf177_pagina_fila"]
                if (type(pagina_anterior_hf177) is not int
                        or pagina_anterior_hf177 < 1
                        or pagina_anterior_hf177 > paginacao_previa_hf177["paginas"]):
                    st.session_state["hf177_pagina_fila"] = 1
            pagina_escolhida_hf177 = st.number_input(
                "Página da fila de captação",
                min_value=1,
                max_value=paginacao_previa_hf177["paginas"],
                value=1,
                step=1,
                key="hf177_pagina_fila",
            )
        else:
            pagina_escolhida_hf177 = 1
        paginacao_hf177 = pagina_fila_hf177(lista, pagina=int(pagina_escolhida_hf177))
        if lista:
            st.caption(
                f"Exibindo {paginacao_hf177['inicio'] + 1}–{paginacao_hf177['fim']} "
                f"de {paginacao_hf177['total']} oportunidades filtradas. "
                "A pesquisa abrange todos os registros."
            )

        # HF181: diagnosticar em TODA a base, não apenas na página ou nos filtros.
        from ids_captacao_hf181 import validar_ids_captacao_hf181, estado_id_captacao_hf181
        diagnostico_ids_hf181 = validar_ids_captacao_hf181(itens)
        # HF182: visão agregada da base inteira, sem expor dados de clientes.
        from conferencia_ids_captacao_hf182 import resumo_ids_captacao_hf182
        resumo_ids_hf182 = resumo_ids_captacao_hf182(itens, diagnostico_ids_hf181)
        if resumo_ids_hf182["pendentes"]:
            st.warning(
                f"Conferência de identificadores: {resumo_ids_hf182['pendentes']} "
                f"atendimento(s) com ID ausente, repetido ou inválido. "
                "Eles permanecem visíveis somente para consulta; nenhuma correção é automática."
            )
            st.caption(
                f"IDs repetidos: {resumo_ids_hf182['repetidos']} · "
                f"ausentes: {resumo_ids_hf182['ausentes']} · "
                f"inválidos: {resumo_ids_hf182['invalidos']}. "
                "Totais de toda a base, independentemente da pesquisa e da página atual."
            )
        for item in paginacao_hf177["registros"]:
            origem = _origem(item)
            etapa_atual = _etapa(item)
            situacao_id_hf181 = estado_id_captacao_hf181(item, diagnostico_ids_hf181)
            titulo = f"{ICONE_CANAL.get(origem, '📨')} {item.get('cliente', 'Contato')} · {etapa_atual}"
            with st.expander(titulo):
                if situacao_id_hf181 != "seguro":
                    st.warning(
                        "ID de atendimento " + (
                            "repetido" if situacao_id_hf181 == "repetido" else "ausente ou inválido"
                        ) + ". Edição e ações desabilitadas para evitar modificar outro registro. "
                        "Confira o cadastro original antes de corrigir o identificador."
                    )
                    # HF182: dados de contexto somente leitura para conferência manual.
                    # Nunca criar widgets ou ações associados ao ID ambíguo.
                    st.write(f"**Mensagem registrada:** {item.get('mensagem') or 'Sem mensagem registrada'}")
                    st.caption(
                        f"Origem: {origem} · Etapa: {etapa_atual} · "
                        f"Conteúdo: {item.get('conteudo_titulo') or 'Não identificado'}"
                    )
                    if item.get("produto_interesse"):
                        st.caption(f"Produto informado: {item.get('produto_interesse')}")
                    st.caption("Conferir o atendimento original antes de qualquer ajuste de ID no cadastro oficial.")
                    continue
                # HF188: campos da ficha em largura total, sem coluna lateral estreita.
                esq, dir_ = st.container(), st.container()
                with esq:
                    st.write(f"**Mensagem:** {item.get('mensagem') or 'Sem mensagem registrada'}")
                    st.caption(f"Origem: **{origem}** · Tipo: {item.get('tipo_conteudo') or 'Não identificado'} · Motivo: {item.get('motivo_contato') or 'Não classificado'}")
                    if item.get("conteudo_titulo"):
                        st.write(f"**Conteúdo que gerou o contato:** {item.get('conteudo_titulo')}")
                    if item.get("campanha") or item.get("produto_interesse"):
                        st.caption(f"Campanha: {item.get('campanha') or '—'} · Produto: {item.get('produto_interesse') or '—'}")
                    # HF112: apenas atendimento real com produto informado; consulta exata ao Catalogo Oficial.
                    if str(item.get("produto_interesse") or "").strip() and catalogo_produtos:
                        from oportunidades_3d_vinculo_service import encontrar_produto_3d_exato
                        _match_3d_hf112 = encontrar_produto_3d_exato(
                            str(item.get("produto_interesse") or ""), catalogo_produtos
                        )
                        if _match_3d_hf112:
                            st.info(
                                f"🧊 Modelo 3D no Catálogo Oficial: {_match_3d_hf112['nome']} "
                                f"· {_match_3d_hf112['subcategoria']}"
                                + (f" · Preço cadastrado: R$ {_match_3d_hf112['preco']}" if _match_3d_hf112["preco"] else " · Preço sob consulta")
                            )
                            st.caption("Conferência somente leitura. Utilize o fluxo de orçamento existente para registrar uma proposta.")
                    if item.get("conteudo_url"):
                        st.link_button("🔗 Abrir conteúdo original", str(item.get("conteudo_url")), width="content")
                    st.caption(f"Canal de atendimento: **{item.get('canal_atendimento') or ('WhatsApp' if 'WhatsApp' in etapa_atual else 'Canal de origem')}**")
                with dir_:
                    nova_etapa = st.selectbox("Etapa da captação", ETAPAS_CAPTACAO, index=ETAPAS_CAPTACAO.index(etapa_atual) if etapa_atual in ETAPAS_CAPTACAO else 0, key=f"opp_etapa_{item.get('id')}")
                    motivo = st.selectbox("Motivo do contato", MOTIVOS_CONTATO, index=MOTIVOS_CONTATO.index(item.get("motivo_contato")) if item.get("motivo_contato") in MOTIVOS_CONTATO else 0, key=f"opp_motivo_{item.get('id')}")
                    whatsapp = st.text_input("WhatsApp", value=str(item.get("telefone") or ""), key=f"opp_wa_{item.get('id')}")

                with st.expander("✏️ Fonte da venda / conteúdo", expanded=False):
                    # HF188: rótulos longos não ficam comprimidos no celular.
                    s1, s2 = st.container(), st.container()
                    tipo = s1.selectbox("Tipo de conteúdo", TIPOS_CONTEUDO, index=TIPOS_CONTEUDO.index(item.get("tipo_conteudo")) if item.get("tipo_conteudo") in TIPOS_CONTEUDO else len(TIPOS_CONTEUDO)-1, key=f"opp_tipo_{item.get('id')}")
                    titulo_conteudo = s2.text_input("Nome do post, Reel, vídeo ou página", value=str(item.get("conteudo_titulo") or ""), key=f"opp_titulo_{item.get('id')}")
                    # HF113: seletor opcional, sempre iniciado por acao humana.
                    # Colocar antes do text_input permite atualizar o rascunho de forma segura.
                    _produto_key_hf113 = f"opp_prod_{item.get('id')}"
                    if _produto_key_hf113 not in st.session_state:
                        st.session_state[_produto_key_hf113] = str(item.get("produto_interesse") or "")
                    if catalogo_produtos:
                        from oportunidades_3d_seletor_service import opcoes_modelos_3d
                        _opcoes_3d_hf113 = opcoes_modelos_3d(catalogo_produtos)
                        if _opcoes_3d_hf113:
                            _seletor_3d_hf113 = st.selectbox(
                                "Selecionar modelo 3D do Catálogo Oficial (opcional)",
                                ["Não alterar produto informado"] + _opcoes_3d_hf113,
                                key=f"opp_modelo_3d_hf113_{item.get('id')}",
                            )
                            if st.button("🧊 Usar modelo 3D selecionado", key=f"opp_usar_3d_hf113_{item.get('id')}", 
                                         disabled=_seletor_3d_hf113 == "Não alterar produto informado"):
                                st.session_state[_produto_key_hf113] = _seletor_3d_hf113
                                st.info("Modelo aplicado ao campo abaixo. Clique em Salvar para registrar no atendimento.")
                    s3, s4 = st.container(), st.container()
                    campanha = s3.text_input("Campanha", value=str(item.get("campanha") or ""), key=f"opp_camp_{item.get('id')}")
                    produto = s4.text_input("Produto relacionado", key=_produto_key_hf113)
                    url = st.text_input("Link do conteúdo", value=str(item.get("conteudo_url") or ""), key=f"opp_url_{item.get('id')}")

                mensagem_convite = (
                    f"Olá, {item.get('cliente', '').strip() or 'tudo bem'}! 😊 Para enviarmos catálogo, valores e detalhes personalizados, "
                    "continue seu atendimento conosco pelo WhatsApp: "
                )
                texto_entrada = f"Olá! Vim do {origem}"
                if titulo_conteudo.strip():
                    texto_entrada += f", pelo conteúdo {titulo_conteudo.strip()}"
                texto_entrada += ", e gostaria de atendimento/orçamento."
                wa_empresa = ""
                try:
                    wa_empresa = str(st.secrets.get("WHATSAPP_PUBLIC_NUMBER", "")).strip()
                except Exception:
                    pass
                numero_empresa = _telefone(wa_empresa)
                link_destino = f"https://wa.me/{numero_empresa}?text={urllib.parse.quote(texto_entrada)}" if numero_empresa else ""
                convite_completo = mensagem_convite + (link_destino or "[link do WhatsApp da Alphafest]")
                st.text_area("Mensagem para convidar ao WhatsApp", value=convite_completo, key=f"opp_convite_{item.get('id')}", height=95)

                # HF179: ações em pares, evitando quatro botões estreitos no celular.
                b1, b2 = st.columns(2, gap="small")
                b3, b4 = st.columns(2, gap="small")
                if b1.button("💾 Salvar", key=f"opp_salvar_{item.get('id')}", width="stretch"):
                    anterior = etapa_atual
                    item.update({
                        "etapa_captacao": nova_etapa, "motivo_contato": motivo, "telefone": whatsapp.strip(),
                        "tipo_conteudo": tipo, "conteudo_titulo": titulo_conteudo.strip(), "campanha": campanha.strip(),
                        "produto_interesse": produto.strip(), "conteudo_url": url.strip(), "canal_origem": origem,
                    })
                    if anterior != nova_etapa:
                        _evento(item, f"Captação alterada de {anterior} para {nova_etapa}", now_fn)
                    salvar_atendimentos(dados_at)
                    st.rerun()
                if b2.button("📲 Convite enviado", key=f"opp_convite_enviado_{item.get('id')}", width="stretch"):
                    item.update({"etapa_captacao": "Aguardando migração", "canal_origem": origem, "canal_atendimento": "WhatsApp"})
                    _evento(item, "Convite para continuar o atendimento no WhatsApp enviado", now_fn)
                    salvar_atendimentos(dados_at)
                    st.rerun()
                if b3.button("✅ Migrou ao WhatsApp", key=f"opp_migrou_{item.get('id')}", width="stretch"):
                    item.update({"etapa_captacao": "Em atendimento no WhatsApp", "canal_origem": origem, "canal_atendimento": "WhatsApp", "canal": "WhatsApp", "telefone": whatsapp.strip()})
                    _evento(item, f"Contato migrado de {origem} para WhatsApp", now_fn)
                    salvar_atendimentos(dados_at)
                    st.rerun()
                if b4.button("🗑️ Descartar", key=f"opp_descartar_{item.get('id')}", width="stretch"):
                    item["etapa_captacao"] = "Descartada"
                    _evento(item, "Oportunidade descartada", now_fn)
                    salvar_atendimentos(dados_at)
                    st.rerun()

                # HF270: ação explícita; não interpretar mudança de etapa,
                # convite ou clique no WhatsApp como primeira resposta.
                if item.get("primeira_resposta_confirmada") is True and item.get("primeira_resposta_em"):
                    st.caption(
                        "⏱️ Primeira resposta confirmada manualmente em "
                        + str(item["primeira_resposta_em"])
                        + " · canal: "
                        + str(item.get("primeira_resposta_canal") or "Não informado")
                    )
                else:
                    with st.expander("⏱️ Registrar primeira resposta realizada", expanded=False):
                        st.caption(
                            "Use apenas após enviar uma resposta real ao cliente. "
                            "O Manager guarda o horário desta confirmação, não lê "
                            "o WhatsApp nem recupera respostas antigas."
                        )
                        confirmado_hf270 = st.checkbox(
                            "Confirmo que já respondi este contato",
                            key=f"hf270_confirmar_resposta_{item.get('id')}",
                        )
                        if st.button(
                            "✅ Marcar primeira resposta",
                            key=f"hf270_registrar_resposta_{item.get('id')}",
                            disabled=not confirmado_hf270,
                            width="stretch",
                        ):
                            horario_hf270 = _agora(now_fn)
                            canal_hf270 = str(
                                item.get("canal_atendimento") or origem or "Não informado"
                            )
                            if registrar_primeira_resposta_manual(
                                item, horario_hf270, canal_hf270
                            ):
                                _evento(
                                    item, "Primeira resposta realizada e confirmada manualmente",
                                    now_fn,
                                )
                                salvar_atendimentos(dados_at)
                                st.rerun()
                            else:
                                st.warning("Este contato já tem resposta registrada ou dados inválidos.")

                # Abre o formulário oficial preservando atendimento_id e origem.
                # Não cria proposta ao clicar; a gravação continua no orçamento.
                if abrir_orcamento is not None:
                    possui_proposta = _tem_orcamento_vinculado(item, propostas_map)
                    if possui_proposta:
                        st.caption(
                            "📄 Este atendimento já possui proposta vinculada. "
                            "Consulte o Histórico antes de criar outra."
                        )
                    if st.button(
                        "➕ Criar orçamento a partir deste atendimento",
                        key=f"opp_novo_orcamento_{item.get('id')}",
                        disabled=possui_proposta or not str(item.get("id") or "").strip(),
                        width="stretch",
                        help="Abre a criação oficial com cliente, WhatsApp, mensagem e vínculo do atendimento.",
                    ):
                        abrir_orcamento({
                            "cliente": str(item.get("cliente") or ""),
                            "whatsapp": str(item.get("telefone") or ""),
                            "observacoes": str(item.get("mensagem") or ""),
                            "atendimento_id": str(item.get("id") or ""),
                        })

                # HF179: preservar ações e bloqueios, com largura útil maior.
                r1, r2 = st.columns(2, gap="small")
                r3, _espaco_hf179 = st.columns(2, gap="small")
                if r1.button("🚫 Recusar", key=f"opp_recusar_{item.get('id')}", width="stretch"):
                    item["etapa_captacao"] = "Recusada"
                    _evento(item, "Oportunidade recusada pela política comercial", now_fn)
                    salvar_atendimentos(dados_at)
                    st.rerun()
                if r2.button(
                    "📄 Marcar orçamento", key=f"opp_orcamento_{item.get('id')}",
                    width="stretch", disabled=not _tem_orcamento_vinculado(item, propostas_map),
                    help="Disponível quando houver uma proposta real no Histórico vinculada a este atendimento.",
                ):
                    item["etapa_captacao"] = "Orçamento criado"
                    _evento(item, "Orçamento criado a partir desta oportunidade", now_fn)
                    salvar_atendimentos(dados_at)
                    st.rerun()
                if r3.button(
                    "💰 Marcar venda", key=f"opp_venda_{item.get('id')}",
                    width="stretch", disabled=not _tem_venda_confirmada(item, propostas_map),
                    help="Somente após aprovação oficial de proposta vinculada no Histórico.",
                ):
                    item["etapa_captacao"] = "Venda fechada"
                    _evento(item, "Venda fechada a partir desta oportunidade", now_fn)
                    salvar_atendimentos(dados_at)
                    st.rerun()

    with tab_funil:
        linhas = []
        for canal_nome in sorted(grupos_origem_hf187):
            grupo = grupos_origem_hf187[canal_nome]
            migrados = [i for i in grupo if _etapa(i) in ("Migrou para WhatsApp", "Em atendimento no WhatsApp", "Orçamento criado", "Venda fechada")]
            orcados = [i for i in grupo if _tem_orcamento_vinculado(i, propostas_map)]
            vendas = [i for i in grupo if venda_por_id_hf187.get(str(i.get("id") or ""), False)]
            faturamento = sum(
                valor_por_id_hf187.get(str(i.get("id") or ""), 0.0) for i in grupo
            )
            linhas.append({
                "Canal": canal_nome, "Contatos": len(grupo), "Migraram ao WhatsApp": len(migrados),
                "Orçamentos": len(orcados), "Vendas": len(vendas),
                "Conversão final (%)": round((len(vendas) / len(grupo) * 100), 1) if grupo else 0,
                "Valor aprovado": faturamento,
            })
        if linhas:
            df = pd.DataFrame(linhas).sort_values(["Vendas", "Contatos"], ascending=False)
            st.dataframe(df, width="stretch", hide_index=True, column_config={"Valor aprovado": st.column_config.NumberColumn(format="R$ %.2f")})
            campeao = df.iloc[0]
            st.success(f"🏆 Canal com mais vendas registradas: **{campeao['Canal']}** · {int(campeao['Vendas'])} venda(s) · conversão de {campeao['Conversão final (%)']}%.")
        else:
            st.info("Os indicadores aparecerão conforme as oportunidades forem registradas e tratadas.")

    with tab_conteudos:
        agregado: Dict[str, Dict[str, Any]] = {}
        for item in captacoes:
            titulo = str(item.get("conteudo_titulo") or "Conteúdo não identificado").strip()
            chave = f"{_origem(item)}|{titulo}"
            reg = agregado.setdefault(chave, {"Canal": _origem(item), "Conteúdo": titulo, "Contatos": 0, "WhatsApp": 0, "Orçamentos": 0, "Vendas": 0, "Valor aprovado": 0.0})
            reg["Contatos"] += 1
            if _etapa(item) in ("Migrou para WhatsApp", "Em atendimento no WhatsApp", "Orçamento criado", "Venda fechada"):
                reg["WhatsApp"] += 1
            if _tem_orcamento_vinculado(item, propostas_map):
                reg["Orçamentos"] += 1
            if venda_por_id_hf187.get(str(item.get("id") or ""), False):
                reg["Vendas"] += 1
            reg["Valor aprovado"] += valor_por_id_hf187.get(str(item.get("id") or ""), 0.0)
        if agregado:
            dfc = pd.DataFrame(agregado.values()).sort_values(["Valor aprovado", "Vendas", "Contatos"], ascending=False)
            st.dataframe(dfc, width="stretch", hide_index=True, column_config={"Valor aprovado": st.column_config.NumberColumn(format="R$ %.2f")})
        else:
            st.info("Cadastre o nome do post, Reel, vídeo ou página em cada oportunidade para descobrir quais conteúdos colocam dinheiro no caixa.")

    with tab_resultados:
        st.markdown("#### 📈 Produtos e vendas aprovadas")
        st.caption(
            "Indicadores somente de pedidos com aprovação registrada no Histórico. "
            "Valor aprovado NÃO é dinheiro recebido nem faturamento fiscal. "
            "A origem por canal exige vínculo explícito ao atendimento; sem esse vínculo, não é atribuída."
        )
        hf66_dados = consolidar_vendas_e_produtos(itens, historico)
        hf66_indicadores = hf66_dados["indicadores"]
        ra, rb, rc, rd = st.columns(4)
        ra.metric("Pedidos aprovados", hf66_indicadores["pedidos_aprovados"])
        rb.metric("Atendimentos convertidos", hf66_indicadores["atendimentos_convertidos"])
        rc.metric("Conversão por atendimento", f"{hf66_indicadores['taxa_conversao']:.1f}%")
        rd.metric("Valor de propostas aprovadas", f"R$ {hf66_indicadores['valor_aprovado']:,.2f}")
        st.caption(
            f"{hf66_indicadores['pedidos_atribuidos']} pedido(s) aprovado(s) com origem vinculada. "
            "A taxa é por atendimento identificado, não por quantidade de propostas."
        )
        # HF189: conferência agregada usando a Fonte Única de Status; sem escrita.
        from conferencia_pedidos_hf189 import conferencia_pedidos_hf189
        hf189_resumo = conferencia_pedidos_hf189(historico)
        with st.expander("🔎 Conferência de pedidos, pagamentos e entregas", expanded=False):
            st.caption(
                "Leitura somente dos status oficiais do Histórico, sem nomes ou telefones. "
                "Propostas com número repetido não são classificadas nesta conferência. "
                "Pagamento não registrado não comprova dívida ou falta de recebimento."
            )
            h189_a, h189_b, h189_c = st.columns(3)
            h189_a.metric("Aprovados aguardando entrega", hf189_resumo["aprovados_aguardando_entrega"])
            h189_b.metric("Prontos aguardando entrega", hf189_resumo["prontos_aguardando_entrega"])
            h189_c.metric("Entregues sem pagamento registrado", hf189_resumo["entregues_pagamento_nao_registrado"])
            st.caption(
                "A última contagem exclui faturamento mensal e serve apenas para "
                "conferir o registro financeiro com o atendimento real."
            )
            st.write({
                "Propostas com número duplicado": hf189_resumo["numeros_duplicados"],
                "Registros sem número": hf189_resumo["sem_numero"],
                "Registros inválidos": hf189_resumo["invalidos"],
                "Entregues sem aprovação oficial": hf189_resumo["entregues_sem_aprovacao"],
                "Prontos sem aprovação oficial": hf189_resumo["prontos_sem_aprovacao"],
                "Pagos sem aprovação oficial": hf189_resumo["pagos_sem_aprovacao"],
            })
            # HF217: estados conflitantes e indicadores legados (somente leitura).
            from conferencia_consistencia_pedidos_hf217 import conferencia_consistencia_hf217
            hf217_resumo = conferencia_consistencia_hf217(historico)
            st.markdown("**HF217 — consistência dos status registrados**")
            st.caption(
                "Os alertas podem se sobrepor e não representam quantidade de pedidos. "
                "Entrega implica Pronto na Fonte Única, mesmo sem campo explícito. "
                "Nenhuma correção ou mudança de status é automática."
            )
            st.write({
                "Números repetidos com status divergentes":
                    hf217_resumo["numeros_duplicados_com_status_divergentes"],
                "Registros com status oficial e legado conflitantes":
                    hf217_resumo["registros_com_alias_status_conflitante"],
                "Registros com marcadores de status ambíguos":
                    hf217_resumo["registros_com_marcador_status_ambiguo"],
                "Cancelados com progresso operacional registrado":
                    hf217_resumo["cancelados_com_progresso_operacional"],
                "Entregues sem Pronto explícito no registro":
                    hf217_resumo["entregues_sem_pronto_explicito"],
            })
            if hf217_resumo["alertas_para_conferencia"]:
                st.warning("HF217: confira os marcadores de status no Histórico. Nenhum pedido foi alterado.")
            if hf189_resumo["pendencias_estruturais"]:
                st.warning("Existem registros a conferir manualmente no Histórico oficial.")
            else:
                st.caption("Sem alertas estruturais nesta conferência agregada.")

        st.markdown("##### 📣 Canais com pedidos aprovados")
        if hf66_dados["por_canal"]:
            st.dataframe(
                pd.DataFrame(hf66_dados["por_canal"]),
                width="stretch", hide_index=True,
                column_config={
                    "Valor aprovado (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                    "Conversão (%)": st.column_config.NumberColumn(format="%.1f%%"),
                },
            )
        else:
            st.info("Ainda não há atendimentos com identificador para calcular conversão por canal.")
        st.markdown("##### 🎁 Produtos presentes em pedidos aprovados")
        st.caption("O valor bruto dos itens não inclui descontos nem frete e não representa recebimento.")
        if hf66_dados["por_produto"]:
            st.dataframe(
                pd.DataFrame(hf66_dados["por_produto"]),
                width="stretch", hide_index=True,
                column_config={
                    "Bruto dos itens (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                },
            )
        else:
            st.info("Nenhum produto identificado em pedido aprovado no Histórico.")
        st.divider()
        st.markdown("##### 🌱 Próximas ações orgânicas sugeridas")
        sugestoes_hf67 = sugerir_acoes_organicas(hf66_dados)
        if sugestoes_hf67["cobertura_atribuicao"] is not None:
            st.caption(
                f"Cobertura de origem vinculada: {sugestoes_hf67['cobertura_atribuicao']:.1f}% "
                "dos pedidos aprovados. Origem de venda só é confirmada por vínculo oficial."
            )
        else:
            st.caption("Cobertura de origem ainda não calculável: não há pedidos aprovados.")
        for sugestao_hf67 in sugestoes_hf67["acoes"]:
            with st.container(border=True):
                st.markdown("**" + sugestao_hf67["titulo"] + "**")
                st.write(sugestao_hf67["descricao"])
        st.caption(sugestoes_hf67["observacao"])

        # HF219: comparar SOMENTE interesse explicito de ID unico com nomes
        # sem ambiguidade do Catalogo marcado para site. Sem rastrear visitas.
        from demanda_organica_produtos_hf219 import sinais_demanda_organica_hf219
        hf219_demanda = sinais_demanda_organica_hf219(
            itens, hf66_dados, catalogo_produtos
        )
        st.markdown("##### 🔎 Produtos procurados e pedidos aprovados — HF219")
        st.caption(
            "Somente produtos do Catálogo marcados para o site. Um atendimento "
            "com interesse não é uma visita nem equivale a um cliente único. "
            "O histórico de aprovação considera o menor total comprovável "
            "por denominação; nomes alternativos não são somados."
        )
        if hf219_demanda["destaques"]:
            st.dataframe(
                pd.DataFrame(hf219_demanda["destaques"]),
                width="stretch", hide_index=True,
            )
            st.caption(
                "As próximas ações são sugestões para revisão manual; "
                "nenhum post, mensagem, campanha ou pedido foi criado."
            )
        else:
            st.info(
                "Ainda não há pelo menos 3 atendimentos de IDs únicos "
                "com interesse explícito e correspondência exata a um "
                "produto marcado para o site. Continue registrando "
                "os interesses sem tentar atribuir visitas anônimas."
            )
        with st.expander("Qualidade dos dados de interesse — HF219"):
            st.write({
                "Produtos publicados elegíveis no Catálogo":
                    hf219_demanda["produtos_catalogo_publico"],
                "Interesses sem correspondência exata":
                    hf219_demanda["qualidade"]["interesses_sem_correspondencia"],
                "Interesses com nome/alias ambíguo":
                    hf219_demanda["qualidade"]["interesses_com_alias_ambiguo"],
                "Interesses com ID ausente":
                    hf219_demanda["qualidade"]["atendimentos_sem_id"],
                "Interesses com ID repetido":
                    hf219_demanda["qualidade"]["atendimentos_id_duplicado"],
                "Interesses descartados pela etapa":
                    hf219_demanda["qualidade"]["interesses_em_etapas_descartadas"],
            })
            st.caption(hf219_demanda["observacao"])

        hf66_problemas = hf66_dados["diagnostico"]
        with st.expander("🔎 Conferência de vínculos e qualidade dos dados"):
            st.caption(
                "Registros antigos sem atendimento_id continuam no total de pedidos e produtos, "
                "mas não são atribuídos a um canal por suposição. "
                "Números repetidos ficam excluídos dos totais de vendas e produtos até revisão; "
                "IDs de atendimento repetidos ficam excluídos da atribuição por origem."
            )
            st.write({
                "Propostas aprovadas sem vínculo": hf66_problemas["aprovadas_sem_atendimento"],
                "Propostas aprovadas com vínculo inválido": hf66_problemas["aprovadas_vinculo_invalido"],
                "Pedidos sem valor confiável": hf66_problemas["pedidos_sem_total_confiavel"],
                "Itens sem preço/quantidade válida": hf66_problemas["itens_sem_valor_unitario"],
                "Números de proposta repetidos": hf66_problemas["numeros_repetidos"],
                "Registros de propostas ambíguas não contabilizados": hf66_problemas["propostas_ambiguas_excluidas"],
                "IDs de atendimento repetidos": hf66_problemas["ids_atendimento_repetidos"],
            })

    with tab_retornos:
        # HF185: somente fichas com número único entram em ações de retorno.
        # O diagnóstico do funil continua consultando o Histórico integral.
        from historico_unico_hf185 import filtrar_propostas_unicas_hf185
        filtro_hf185 = filtrar_propostas_unicas_hf185(historico)
        historico_seguro_hf185 = filtro_hf185["propostas"]
        if filtro_hf185["numeros_ambiguos"]:
            st.warning(
                f"{filtro_hf185['numeros_ambiguos']} número(s) de proposta duplicado(s) "
                "no Histórico. Essas fichas não são exibidas nas ações de registrar "
                "envio ou acompanhar retorno. Confira manualmente no Histórico."
            )
        st.markdown("#### 📋 Orçamentos sem registro de envio")
        st.caption(
            "Estes orçamentos ainda não têm envio registrado no Manager. "
            "Isso NÃO significa que o cliente não recebeu a proposta. "
            "A confirmação abaixo não envia mensagem e não marca venda."
        )
        propostas_sem_envio = listar_sem_registro_envio(historico)
        st.metric("Propostas sem registro de envio", len(propostas_sem_envio))
        if propostas_sem_envio:
            busca_sem_envio = st.text_input(
                "Localizar proposta sem registro de envio",
                placeholder="Número ou nome do cliente",
                key="hf63_busca_sem_envio",
            ).strip().casefold()
            filtradas_sem_envio = [
                p for p in propostas_sem_envio
                if not busca_sem_envio or busca_sem_envio in (
                    str(p.get("numero_proposta") or "") + " "
                    + str(p.get("cliente_nome") or p.get("cliente") or "")
                ).casefold()
            ]
            st.caption(
                f"{len(filtradas_sem_envio)} proposta(s) encontrada(s). "
                "Mostrando até 30 por página para manter o Manager leve."
            )
            # HF178: a mesma paginação testada na fila de captação.
            # Sempre recalcular após a busca, sem alterar a fonte ou os envios.
            from paginacao_captacao_hf177 import pagina_fila_hf177
            previa_sem_envio_hf178 = pagina_fila_hf177(filtradas_sem_envio, tamanho=30)
            chave_pagina_hf178 = "hf63_pagina_sem_envio"
            paginas_hf178 = previa_sem_envio_hf178["paginas"]
            if chave_pagina_hf178 in st.session_state:
                pagina_salva_hf178 = st.session_state[chave_pagina_hf178]
                if (type(pagina_salva_hf178) is not int
                        or not 1 <= pagina_salva_hf178 <= paginas_hf178):
                    st.session_state[chave_pagina_hf178] = 1
            if paginas_hf178 > 1:
                pagina_sem_envio = st.number_input(
                    "Página das propostas sem registro",
                    min_value=1,
                    max_value=paginas_hf178,
                    value=1,
                    step=1,
                    key=chave_pagina_hf178,
                )
            else:
                pagina_sem_envio = 1
            paginacao_sem_envio_hf178 = pagina_fila_hf177(
                filtradas_sem_envio, pagina=int(pagina_sem_envio), tamanho=30
            )
            for proposta_sem in paginacao_sem_envio_hf178["registros"]:
                numero_sem = str(proposta_sem.get("numero_proposta") or "").strip()
                nome_sem = str(proposta_sem.get("cliente_nome") or proposta_sem.get("cliente") or "Cliente")
                data_sem = str(proposta_sem.get("data_geracao") or proposta_sem.get("data") or "Data não informada")
                with st.expander(f"📄 {numero_sem} · {nome_sem} · {data_sem}"):
                    st.info(
                        "Confira primeiro a conversa real no WhatsApp. "
                        "Só registre se o orçamento já foi efetivamente enviado ao cliente."
                    )
                    if registrar_envio is None:
                        st.caption("Para registrar o envio, abra esta proposta em Operação → Histórico.")
                    else:
                        ciente_sem = st.checkbox(
                            "Confirmo que enviei este orçamento ao cliente",
                            key=f"hf63_confirmar_envio_{numero_sem}",
                        )
                        if st.button(
                            "✅ Registrar envio já realizado",
                            key=f"hf63_registrar_envio_{numero_sem}",
                            disabled=not ciente_sem,
                            width="stretch",
                        ):
                            ok_envio, _proposta_atual, msg_envio = registrar_envio(numero_sem)
                            if ok_envio:
                                st.success(f"Envio confirmado para a proposta {numero_sem}.")
                                st.rerun()
                            else:
                                st.error(msg_envio or "Não foi possível confirmar o registro.")
        else:
            st.success(
                "Não foram encontradas propostas abertas sem registro de envio. "
                "Consulte abaixo os retornos das propostas já registradas."
            )
        st.divider()
        st.markdown("#### 🔔 Lembretes de orçamentos enviados")
        st.caption(
            "Acompanhamento assistido, calculado a partir das propostas reais do Histórico. "
            "Não envia WhatsApp ou Telegram, não registra um contato e não altera pedidos."
        )
        hoje = (now_fn() if now_fn else datetime.now()).date()
        retornos = montar_retornos_comerciais(historico_seguro_hf185, hoje, limite=200)
        agir = [item for item in retornos if item.get("nivel") != "aguardar"]
        alta = sum(item.get("nivel") in ("alta", "urgente") for item in agir)
        c1, c2, c3 = st.columns(3)
        c1.metric("Retornos a conferir", len(agir))
        c2.metric("Prioridade alta ou urgente", alta)
        c3.metric("Aguardar cliente", len(retornos) - len(agir))
        # HF74: resumo no topo; detalhes antigos permanecem acessiveis,
        # sem duplicar indicadores na primeira visualizacao.
        quadro_hf70 = quadro_prioridades_hf70(
            fila_hf68["registros"], agir, propostas_sem_envio
        )
        st.markdown("#### 📅 Painel comercial do dia")
        # HF148: diagnóstico agregado sem reclassificar a Fonte Única de Status.
        from funil_comercial_hf148 import diagnostico_funil_hf148
        funil_hf148 = diagnostico_funil_hf148(historico)
        from qualidade_funil_hf150 import avaliar_qualidade_funil_hf150
        qualidade_hf150 = avaliar_qualidade_funil_hf150(funil_hf148)
        with st.expander("📊 Jornada dos orçamentos — diagnóstico HF148", expanded=False):
            st.caption(
                "HF150 — Qualidade dos dados: " + qualidade_hf150["mensagem"]
                + " Taxa de conversão indisponível até validação da base e"
                " definição formal do denominador comercial."
            )
            if qualidade_hf150["estado"] in ("dados_inconsistentes", "dados_insuficientes"):
                st.error("Indicadores exigem conferência antes de serem utilizados.")
            elif qualidade_hf150["estado"] == "revisao_necessaria":
                st.warning(
                    f"{qualidade_hf150['conferencias']} registro(s) com necessidade "
                    "de conferência estrutural; não representa clientes distintos."
                )
            st.caption(
                "Indicadores do Histórico por número da proposta, não representam "
                "mensagens recebidas, conversão validada ou pagamento."
            )
            f1, f2, f3, f4 = st.columns(4)
            f1.metric("Propostas identificadas", funil_hf148["total_identificadas"])
            f2.metric("Aprovadas não encerradas", funil_hf148["aprovadas_nao_encerradas"])
            f3.metric("Abertas não aprovadas", funil_hf148["abertas_nao_aprovadas"])
            f4.metric("Encerradas", funil_hf148["encerradas"])
            st.caption(
                f"Propostas com classificação confiável: {funil_hf148['propostas_classificaveis']}. "
                f"Aguardando conferência por número duplicado: {funil_hf148['propostas_ambiguas']}. "
                f"Abertas com registro de envio: {funil_hf148['abertas_com_registro_envio']}. "
                f"Abertas sem registro de envio: {funil_hf148['abertas_sem_registro_envio']}."
            )
            if (funil_hf148["numeros_duplicados"] or funil_hf148["registros_sem_numero"]
                    or funil_hf148["registros_invalidos"]):
                st.warning(
                    "Conferir o Histórico: "
                    f"{funil_hf148['numeros_duplicados']} número(s) repetido(s), "
                    f"{funil_hf148['registros_sem_numero']} registro(s) sem número, "
                    f"{funil_hf148['registros_invalidos']} registro(s) inválido(s). "
                    "Registros inconsistentes não foram considerados novas oportunidades."
                )
        resumo_hf71 = resumo_diario_hf71(
            quadro_hf70, propostas_sem_envio, retornos, hoje
        )
        h1, h2, h3 = st.columns(3)
        h1.metric("Conferências cadastrais", resumo_hf71["conferencias"])
        h2.metric("Propostas sem registro de envio", resumo_hf71["sem_registro_envio"])
        h3.metric("Retornos elegíveis", resumo_hf71["retornos_elegiveis"])
        st.caption(
            f"Prioridades entre os retornos elegíveis: "
            f"{resumo_hf71['urgentes']} urgente(s), "
            f"{resumo_hf71['altos']} alta(s) e "
            f"{resumo_hf71['normais']} normal(is). "
            "São orientações para conferência, não confirmações de silêncio do cliente."
        )
        st.download_button(
            "📥 Baixar resumo diário sem dados pessoais (.txt)",
            data=resumo_hf71["texto"].encode("utf-8"),
            file_name="alphafest-resumo-diario-comercial.txt",
            mime="text/plain",
            key="hf71_resumo_diario_txt",
        )
        st.caption(
            "O resumo contém apenas contagens e recomendações gerais. "
            "Não envia mensagens, não gera campanhas e não modifica o Histórico."
        )
        with st.expander("📂 Detalhes de cadastro e retornos (HF70)", expanded=False):
            col_cadastro_hf70, col_comercial_hf70 = st.columns(2)
            col_cadastro_hf70.metric(
                "Conferência cadastral", quadro_hf70["cadastro_total"]
            )
            col_comercial_hf70.metric(
                "Retornos comerciais elegíveis", quadro_hf70["comercial_total"]
            )
            st.caption(
                "As pendências cadastrais não são oportunidades de venda. "
                "Retornos comerciais dependem da fila de propostas enviadas do Manager; "
                "propostas com vínculo inconsistente ou sem registro de envio "
                "ficam fora desta lista de retornos elegíveis até conferência manual. "
                "Nenhuma mensagem é disparada e nenhum registro é modificado."
            )
            if quadro_hf70["retornos_bloqueados_por_conferencia"]:
                st.info(
                    f"{quadro_hf70['retornos_bloqueados_por_conferencia']} retorno(s) "
                    "da fila oficial exigem conferência cadastral antes de serem "
                    "incluídos nesta visão de prioridades. Consulte a aba de "
                    "retornos e a conferência do Histórico."
                )
            cadastro_hf74, retornos_hf74 = st.tabs(["📂 Cadastros", "💬 Retornos"])
            with cadastro_hf74:
                if quadro_hf70["cadastro"]:
                    st.dataframe(
                        pd.DataFrame(quadro_hf70["cadastro"][:100]),
                        hide_index=True, use_container_width=True,
                    )
                    if len(quadro_hf70["cadastro"]) > 100:
                        st.caption("Exibindo as primeiras 100 pendências; use a pesquisa HF69 para as demais.")
                else:
                    st.success("Nenhuma pendência cadastral identificada.")
            with retornos_hf74:
                if quadro_hf70["comercial"]:
                    st.dataframe(
                        pd.DataFrame(quadro_hf70["comercial"][:100]),
                        hide_index=True, use_container_width=True,
                    )
                    if len(quadro_hf70["comercial"]) > 100:
                        st.caption("Exibindo os primeiros 100 retornos.")
                else:
                    st.info("Nenhum retorno elegível para esta visão.")
        guia_hf74, consulta_hf74 = st.tabs([
            "🧩 Roteiro de conferência", "🔎 Consultar propostas"
        ])
        with guia_hf74:
            st.markdown("#### 🧩 HF72 — Roteiro de conferência do dia")
            roteiro_hf72 = roteiro_diario_hf72(resumo_hf71)
            if roteiro_hf72:
                st.caption(
                    "Ordem sugerida para organizar as conferências, não uma lista "
                    "de tarefas executadas. Nenhuma ação é marcada ou enviada automaticamente."
                )
                st.dataframe(
                    pd.DataFrame(roteiro_hf72),
                    hide_index=True,
                    use_container_width=True,
                )
            else:
                st.success("Nenhuma tarefa sinalizada neste roteiro com os dados atuais.")
            st.download_button(
                "📥 Baixar roteiro do dia sem dados pessoais (.txt)",
                data=texto_roteiro_hf72(
                    roteiro_hf72, resumo_hf71["data"]
                ).encode("utf-8"),
                file_name="alphafest-roteiro-diario-conferencia.txt",
                mime="text/plain",
                key="hf72_roteiro_diario_txt",
            )
        with consulta_hf74:
            st.markdown("#### 🔎 HF73 — Consultar tarefas do roteiro")
            st.caption(
                "Selecione a categoria para consultar os números das propostas nesta "
                "mesma tela. Consulte o Histórico antes de agir; nenhuma mensagem "
                "é enviada e nenhum registro é alterado."
            )
            categorias_hf73 = dict(CATEGORIAS)
            categoria_hf73 = st.selectbox(
                "Categoria para consultar",
                options=list(categorias_hf73),
                format_func=lambda chave: categorias_hf73[chave],
                key="hf73_categoria_roteiro",
            )
            busca_hf73 = st.text_input(
                "Pesquisar número da proposta nesta categoria",
                key="hf73_busca_proposta",
                placeholder="Número completo ou parcial",
            )
            # HF145: paginacao na consulta existente, sem salvar nem alterar propostas.
            consulta_base_hf145 = consultar_categoria_hf73(
                categoria_hf73, quadro_hf70, propostas_sem_envio,
                busca=busca_hf73, limite=30,
            )
            # HF147: ajustar o estado antes de criar o widget Streamlit.
            from paginacao_consulta_hf147 import ajustar_pagina_consulta
            contexto_hf147 = (categoria_hf73, str(busca_hf73 or "").strip().casefold())
            anterior_hf147 = st.session_state.get("_hf147_contexto_consulta")
            st.session_state["hf145_pagina_consulta"] = ajustar_pagina_consulta(
                st.session_state.get("hf145_pagina_consulta", 1),
                anterior_hf147, contexto_hf147,
                consulta_base_hf145["total_paginas"],
            )
            st.session_state["_hf147_contexto_consulta"] = contexto_hf147
            pagina_hf145 = st.number_input(
                "Página da consulta",
                min_value=1,
                max_value=consulta_base_hf145["total_paginas"],
                step=1,
                key="hf145_pagina_consulta",
            )
            consulta_hf73 = consultar_categoria_hf73(
                categoria_hf73, quadro_hf70, propostas_sem_envio,
                busca=busca_hf73, limite=30, pagina=int(pagina_hf145),
            )
            st.caption(
                f"{consulta_hf73['total']} registro(s) encontrado(s). "
                f"Página {consulta_hf73['pagina']} de {consulta_hf73['total_paginas']}; "
                f"exibindo {consulta_hf73['exibidos']} nesta página."
            )
            if consulta_hf73["registros"]:
                st.dataframe(
                    pd.DataFrame(consulta_hf73["registros"]),
                    hide_index=True, use_container_width=True,
                )
                if consulta_hf73["total_paginas"] > 1:
                    st.caption("Use o controle de página acima para consultar os demais registros.")
                # HF164: selecionar o número para copiar com o botão do bloco de código.
                # Sem redirecionar, contactar clientes ou modificar registros.
                from copiar_proposta_hf164 import numeros_copiaveis_hf164
                numeros_hf164 = numeros_copiaveis_hf164(consulta_hf73)
                if numeros_hf164:
                    escolha_hf164 = st.selectbox(
                        "Selecionar proposta para copiar o número",
                        options=numeros_hf164,
                        key="hf164_numero_para_copiar",
                    )
                    st.code(escolha_hf164, language=None)
                    st.caption("Use o ícone de copiar acima e confira o Histórico antes de qualquer contato.")
                    # HF165: consulta local, sem abrir ou editar ficha no Histórico.
                    from previa_historico_hf165 import previa_proposta_hf165
                    previa_hf165 = previa_proposta_hf165(escolha_hf164, historico)
                    with st.expander("🔎 Conferir status da proposta selecionada", expanded=False):
                        if previa_hf165["estado"] == "encontrada":
                            indicadores_hf165 = previa_hf165["indicadores"]
                            st.caption("Status do Histórico oficial; não confirma contato com o cliente.")
                            st.write(
                                "Aprovada: " + ("Sim" if indicadores_hf165["aprovado"] else "Não")
                                + " · Paga: " + ("Sim" if indicadores_hf165["pago"] else "Não")
                                + " · Pronta: " + ("Sim" if indicadores_hf165["pronto"] else "Não")
                                + " · Entregue: " + ("Sim" if indicadores_hf165["entregue"] else "Não")
                            )
                            st.caption(
                                "Situação comercial: "
                                + ("Encerrada" if indicadores_hf165["encerrada"]
                                   else "Concluída" if indicadores_hf165["concluida"]
                                   else "Sem encerramento operacional registrado")
                            )
                            # HF166: sinalizar divergências sem reclassificar a ficha.
                            from alertas_status_hf166 import alertas_status_hf166
                            alertas_hf166 = alertas_status_hf166(previa_hf165)
                            if alertas_hf166["conferir"]:
                                st.warning(
                                    "Conferir status no Histórico: "
                                    + " ".join(alertas_hf166["motivos"])
                                    + " Nenhuma alteração automática foi realizada."
                                )
                        elif previa_hf165["estado"] == "numero_duplicado":
                            st.warning("Número duplicado no Histórico. Confira manualmente as fichas antes de agir.")
                        else:
                            st.info("Proposta não encontrada ou Histórico indisponível. Confira manualmente.")
                # HF163: exportacao manual somente de numeros da pagina atual.
                from exportacao_consulta_hf163 import exportar_pagina_hf163
                exportacao_hf163 = exportar_pagina_hf163(categoria_hf73, consulta_hf73)
                if exportacao_hf163["valido"]:
                    st.download_button(
                        "📥 Baixar números desta página (.txt)",
                        data=exportacao_hf163["texto"].encode("utf-8"),
                        file_name="alphafest-consulta-propostas-hf163.txt",
                        mime="text/plain",
                        key="hf163_exportar_pagina_consulta",
                    )
                else:
                    st.caption("Exportação indisponível: confira os números desta consulta.")
            else:
                st.info("Nenhuma proposta encontrada para esta categoria e pesquisa.")
        if agir:
            resumo = [
                "ALPHAFEST | RETORNOS COMERCIAIS A CONFERIR",
                "Gerado em: " + hoje.strftime("%d/%m/%Y"),
                "Pendentes: " + str(len(agir)),
                "Alta prioridade: " + str(alta),
                "",
                "Lista operacional sem nomes, telefones, valores ou mensagens de clientes:",
            ]
            for item in agir:
                numero = str(item.get("numero_proposta") or "Sem número")
                resumo.append(
                    "Proposta " + numero
                    + " | Prioridade: " + str(item.get("nivel") or "normal")
                    + " | Dias desde último envio: " + str(item.get("dias_sem_retorno") or 0)
                    + " | Ação: " + str(item.get("acao") or "Conferir atendimento")
                )
            resumo.append("")
            resumo.append("Confira os detalhes no Manager antes de qualquer contato. Nenhuma mensagem foi enviada.")
            st.download_button(
                "📥 Baixar resumo de retornos (.txt)",
                data="\n".join(resumo).encode("utf-8"),
                file_name="alphafest-retornos-comerciais.txt",
                mime="text/plain",
                key="opp_retornos_resumo_txt",
            )
        if not agir:
            st.info("Nenhum orçamento com envio registrado precisa de acompanhamento neste momento.")
            st.caption(
                "A fila considera somente propostas marcadas como enviadas no Histórico. "
                "Propostas sem esse registro não entram no acompanhamento, mesmo que já tenham sido criadas. "
                "Depois de realmente enviar o orçamento ao cliente, use **Registrar envio** "
                "no Histórico da proposta (disponível para Jorge). "
                "Não marque como enviado um orçamento que ainda não foi encaminhado."
            )
        else:
            st.caption("Confira o histórico da conversa antes de retomar. Os prazos são sugestões operacionais, não confirmação de silêncio do cliente.")
            for item in agir:
                numero = str(item.get("numero_proposta") or "—")
                cliente = str(item.get("cliente_nome") or "Cliente")
                with st.expander(f"{item.get('nivel', 'normal').upper()} · Proposta {numero} · {cliente}"):
                    st.write(item.get("motivo") or "Revisar o orçamento enviado.")
                    st.write("**Próxima ação:** " + str(item.get("acao") or "Conferir atendimento"))
                    st.caption("Último envio registrado: " + str(item.get("ultimo_contato_em") or "Não informado"))
                    mensagem_retorno_hf65 = st.text_area(
                        "Mensagem sugerida para revisão manual",
                        value=str(item.get("mensagem_sugerida") or ""),
                        key=f"opp_retorno_msg_{numero}",
                        height=95,
                    )
                    st.caption("Edite a mensagem, confira o contato e envie manualmente. Abrir o WhatsApp não confirma envio.")
                    link_retorno_hf65 = link_whatsapp_retorno(
                        str(item.get("whatsapp") or ""), mensagem_retorno_hf65
                    )
                    if link_retorno_hf65:
                        st.link_button(
                            "📱 Abrir conversa no WhatsApp",
                            link_retorno_hf65,
                            width="stretch",
                        )
                    else:
                        st.caption("WhatsApp ausente ou inválido: confirme os dados do cliente no Histórico.")
                    if registrar_retorno_realizado is not None:
                        with st.container(border=True):
                            st.markdown("**✅ Registrar retorno realmente realizado**")
                            st.caption(
                                "Somente após encaminhar a mensagem ao cliente no WhatsApp, "
                                "registre o contato. Nenhuma mensagem será enviada por este botão."
                            )
                            confirma_retorno_hf65 = st.checkbox(
                                "Confirmei que fiz o contato comercial com este cliente",
                                key=f"hf65_confirmar_retorno_{numero}",
                            )
                            if st.button(
                                "✅ Registrar contato realizado",
                                key=f"hf65_registrar_retorno_{numero}",
                                disabled=not confirma_retorno_hf65,
                                width="stretch",
                            ):
                                ok_hf65, aviso_hf65 = registrar_retorno_realizado(numero)
                                if ok_hf65:
                                    st.success("Contato registrado no Histórico oficial. Data do acompanhamento atualizada.")
                                    st.rerun()
                                else:
                                    st.error(aviso_hf65 or "Não foi possível registrar o contato.")

                    # HF64: somente uma decisao manual e rastreavel; tempo decorrido
                    # nao e evidencia de ausencia de resposta.
                    proposta_atual_hf64 = next(
                        (p for p in historico
                         if str((p or {}).get("numero_proposta") or "").strip() == numero),
                        None,
                    )
                    elegivel_hf64, _ = elegibilidade_encerramento(proposta_atual_hf64, hoje)
                    if encerrar_sem_retorno is not None and elegivel_hf64:
                        with st.container(border=True):
                            st.markdown("**📦 Encerrar orçamento sem retorno (manual)**")
                            st.warning(
                                "Use somente depois de conferir a conversa real: "
                                "o prazo sozinho não comprova que o cliente deixou de responder. "
                                "Esta ação preserva a proposta no Histórico e retira da fila de retornos."
                            )
                            confirmar_sem_retorno_hf64 = st.checkbox(
                                "Conferi a conversa e confirmo que não houve retorno e que não virou pedido",
                                key=f"hf64_confirmar_sem_retorno_{numero}",
                            )
                            if st.button(
                                "📦 Marcar como não fechado — sem retorno",
                                key=f"hf64_encerrar_sem_retorno_{numero}",
                                disabled=not confirmar_sem_retorno_hf64,
                                width="stretch",
                            ):
                                ok_hf64, motivo_hf64 = encerrar_sem_retorno(numero)
                                if ok_hf64:
                                    st.success("Proposta encerrada comercialmente. Histórico preservado.")
                                    st.rerun()
                                else:
                                    st.error(motivo_hf64 or "Não foi possível encerrar a proposta.")
