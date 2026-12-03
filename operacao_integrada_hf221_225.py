"""HF221-HF225: operacao observavel com funcoes puras e dados agregados.

Nada grava banco, dispara notificacoes, acessa rede ou expoe registros brutos.
"""
from __future__ import annotations
from collections.abc import Mapping
from datetime import datetime
import math

_LIMIT = 100000000


def _numero(dados, chave):
    valor = dados.get(chave)
    return valor if type(valor) is int and 0 <= valor <= _LIMIT else None


def alertas_hf221(diag):
    """Eventos derivados apenas do diagnostico atual; historico e sessao local."""
    dados = diag if isinstance(diag, Mapping) else {}
    eventos = []
    if dados.get("integridade_ok") is False:
        eventos.append(("integridade", "Atencao", "Diagnostico interno de integridade requer conferencia"))
    if dados.get("supabase_ok") is False:
        eventos.append(("supabase", "Atencao", "Teste interno de conexao nao confirmado"))
    if dados.get("backup_ok") is False:
        eventos.append(("backup", "Atencao", "Registro de backup interno requer conferencia"))
    if dados.get("backup_ok") is not True:
        eventos.append(("continuidade", "Pendente", "Recuperacao externa nao verificada"))
    return [{"codigo": c, "nivel": n, "resumo": m} for c, n, m in eventos]


def registrar_amostra_hf221(historico, diagnostico, instante, limite=20):
    """Apenas lista em memoria. Nao interpreta ausencia de alertas como sistema saudavel."""
    if not isinstance(instante, datetime) or instante.tzinfo is None:
        raise ValueError("Instante deve conter fuso horario")
    anterior = historico if isinstance(historico, list) else []
    amostra = {"instante": instante.isoformat(timespec="seconds"),
               "eventos": alertas_hf221(diagnostico)}
    anteriores_validos = [item for item in anterior if isinstance(item, dict)]
    return (anteriores_validos + [amostra])[-min(max(limite, 1), 20):]


def desempenho_hf222(duracao_segundos):
    """Tempos fornecidos pelo chamador, sem instrumentar operacoes sensiveis."""
    if type(duracao_segundos) not in (int, float) or not math.isfinite(duracao_segundos) or duracao_segundos < 0:
        return {"situacao": "Nao verificado", "duracao_ms": None}
    ms = round(duracao_segundos * 1000)
    return {"situacao": "Medicao local pontual", "duracao_ms": ms}


def visualizacao_mobile_hf223(largura):
    """Configuracao adaptativa de cards, sem JavaScript ou armazenamento."""
    if type(largura) is not int or largura < 0:
        return {"colunas_recomendadas": 1, "largura": "stretch"}
    return {"colunas_recomendadas": 1 if largura < 640 else 2 if largura < 1100 else 4,
            "largura": "stretch"}


def integracoes_hf224(diagnostico, sondagem=None):
    """Nao confundir resposta HTTP com disponibilidade funcional."""
    diag = diagnostico if isinstance(diagnostico, Mapping) else {}
    status = "Conexao reportada" if diag.get("supabase_ok") is True else (
        "Atencao" if diag.get("supabase_ok") is False else "Nao verificado"
    )
    site = "Nao testado"
    if isinstance(sondagem, Mapping):
        site = "HTTP respondendo (somente alcance)" if sondagem.get("estado") == "respondeu" else "Sem sucesso confirmado"
    return [
        {"Integracao": "Supabase interno", "Situacao": status, "Escopo": "Indicador de conexao, sem operacoes de escrita"},
        {"Integracao": "Site publico", "Situacao": site, "Escopo": "Sondagem HTTP manual, sem validar compras"},
        {"Integracao": "Cloudflare", "Situacao": "Nao verificado", "Escopo": "Sem API ou publicacao autenticada"},
        {"Integracao": "Telegram", "Situacao": "Nao verificado", "Escopo": "Nenhuma mensagem enviada"},
        {"Integracao": "Analytics / Search Console", "Situacao": "Nao verificado", "Escopo": "Sem consulta a conta"},
    ]


def resumo_executivo_hf225(indicadores, resultados=None):
    """Agrega somente contadores oficiais; nao mistura receita e propostas."""
    ind = indicadores if isinstance(indicadores, Mapping) else {}
    linhas = [
        ("Atendimentos abertos", "atendimentos_abertos"),
        ("Aguardando aprovacao", "aguardando_aprovacao"),
        ("Pedidos aprovados em andamento", "aprovadas_em_andamento"),
        ("Em producao", "em_producao_operacional"),
        ("Prontos para entrega", "prontos_operacionais"),
        ("Atrasados operacionais", "atrasados_operacionais"),
        ("Pagamentos pendentes", "pagamentos_pendentes"),
    ]
    valores = [{"Indicador": rotulo, "Total": _numero(ind, chave)}
               for rotulo, chave in linhas]
    return {"linhas": valores,
            "pendencias": sum(1 for linha in valores if linha["Total"] is None),
            "fonte": "Indicadores unificados oficiais do Manager",
            "valores_financeiros_inferidos": False,
            "contatos_expostos": False}
