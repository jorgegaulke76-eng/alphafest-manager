"""HF231–HF235: leitura eficiente e indicadores conservadores do Painel Executivo.

Todas as funções são puras; nunca expõem registros, credenciais ou identificadores.
A medição de tempo informa observações locais, não comprova ganho de performance.
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
import math

from conferencia_pedidos_hf189 import conferencia_pedidos_hf189

_ETAPAS = (
    ("historico", "Leitura do Histórico"),
    ("atendimentos", "Leitura dos atendimentos"),
    ("producao", "Leitura do Fluxo"),
    ("projecao", "Projeção do Fluxo"),
    ("resultados", "Resultados oficiais"),
    ("indicadores", "Indicadores unificados"),
)


def tempos_painel_hf231(duracoes):
    """Usa apenas seis chaves conhecidas e segundos numéricos finitos."""
    dados = duracoes if isinstance(duracoes, Mapping) else {}
    linhas = []
    for chave, descricao in _ETAPAS:
        valor = dados.get(chave)
        ms = (round(valor * 1000, 1) if type(valor) in (int, float)
              and math.isfinite(valor) and 0 <= valor <= 3600 else None)
        linhas.append({"Etapa": descricao, "Tempo (ms)": ms})
    validos = [linha["Tempo (ms)"] for linha in linhas if linha["Tempo (ms)"] is not None]
    return {
        "linhas": linhas,
        "total_monitorado_ms": round(sum(validos), 1) if len(validos) == len(_ETAPAS) else None,
        "prova_de_melhoria": False,
        "leituras_adicionais": False,
    }


def contadores_painel_hf232(tarefas, atendimentos, *,
                           classe_prazo, minutos_aguardando, registro_hoje):
    """Uma passagem por fonte, descartando listas intermediárias não utilizadas.

    Preserva os critérios previamente usados pelo Painel Executivo.
    Recebe as mesmas coleções já carregadas, sem consultar o banco.
    """
    contagem = {
        "atrasados": 0,
        "urgentes": 0,
        "aguardando_30": 0,
        "atendimentos_hoje": 0,
    }
    for tarefa in tarefas or ():
        if not isinstance(tarefa, Mapping):
            continue
        if classe_prazo(tarefa.get("data_entrega"), tarefa.get("status")) == "Atrasado":
            contagem["atrasados"] += 1
        if str(tarefa.get("prioridade", "")).lower() == "urgente":
            contagem["urgentes"] += 1
    for item in atendimentos or ():
        if not isinstance(item, Mapping):
            continue
        if item.get("status") not in ("Entregue", "Pós-venda", "Arquivado"):
            if minutos_aguardando(item) >= 30:
                contagem["aguardando_30"] += 1
        if registro_hoje(item.get("criado_em") or item.get("data") or item.get("atualizado_em")):
            contagem["atendimentos_hoje"] += 1
    return contagem


_PEDIDOS = (
    ("Propostas com número único", "propostas_confiaveis"),
    ("Números repetidos para conferência", "numeros_duplicados"),
    ("Registros sem número", "sem_numero"),
    ("Registros inválidos", "invalidos"),
    ("Aprovados aguardando entrega", "aprovados_aguardando_entrega"),
    ("Prontos aguardando entrega", "prontos_aguardando_entrega"),
    ("Entregues sem pagamento registrado", "entregues_pagamento_nao_registrado"),
    ("Entregues sem aprovação", "entregues_sem_aprovacao"),
    ("Prontos sem aprovação", "prontos_sem_aprovacao"),
    ("Pagos sem aprovação", "pagos_sem_aprovacao"),
)


def gestao_pedidos_hf234(historico):
    """Reutiliza HF189 para excluir números duplicados das contagens confiáveis."""
    resumo = conferencia_pedidos_hf189(historico)
    linhas = []
    for titulo, chave in _PEDIDOS:
        valor = resumo.get(chave)
        linhas.append({"Indicador": titulo,
                       "Total": valor if type(valor) is int and valor >= 0 else None})
    return {
        "linhas": linhas,
        "fonte": "Conferência oficial HF189",
        "revisao_humana": True,
        "divida_comprovada": False,
        "dados_alterados": False,
    }


def _parse_instante(valor):
    if isinstance(valor, datetime):
        return valor if valor.tzinfo is not None and valor.utcoffset() is not None else None
    if not isinstance(valor, str) or len(valor) > 90:
        return None
    try:
        dt = datetime.fromisoformat(valor.strip().replace("Z", "+00:00"))
        return dt if dt.tzinfo is not None and dt.utcoffset() is not None else None
    except (ValueError, OverflowError):
        return None


def backup_conservador_hf235(ultima_data, *, agora):
    """Registro interno não garante integridade, cópia externa ou restauração."""
    agora = _parse_instante(agora)
    ultima = _parse_instante(ultima_data)
    if agora is None or ultima is None:
        rotulo = "⚪ Não verificado"
        detalhe = "Sem data interna válida com fuso horário."
        horas = None
    else:
        idade = (agora - ultima).total_seconds() / 3600
        if not math.isfinite(idade) or idade < 0:
            rotulo, detalhe, horas = "⚪ Não verificado", "Data inválida ou futura.", None
        elif idade > 30:
            rotulo, detalhe, horas = "🟠 Registro antigo", "Último registro interno ultrapassa 30 horas.", round(idade, 1)
        else:
            rotulo, detalhe, horas = "🟡 Registro recente", "Somente metadado interno; recuperação não comprovada.", round(idade, 1)
    return {"rotulo": rotulo, "detalhe": detalhe, "idade_horas": horas,
            "restauracao_comprovada": False, "integridade_comprovada": False}


def leitura_sessao_hf235(registrada_em, *, agora):
    """Indica idade da última leitura manual na sessão, sem persistência."""
    criado = _parse_instante(registrada_em)
    atual = _parse_instante(agora)
    if criado is None or atual is None:
        return {"rotulo": "Leitura sem horário verificável", "idade_minutos": None}
    minutos = (atual - criado).total_seconds() / 60
    if not math.isfinite(minutos) or minutos < 0:
        return {"rotulo": "Horário inconsistente", "idade_minutos": None}
    return {"rotulo": ("Leitura anterior — atualizar" if minutos > 10
                       else "Leitura registrada nesta sessão"),
            "idade_minutos": round(minutos, 1)}
