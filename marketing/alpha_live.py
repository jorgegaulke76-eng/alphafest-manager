"""Presença operacional leve e compartilhada do AlphaFest Center Innovation.

Registra somente contexto de trabalho (tela/ação), nunca o conteúdo digitado.
Os dados são compartilhados pelo mesmo documento do Supabase usado pelo app.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
import secrets
import time

import streamlit as st

try:
    import cloud_db
    from cloud_db import load_document, save_document
except Exception:  # fallback resiliente
    cloud_db = load_document = save_document = None

DOC_KEY = "alpha_live_operacao"
LOCAL_PATH = str(Path(__file__).resolve().parent.parent / "alpha_live_operacao.json")
DEFAULT = {"usuarios": {}, "eventos": []}


def _agora() -> datetime:
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("America/Sao_Paulo"))
    except Exception:
        return datetime.now()


def _carregar(*, para_escrita=False) -> dict[str, Any]:
    """Leitura fresca usada em operações de escrita."""
    if load_document is None:
        return dict(DEFAULT)
    if para_escrita and cloud_db.online_configured():
        # Nunca publicar uma cópia local desatualizada em caso de timeout.
        dados = cloud_db.load_document_confirmed(DOC_KEY, DEFAULT)
        if not isinstance(dados, dict):
            raise RuntimeError("Presença indisponível.")
    else:
        dados = load_document(DOC_KEY, LOCAL_PATH, DEFAULT)
    if not isinstance(dados, dict):
        dados = dict(DEFAULT)
    dados.setdefault("usuarios", {})
    dados.setdefault("eventos", [])
    return dados


@st.cache_data(ttl=10, show_spinner=False)
def _carregar_snapshot_leitura() -> dict[str, Any]:
    """HF20: snapshot curto compartilhado entre Alpha Live e Radar.

    Os dois fragmentos atualizam a cada 15s e antes faziam duas leituras do mesmo
    documento. Um TTL de 10s mantém a sensação de tempo real e evita consulta
    duplicada no mesmo ciclo. Escritas continuam usando `_carregar()` fresco.
    """
    dados = _carregar()
    return {
        "usuarios": {str(k): dict(v) for k, v in (dados.get("usuarios") or {}).items() if isinstance(v, dict)},
        "eventos": [dict(x) for x in (dados.get("eventos") or []) if isinstance(x, dict)],
    }


def _salvar(dados: dict[str, Any]) -> bool:
    ok = save_document is not None and save_document(DOC_KEY, dados, LOCAL_PATH)
    try:
        _carregar_snapshot_leitura.clear()
    except Exception:
        pass
    return bool(ok)


def session_id() -> str:
    if "_alpha_live_session_id" not in st.session_state:
        st.session_state["_alpha_live_session_id"] = secrets.token_hex(6)
    return str(st.session_state["_alpha_live_session_id"])


def registrar_atividade(usuario: dict[str, Any] | str, acao: str, modulo: str = "", detalhe: str = "", evento: bool = False) -> None:
    """Atualiza presença e, opcionalmente, registra um evento concluído."""
    if isinstance(usuario, dict):
        nome = str(usuario.get("nome") or "Usuário")
        email = str(usuario.get("email") or nome).lower()
    else:
        nome = str(usuario or "Usuário")
        email = nome.lower()

    chave = f"{email}:{session_id()}"
    estado = (chave, nome, acao, modulo, detalhe)
    anterior, instante = st.session_state.get("_alpha_live_presenca", (None, 0))
    if not evento and estado == anterior and time.monotonic() - instante < 30:
        return

    agora = _agora()
    try:
        dados = _carregar(para_escrita=True)
    except RuntimeError:
        return  # A presença é auxiliar. O atendimento continua disponível.
    dados["usuarios"][chave] = {
        "nome": nome,
        "email": email,
        "sessao": session_id(),
        "acao": str(acao),
        "modulo": str(modulo),
        "detalhe": str(detalhe),
        "atualizado_em": agora.isoformat(),
    }
    if evento:
        dados["eventos"].insert(0, {
            "id": f"EVT-{agora.strftime('%Y%m%d%H%M%S%f')}-{secrets.token_hex(2)}",
            "nome": nome,
            "acao": str(acao),
            "modulo": str(modulo),
            "detalhe": str(detalhe),
            "em": agora.isoformat(),
        })
        dados["eventos"] = dados["eventos"][:120]

    # Remove sessões abandonadas há mais de 24h para o documento não crescer.
    limite = agora - timedelta(hours=24)
    ativos = {}
    for k, item in dados["usuarios"].items():
        try:
            dt = datetime.fromisoformat(str(item.get("atualizado_em", "")))
            if dt.tzinfo is None and agora.tzinfo is not None:
                dt = dt.replace(tzinfo=agora.tzinfo)
            if dt >= limite:
                ativos[k] = item
        except Exception:
            pass
    dados["usuarios"] = ativos
    if _salvar(dados):
        st.session_state["_alpha_live_presenca"] = (estado, time.monotonic())


def obter_operacao_online(expira_segundos: int = 180) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    dados = _carregar_snapshot_leitura()
    agora = _agora()
    limite = agora - timedelta(seconds=max(30, int(expira_segundos)))
    online = []
    for item in dados.get("usuarios", {}).values():
        try:
            dt = datetime.fromisoformat(str(item.get("atualizado_em", "")))
            if dt.tzinfo is None and agora.tzinfo is not None:
                dt = dt.replace(tzinfo=agora.tzinfo)
            if dt >= limite:
                copia = dict(item)
                copia["segundos"] = max(0, int((agora - dt).total_seconds()))
                online.append(copia)
        except Exception:
            continue
    # Uma pessoa pode estar com várias abas ou computadores abertos.
    # Para o painel executivo exibimos somente a atividade mais recente de cada usuário.
    mais_recente: dict[str, dict[str, Any]] = {}
    for item in online:
        identidade = str(item.get("email") or item.get("nome") or "usuario").strip().casefold()
        atual = mais_recente.get(identidade)
        if atual is None or int(item.get("segundos", 0)) < int(atual.get("segundos", 0)):
            mais_recente[identidade] = item
    online = list(mais_recente.values())
    online.sort(key=lambda x: (str(x.get("nome")), int(x.get("segundos", 0))))
    eventos = list(dados.get("eventos", []))[:20]
    return online, eventos


def obter_eventos_recentes(limite: int = 80) -> list[dict[str, Any]]:
    """HF20: retorna a trilha usando o mesmo snapshot curto do Alpha Live."""
    dados = _carregar_snapshot_leitura()
    eventos = dados.get("eventos", []) if isinstance(dados, dict) else []
    if not isinstance(eventos, list):
        return []
    return [dict(x) for x in eventos[:max(1, min(int(limite or 80), 120))] if isinstance(x, dict)]
