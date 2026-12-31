"""Persistência gratuita no Supabase com fallback automático para JSON local.

A aplicação usa uma única tabela ``app_data`` para guardar documentos JSON.
Isso preserva a estrutura atual do sistema e facilita a migração dos arquivos
historico_orcamentos.json e catalogo_db.json sem perda de campos.
"""
from __future__ import annotations

from collections import OrderedDict
from functools import partial
import base64
import copy
import io
import json
import os
import re
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote

import requests
import streamlit as st

try:
    from PIL import Image, ImageOps
except Exception:
    Image = None
    ImageOps = None

TIMEOUT = 10
_SESSION = requests.Session()

# --- Cache de documentos validado por updated_at (redução de egress) ---
# Em 2026-12-30 o Supabase restringiu a conta: egress de 10,94 GB num limite
# de 5,5 GB. A causa é reler documentos inteiros (histórico, catálogo, artes
# em base64 dentro do JSON) a cada rerun/lote do Manager, mesmo sem mudança.
# Este cache guarda a última versão lida/gravada neste processo e valida com
# uma consulta mínima (select=updated_at, ~100 bytes): o documento completo
# só desce de novo quando o updated_at muda. Sem mudança, a resposta cai de
# megabytes para bytes. Não há TTL de validade: toda leitura confere o
# updated_at no banco, então outra sessão (Anna/Jorge) nunca fica invisível
# além da própria consulta — e as gravações CAS continuam condicionais ao
# updated_at, recusando conflito como antes.
_DOC_CACHE: "OrderedDict[tuple[str, str], dict[str, Any]]" = OrderedDict()
_DOC_CACHE_LOCK = threading.Lock()
_DOC_CACHE_MAX = 64

# Imagens/arquivos privados têm nome único e imutável: baixar de novo a cada
# exibição na galeria é egress puro. Cache de bytes com teto de memória.
_BYTES_CACHE: "OrderedDict[tuple[str, str], bytes]" = OrderedDict()
_BYTES_CACHE_LOCK = threading.Lock()
_BYTES_CACHE_MAX_TOTAL = 64 * 1024 * 1024
_BYTES_CACHE_MAX_ITEM = 16 * 1024 * 1024


def _same_updated_at(a: Any, b: Any) -> bool:
    """Compara updated_at tolerando formatos ISO equivalentes do PostgREST."""
    if a == b:
        return bool(a)
    if not a or not b:
        return False
    try:
        da = datetime.fromisoformat(str(a).replace("Z", "+00:00"))
        db = datetime.fromisoformat(str(b).replace("Z", "+00:00"))
        return da == db
    except (TypeError, ValueError):
        return False


def _cache_get(url: str, key: str) -> dict[str, Any] | None:
    with _DOC_CACHE_LOCK:
        entry = _DOC_CACHE.get((url, key))
        if entry is not None:
            _DOC_CACHE.move_to_end((url, key))
        return entry


def _cache_put(url: str, key: str, updated_at: Any, value: Any) -> None:
    # Sem updated_at não há como validar depois: não cachear (linha legada).
    if not updated_at:
        return
    with _DOC_CACHE_LOCK:
        _DOC_CACHE[(url, key)] = {"updated_at": updated_at, "value": copy.deepcopy(value)}
        _DOC_CACHE.move_to_end((url, key))
        while len(_DOC_CACHE) > _DOC_CACHE_MAX:
            _DOC_CACHE.popitem(last=False)


def _cache_drop(url: str, key: str) -> None:
    with _DOC_CACHE_LOCK:
        _DOC_CACHE.pop((url, key), None)


def _clear_document_cache() -> None:
    """Limpa os caches do processo (testes e diagnóstico)."""
    with _DOC_CACHE_LOCK:
        _DOC_CACHE.clear()
    with _BYTES_CACHE_LOCK:
        _BYTES_CACHE.clear()


def _bytes_cache_get(bucket: str, path: str) -> bytes | None:
    with _BYTES_CACHE_LOCK:
        content = _BYTES_CACHE.get((bucket, path))
        if content is not None:
            _BYTES_CACHE.move_to_end((bucket, path))
        return content


def _bytes_cache_put(bucket: str, path: str, content: bytes) -> None:
    if not content or len(content) > _BYTES_CACHE_MAX_ITEM:
        return
    with _BYTES_CACHE_LOCK:
        _BYTES_CACHE[(bucket, path)] = bytes(content)
        _BYTES_CACHE.move_to_end((bucket, path))
        total = sum(len(v) for v in _BYTES_CACHE.values())
        while total > _BYTES_CACHE_MAX_TOTAL and _BYTES_CACHE:
            _, removed = _BYTES_CACHE.popitem(last=False)
            total -= len(removed)


def _bytes_cache_drop(bucket: str, path: str) -> None:
    with _BYTES_CACHE_LOCK:
        _BYTES_CACHE.pop((bucket, path), None)

# 20.4.9-I8.9.2.1 — hotfix da URL real do Supabase no visualizador público.
# Pode ser sobrescrito por st.secrets/env sem alterar o código.
DEFAULT_CATALOG_VIEWER_URL = "https://jorgegaulke76-eng.github.io/alphafest-catalogos/"

__all__ = [
    "online_configured",
    "credential_mode",
    "connection_test",
    "load_startup_documents",
    "prepare_manager_read",
    "load_document",
    "save_document",
    "delete_document",
    "save_document_cas",
    "mutate_document",
    "mutate_list_record",
    "append_list_record",
    "upload_catalog_image",
    "upload_library_file",
    "upload_private_3d_file",
    "read_private_3d_file",
    "delete_private_3d_file",
    "catalog_public_url",
    "catalog_render_url",
    "catalog_render_available",
    "publish_catalog_html",
]


def _secret_or_env(name: str) -> str:
    value = ""
    try:
        value = str(st.secrets.get(name, "") or "").strip()
    except Exception:
        pass
    return value or os.getenv(name, "").strip()


def _config() -> tuple[str, str]:
    """Retorna URL e credencial de servidor.

    I8.13.3: quando disponível, ``SUPABASE_SERVICE_KEY`` tem prioridade sobre
    a chave anônima. O Manager roda no servidor do Streamlit, portanto a chave
    de serviço permanece em Secrets e nunca é enviada ao navegador. Isso permite
    fechar escrita anônima no Supabase sem custo adicional.
    """
    url = _secret_or_env("SUPABASE_URL")
    service_key = _secret_or_env("SUPABASE_SERVICE_KEY")
    anon_key = _secret_or_env("SUPABASE_KEY")
    return url.rstrip("/"), service_key or anon_key


def credential_mode() -> str:
    if _secret_or_env("SUPABASE_SERVICE_KEY"):
        return "service"
    if _secret_or_env("SUPABASE_KEY"):
        return "anon"
    return "none"


def online_configured() -> bool:
    url, key = _config()
    return bool(url and key)


def _headers(extra: dict[str, str] | None = None) -> dict[str, str]:
    """Monta cabeçalhos compatíveis com chaves novas e legadas do Supabase.

    I8.13.3-HF1:
    - ``sb_secret_...`` / ``sb_publishable_...`` são chaves opacas e devem ser
      enviadas em ``apikey``; NÃO podem ser usadas como ``Bearer``.
    - chaves legadas ``anon`` / ``service_role`` são JWTs e continuam usando
      também ``Authorization: Bearer ...`` para compatibilidade.
    """
    _, key = _config()
    headers = {
        "apikey": key,
        "Content-Type": "application/json",
        # Respostas JSON grandes (documentos) comprimidas reduzem o egress.
        "Accept-Encoding": "gzip",
    }

    # As novas chaves do Supabase (sb_*) não são JWTs. Enviá-las como Bearer
    # provoca HTTP 401 / Invalid JWT. Para chaves legadas JWT, mantemos Bearer.
    if key and not key.startswith(("sb_secret_", "sb_publishable_")):
        headers["Authorization"] = f"Bearer {key}"

    if extra:
        headers.update(extra)
    return headers


def _read_local(path: str, default: Any) -> Any:
    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    except (OSError, json.JSONDecodeError, TypeError):
        return default


def _write_local(path: str, value: Any) -> None:
    with open(path, "w", encoding="utf-8") as file:
        json.dump(value, file, ensure_ascii=False, indent=4)


_STARTUP_KEYS = ("config_empresa", "usuarios_config", "atendimentos_db", "system_meta", "backup_config")
# Somente documentos usados nas telas. Nunca aceitar filtros ou chaves arbitrárias.
_BATCH_TYPES = {
    **dict.fromkeys(_STARTUP_KEYS, dict),
    "historico_orcamentos": list, "producao_db": list, "das_mei_controle_db": dict,
    "agenda_anna_snapshots_db": dict, "auditoria_db": list,
    "clientes_db": list, "catalogo_db": list, "orientacoes_thu": dict,
    "faturamento_mensal_db": list, "campanhas_db": list, "marketing_db": dict,
}


def _fetch_updated_at(get, url, headers, key, timeout=TIMEOUT):
    """Consulta mínima de versão: (existe, updated_at). Levanta em erro HTTP."""
    response = get(
        f"{url}/rest/v1/app_data",
        params={"select": "updated_at", "key": f"eq.{key}", "limit": "1"},
        headers=headers, timeout=timeout,
    )
    response.raise_for_status()
    rows = response.json()
    if not isinstance(rows, list):
        raise ValueError("resposta de leitura inválida")
    if not rows or not isinstance(rows[0], dict):
        return False, None
    return True, rows[0].get("updated_at")


def _fetch_document_row(get, url, headers, key, timeout=TIMEOUT):
    """Lê o documento completo e alimenta o cache. None se ausente."""
    response = get(
        f"{url}/rest/v1/app_data",
        params={"select": "value,updated_at", "key": f"eq.{key}", "limit": "1"},
        headers=headers, timeout=timeout,
    )
    response.raise_for_status()
    rows = response.json()
    if not isinstance(rows, list):
        raise ValueError("resposta de leitura inválida")
    if not rows or not isinstance(rows[0], dict):
        _cache_drop(url, key)
        return None
    row = rows[0]
    _cache_put(url, key, row.get("updated_at"), row.get("value"))
    return row


def _cached_or_fetch(get, url, headers, key, timeout=TIMEOUT):
    """Linha {value, updated_at} reusando o cache se a versão não mudou.

    Com cache, primeiro confere só o updated_at (~100 bytes); o documento
    inteiro só é baixado quando outra sessão gravou uma versão nova.
    """
    entry = _cache_get(url, key)
    if entry is not None:
        exists, updated_at = _fetch_updated_at(get, url, headers, key, timeout)
        if not exists:
            _cache_drop(url, key)
            return None
        if _same_updated_at(updated_at, entry["updated_at"]):
            return {"value": copy.deepcopy(entry["value"]), "updated_at": updated_at}
    return _fetch_document_row(get, url, headers, key, timeout)


def _read_batch(get, url, headers, keys):
    """GET sem contingência, importação ou escrita. Ausente não equivale a vazio.

    Documentos já em cache são validados por updated_at numa consulta mínima
    e só os alterados/ausentes no cache descem inteiros — o lote de 30 s do
    Manager deixa de rebaixar histórico/catálogo/clientes sem mudança.
    """
    try:
        cached = {k: _cache_get(url, k) for k in keys}
        if not any(cached.values()):
            response = get(
                f"{url}/rest/v1/app_data",
                params={"select": "key,value,updated_at", "key": "in.(" + ",".join(keys) + ")"},
                headers=headers, timeout=TIMEOUT,
            )
            response.raise_for_status()
            rows = response.json()
            if not isinstance(rows, list):
                return {}
            result = {}
            for row in rows:
                if (isinstance(row, dict) and row.get("key") in keys
                        and isinstance(row.get("value"), _BATCH_TYPES[row["key"]])):
                    _cache_put(url, row["key"], row.get("updated_at"), row["value"])
                    result[row["key"]] = copy.deepcopy(row["value"])
            return result

        # Validação mínima de versão de todas as chaves do lote.
        response = get(
            f"{url}/rest/v1/app_data",
            params={"select": "key,updated_at", "key": "in.(" + ",".join(keys) + ")"},
            headers=headers, timeout=TIMEOUT,
        )
        response.raise_for_status()
        rows = response.json()
        if not isinstance(rows, list):
            return {}
        remote = {row["key"]: row.get("updated_at") for row in rows
                  if isinstance(row, dict) and row.get("key") in keys}
        result: dict[str, Any] = {}
        changed = []
        for key in keys:
            if key not in remote:
                _cache_drop(url, key)  # ausente não equivale a vazio
                continue
            entry = cached.get(key)
            if (entry is not None and _same_updated_at(remote[key], entry["updated_at"])
                    and isinstance(entry["value"], _BATCH_TYPES[key])):
                result[key] = copy.deepcopy(entry["value"])
            else:
                changed.append(key)
        if changed:
            response = get(
                f"{url}/rest/v1/app_data",
                params={"select": "key,value,updated_at",
                        "key": "in.(" + ",".join(changed) + ")"},
                headers=headers, timeout=TIMEOUT,
            )
            response.raise_for_status()
            rows = response.json()
            if not isinstance(rows, list):
                return {}
            for row in rows:
                if (isinstance(row, dict) and row.get("key") in changed
                        and isinstance(row.get("value"), _BATCH_TYPES[row["key"]])):
                    _cache_put(url, row["key"], row.get("updated_at"), row["value"])
                    result[row["key"]] = copy.deepcopy(row["value"])
        return result
    except (requests.RequestException, ValueError, TypeError):
        return {}


def prepare_manager_read(keys, *, parallel=False):
    """Resolve secrets no thread do Streamlit. Workers só fazem GET, sem sessão compartilhada."""
    keys = tuple(dict.fromkeys(keys))
    if not keys or not all(k in _BATCH_TYPES for k in keys) or not online_configured():
        return None
    url, _ = _config()
    return partial(_read_batch, requests.get if parallel else _SESSION.get, url, _headers(), keys)


def load_startup_documents() -> dict[str, Any]:
    """Uma leitura dos documentos comuns do Manager. Nunca importa o JSON local."""
    read = prepare_manager_read(_STARTUP_KEYS)
    return read() if read else {}


def load_document_confirmed(document_key: str, default: Any = None) -> Any:
    """HF65.24.53: leitura confirmada para a conferência final da publicação.

    Ausência confirmada usa só o default explícito. Erro nunca consulta nem
    importa contingência local, nunca grava e nunca é tratado como confirmação.
    A leitura normal do Manager mantém seu fallback em ``load_document``.
    """
    import copy

    if not online_configured():
        raise RuntimeError("A leitura online não está disponível para conferir a publicação.")
    url, _ = _config()
    try:
        # Confirmação continua vindo do banco: com cache, o updated_at remoto
        # precisa bater com o da cópia; mudou, baixa o documento inteiro.
        row = _cached_or_fetch(_SESSION.get, url, _headers(), document_key)
        if row is None:
            return copy.deepcopy(default)
        if "value" not in row:
            raise ValueError("documento sem conteúdo confirmado")
        value = row["value"]
        return copy.deepcopy(default if value is None else value)
    except (requests.RequestException, ValueError, TypeError) as exc:
        raise RuntimeError(
            f"Não foi possível confirmar o conteúdo salvo ({document_key}; {_safe_http_failure(exc)}). Tente novamente antes de publicar."
        ) from None


def load_document(document_key: str, local_path: str, default: Any) -> Any:
    """Carrega do Supabase; se vazio, importa automaticamente o JSON local."""
    if not online_configured():
        return _read_local(local_path, default)

    url, _ = _config()
    try:
        row = _cached_or_fetch(_SESSION.get, url, _headers(), document_key)
        if row is not None:
            value = row.get("value", default)
            return copy.deepcopy(value) if value is not None else default

        local_value = _read_local(local_path, default)
        save_document(document_key, local_value, local_path)
        return local_value
    except (requests.RequestException, ValueError, TypeError):
        return _read_local(local_path, default)



def _timeout_para_documento(value: Any) -> float:
    """Timeout proporcional ao tamanho do documento gravado/lido.

    Documentos editoriais (ex.: site_posts_comerciais_db) guardam as artes em
    base64 dentro do próprio JSON: cada arte comprimida tem até ~320 KB
    (~427 KB em base64) e a gravação CAS lê e regrava o documento inteiro.
    Com o timeout fixo de 10 s, um documento com várias artes estourava
    ReadTimeout no Supabase mesmo com a rede saudável. Documentos pequenos
    mantêm os 10 s; os grandes ganham folga até 60 s.
    """
    try:
        tamanho = len(json.dumps(value, ensure_ascii=False).encode("utf-8"))
    except (TypeError, ValueError):
        return TIMEOUT
    return min(60, TIMEOUT + max(0, tamanho - 300_000) / 150_000)


def save_document(document_key: str, value: Any, local_path: str) -> bool:
    """Persiste com confirmação online antes de atualizar a contingência local.

    I8.13.3 — regra de integridade: quando o Supabase está configurado, uma
    falha online NÃO grava primeiro uma versão local mais nova. Isso evita o
    efeito "salvou na tela, mas voltou depois" causado por duas verdades
    diferentes (cache/local x banco). A cópia local só acompanha um write que
    o banco confirmou.

    Sem configuração online, a cópia local ainda é escrita para diagnóstico e
    uso local, porém o retorno permanece ``False`` porque não houve confirmação
    no banco oficial.
    """
    if not online_configured():
        try:
            _write_local(local_path, value)
        except OSError:
            pass
        return False

    url, _ = _config()
    entry = _cache_get(url, document_key)
    if entry is not None and entry["value"] == value:
        # Nada mudou em relação à última versão confirmada neste processo:
        # regravar só geraria tráfego e um updated_at novo, invalidando o
        # cache das outras sessões e forçando re-download completo nelas.
        try:
            _write_local(local_path, value)
        except OSError:
            pass
        return True
    payload = {
        "key": document_key,
        "value": value,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    # Upsert idempotente: repetir após timeout é seguro (mesma chave/valor).
    for tentativa in range(2):
        try:
            response = _SESSION.post(
                f"{url}/rest/v1/app_data",
                headers=_headers({"Prefer": "resolution=merge-duplicates,return=minimal"}),
                params={"on_conflict": "key"},
                json=payload,
                timeout=_timeout_para_documento(value),
            )
            response.raise_for_status()
            break
        except requests.RequestException:
            if tentativa:
                return False
            time.sleep(1)

    _cache_put(url, document_key, payload["updated_at"], value)
    try:
        _write_local(local_path, value)
    except OSError:
        pass
    return True




def delete_document(document_key: str, local_path: str) -> bool:
    """Remove um documento do banco oficial e da contingência local.

    HF22 — usado pela retenção real dos backups. Quando há Supabase, a remoção
    local só acontece depois de o DELETE online ser confirmado.
    """
    if not online_configured():
        try:
            Path(local_path).unlink(missing_ok=True)
            return True
        except OSError:
            return False

    url, _ = _config()
    try:
        response = _SESSION.delete(
            f"{url}/rest/v1/app_data",
            headers=_headers({"Prefer": "return=minimal"}),
            params={"key": f"eq.{document_key}"},
            timeout=TIMEOUT,
        )
        response.raise_for_status()
    except requests.RequestException:
        return False

    _cache_drop(url, document_key)
    try:
        Path(local_path).unlink(missing_ok=True)
    except OSError:
        pass
    return True



def _safe_http_failure(exc: Exception) -> str:
    """Retorna status HTTP e código público PostgREST, sem expor URL ou tokens."""
    if isinstance(exc, requests.HTTPError):
        response = exc.response
        if response is not None:
            status = response.status_code
            code = ""
            try:
                payload = response.json()
                if isinstance(payload, dict):
                    value = str(payload.get("code") or "")
                    if re.fullmatch(r"[A-Za-z0-9_]{1,24}", value):
                        code = f", código {value}"
            except (ValueError, TypeError):
                pass
            return f"erro:HTTPError (HTTP {status}{code})"
    return f"erro:{type(exc).__name__}"


def save_document_cas(document_key: str, expected_value: Any, value: Any, local_path: str | None, retries: int = 3):
    """Grava um documento somente se ele ainda for a versão que a sessão leu.

    HF19 — proteção genérica contra sobrescrita silenciosa. A sessão entrega em
    ``expected_value`` a cópia que recebeu do banco. Antes de gravar, conferimos
    se o valor remoto continua igual. Se outra sessão (ex.: Jorge/Anna) salvou
    algo entre a leitura e o clique de salvar, a escrita é recusada.

    Retorna ``(ok, motivo)``. Motivos principais: ``online``, ``conflito`` e
    ``erro:<Classe>``. A contingência local nunca é promovida como confirmação
    oficial quando o banco online estiver indisponível. Use local_path=None
    para documentos privados que não devem ter cópia no disco do servidor.
    """
    if not online_configured():
        return False, "sem confirmação online"

    url, _ = _config()
    ultimo_erro = "conflito"
    timeout_doc = _timeout_para_documento(value)

    def _confirmar_local():
        try:
            if local_path is not None:
                _write_local(local_path, value)
        except OSError:
            pass

    for tentativa in range(max(1, int(retries or 1))):
        try:
            # Com o expected em cache, basta conferir o updated_at remoto
            # (~100 bytes) em vez de baixar o documento inteiro com as artes.
            # Mudou a versão, aí sim lê o conteúdo para decidir conflito ou
            # confirmação idempotente, exatamente como antes.
            entry = _cache_get(url, document_key)
            row = None
            ausente = False
            if entry is not None and entry["value"] == expected_value:
                exists, remote_updated_at = _fetch_updated_at(
                    _SESSION.get, url, _headers(), document_key, timeout_doc)
                if not exists:
                    _cache_drop(url, document_key)
                    ausente = True
                elif _same_updated_at(remote_updated_at, entry["updated_at"]):
                    row = {"value": expected_value, "updated_at": remote_updated_at}
            if row is None and not ausente:
                row = _fetch_document_row(
                    _SESSION.get, url, _headers(), document_key, timeout_doc)
            if row is None:
                if expected_value not in (None, [], {}):
                    return False, "conflito: documento remoto ausente"
                novo_updated_at = datetime.now(timezone.utc).isoformat()
                resposta = _SESSION.post(
                    f"{url}/rest/v1/app_data",
                    headers=_headers({"Prefer": "resolution=ignore-duplicates,return=representation"}),
                    params={"on_conflict": "key", "select": "key"},
                    json={"key": document_key, "value": value, "updated_at": novo_updated_at},
                    timeout=timeout_doc,
                )
                resposta.raise_for_status()
                if not resposta.json():
                    return False, "conflito: documento criado em outra sessão"
                _cache_put(url, document_key, novo_updated_at, value)
                _confirmar_local()
                return True, "online"

            remoto = row.get("value")
            updated_at = row.get("updated_at")
            if remoto == value:
                # A gravação desejada já está no banco (ex.: tentativa anterior
                # confirmou no servidor, mas a resposta deu ReadTimeout aqui).
                _cache_put(url, document_key, updated_at, value)
                _confirmar_local()
                return True, "online"
            if remoto != expected_value:
                return False, "conflito: documento alterado em outra sessão"

            novo_updated_at = datetime.now(timezone.utc).isoformat()
            params = {"key": f"eq.{document_key}", "select": "key"}
            if updated_at:
                # Segunda trava: mesmo após a conferência acima, outra sessão pode
                # gravar nos milissegundos seguintes. O updated_at torna o PATCH CAS.
                params["updated_at"] = f"eq.{updated_at}"
            resposta = _SESSION.patch(
                f"{url}/rest/v1/app_data",
                headers=_headers({"Prefer": "return=representation"}),
                params=params,
                json={"value": value, "updated_at": novo_updated_at},
                timeout=timeout_doc,
            )
            resposta.raise_for_status()
            confirmacao = resposta.json()
            if not confirmacao:
                _cache_drop(url, document_key)
                ultimo_erro = "conflito: versão mudou durante a gravação"
                continue
            _cache_put(url, document_key, novo_updated_at, value)
            _confirmar_local()
            return True, "online"
        except (requests.RequestException, ValueError, TypeError) as exc:
            ultimo_erro = _safe_http_failure(exc)
            if tentativa + 1 < max(1, int(retries or 1)):
                time.sleep(1 + tentativa)
    return False, ultimo_erro

def mutate_document(document_key: str, local_path: str, default: Any, updater, retries: int = 4):
    """Atualiza um documento inteiro com leitura fresca + compare-and-swap.

    I8.13.4-HF3 — usado para reconciliações determinísticas (como o espelho
    Histórico -> Fluxo) sem sobrescrever silenciosamente uma gravação feita
    por outra sessão entre a leitura e o salvamento. O ``updater`` recebe uma
    cópia do valor mais novo e deve devolver o documento completo reconciliado.

    Retorna ``(ok, documento_atualizado, motivo)``.
    """
    if not callable(updater):
        return False, None, "updater inválido"

    def aplicar(base):
        copia = json.loads(json.dumps(base, ensure_ascii=False))
        novo = updater(copia)
        return copia if novo is None else novo

    if not online_configured():
        atual = _read_local(local_path, default)
        try:
            novo_doc = aplicar(atual)
            _write_local(local_path, novo_doc)
        except (OSError, ValueError, TypeError):
            return False, atual, "falha ao reconciliar contingência local"
        # Sem banco online não há confirmação oficial.
        return False, novo_doc, "contingência local sem confirmação online"

    url, _ = _config()
    ultimo_erro = "conflito de concorrência"
    for _ in range(max(1, int(retries or 1))):
        try:
            # Base fresca sem rebaixar o documento: cache validado por
            # updated_at; só baixa inteiro se outra sessão gravou.
            row = _cached_or_fetch(_SESSION.get, url, _headers(), document_key)
            if row is None:
                base = _read_local(local_path, default)
                if not save_document(document_key, base, local_path):
                    return False, base, "documento não encontrado"
                continue

            atual = row.get("value", default)
            updated_at = row.get("updated_at")
            novo_doc = aplicar(atual)
            novo_updated_at = datetime.now(timezone.utc).isoformat()
            params = {"key": f"eq.{document_key}", "select": "key"}
            if updated_at:
                params["updated_at"] = f"eq.{updated_at}"
            resposta = _SESSION.patch(
                f"{url}/rest/v1/app_data",
                headers=_headers({"Prefer": "return=representation"}),
                params=params,
                json={"value": novo_doc, "updated_at": novo_updated_at},
                timeout=_timeout_para_documento(novo_doc),
            )
            resposta.raise_for_status()
            confirmacao = resposta.json()
            if confirmacao:
                _cache_put(url, document_key, novo_updated_at, novo_doc)
                try:
                    _write_local(local_path, novo_doc)
                except OSError:
                    pass
                return True, novo_doc, "online"
            _cache_drop(url, document_key)
            ultimo_erro = "conflito detectado; nova tentativa realizada"
        except (requests.RequestException, ValueError, TypeError) as exc:
            ultimo_erro = f"{exc.__class__.__name__}"
    return False, None, ultimo_erro

def append_list_record(document_key: str, local_path: str, default: Any, record: Any, max_items: int = 5000, retries: int = 4):
    """Acrescenta um registro a um documento-lista com compare-and-swap.

    I8.13.4: usado pela auditoria oficial para que duas sessões não percam
    eventos quando Jorge e Anna gravam quase ao mesmo tempo. O registro entra
    no início da lista e o documento é limitado a ``max_items``.

    Retorna ``(ok, documento_atualizado, motivo)``.
    """
    if not isinstance(default, list):
        default = []
    limite = max(1, int(max_items or 1))

    def montar(base):
        atual = base if isinstance(base, list) else []
        copia = json.loads(json.dumps(atual, ensure_ascii=False))
        novo = json.loads(json.dumps(record, ensure_ascii=False))
        return [novo] + copia[: max(0, limite - 1)]

    if not online_configured():
        atual = _read_local(local_path, default)
        novo_doc = montar(atual)
        try:
            _write_local(local_path, novo_doc)
            return True, novo_doc, "local"
        except OSError:
            return False, atual, "falha ao gravar contingência local"

    url, _ = _config()
    ultimo_erro = "conflito de concorrência"
    for _ in range(max(1, int(retries or 1))):
        try:
            # Base fresca sem rebaixar o documento: cache validado por
            # updated_at; só baixa inteiro se outra sessão gravou.
            row = _cached_or_fetch(_SESSION.get, url, _headers(), document_key)
            if row is None:
                base = _read_local(local_path, default)
                if not save_document(document_key, base, local_path):
                    return False, base, "documento não encontrado"
                continue

            atual = row.get("value", default)
            updated_at = row.get("updated_at")
            novo_doc = montar(atual)
            novo_updated_at = datetime.now(timezone.utc).isoformat()
            params = {"key": f"eq.{document_key}", "select": "key"}
            if updated_at:
                params["updated_at"] = f"eq.{updated_at}"
            resposta = _SESSION.patch(
                f"{url}/rest/v1/app_data",
                headers=_headers({"Prefer": "return=representation"}),
                params=params,
                json={"value": novo_doc, "updated_at": novo_updated_at},
                timeout=_timeout_para_documento(novo_doc),
            )
            resposta.raise_for_status()
            confirmacao = resposta.json()
            if confirmacao:
                _cache_put(url, document_key, novo_updated_at, novo_doc)
                try:
                    _write_local(local_path, novo_doc)
                except OSError:
                    pass
                return True, novo_doc, "online"
            _cache_drop(url, document_key)
            ultimo_erro = "conflito detectado; nova tentativa realizada"
        except (requests.RequestException, ValueError, TypeError) as exc:
            ultimo_erro = f"{exc.__class__.__name__}"
    return False, None, ultimo_erro


def mutate_list_record(document_key: str, local_path: str, default: Any, identity_field: str, identity_value: Any, updater, retries: int = 3):
    """Atualiza um registro dentro de uma lista com leitura fresca e CAS no Supabase.

    Evita que duas sessões (ex.: Jorge e Anna) sobrescrevam silenciosamente o
    documento inteiro a partir de caches diferentes. Em caso de conflito, lê a
    versão mais nova e reaplica somente a alteração do registro-alvo.

    Retorna ``(ok, registro_atualizado, documento_atualizado, motivo)``.
    """
    if not callable(updater):
        return False, None, None, "updater inválido"

    def aplicar(lista):
        if not isinstance(lista, list):
            return None, None
        copia = json.loads(json.dumps(lista, ensure_ascii=False))
        for idx, item in enumerate(copia):
            if isinstance(item, dict) and str(item.get(identity_field)) == str(identity_value):
                alvo = item
                resultado = updater(alvo)
                if isinstance(resultado, dict) and resultado is not alvo:
                    copia[idx] = resultado
                    alvo = resultado
                return copia, alvo
        return None, None

    if not online_configured():
        atual = _read_local(local_path, default)
        novo_doc, alvo = aplicar(atual)
        if novo_doc is None:
            return False, None, atual, "registro não encontrado"
        try:
            _write_local(local_path, novo_doc)
            return True, alvo, novo_doc, "local"
        except OSError:
            return False, None, atual, "falha ao gravar contingência local"

    url, _ = _config()
    ultimo_erro = "conflito de concorrência"
    for _ in range(max(1, int(retries or 1))):
        try:
            # Base fresca sem rebaixar o documento: cache validado por
            # updated_at; só baixa inteiro se outra sessão gravou.
            row = _cached_or_fetch(_SESSION.get, url, _headers(), document_key)
            if row is None:
                # Mantém compatibilidade com bases ainda não importadas.
                base = _read_local(local_path, default)
                if not save_document(document_key, base, local_path):
                    return False, None, base, "documento não encontrado"
                continue
            atual = row.get("value", default)
            updated_at = row.get("updated_at")
            novo_doc, alvo = aplicar(atual)
            if novo_doc is None:
                return False, None, atual, "registro não encontrado"

            novo_updated_at = datetime.now(timezone.utc).isoformat()
            params = {"key": f"eq.{document_key}", "select": "key"}
            if updated_at:
                params["updated_at"] = f"eq.{updated_at}"
            resposta = _SESSION.patch(
                f"{url}/rest/v1/app_data",
                headers=_headers({"Prefer": "return=representation"}),
                params=params,
                json={"value": novo_doc, "updated_at": novo_updated_at},
                timeout=_timeout_para_documento(novo_doc),
            )
            resposta.raise_for_status()
            confirmacao = resposta.json()
            if confirmacao:
                _cache_put(url, document_key, novo_updated_at, novo_doc)
                try:
                    _write_local(local_path, novo_doc)
                except OSError:
                    pass
                return True, alvo, novo_doc, "online"
            _cache_drop(url, document_key)
            ultimo_erro = "conflito detectado; nova tentativa realizada"
        except (requests.RequestException, ValueError, TypeError) as exc:
            ultimo_erro = f"{exc.__class__.__name__}"
            break

    # Compatibilidade: se PATCH condicional não estiver disponível na política
    # atual do projeto, faz uma última leitura fresca + gravação. Ainda reduz a
    # janela de conflito em relação ao comportamento antigo baseado em cache.
    try:
        atual = load_document(document_key, local_path, default)
        novo_doc, alvo = aplicar(atual)
        if novo_doc is not None and save_document(document_key, novo_doc, local_path):
            return True, alvo, novo_doc, "fallback-fresh"
    except Exception:
        pass
    return False, None, None, ultimo_erro

def connection_test() -> tuple[bool, str]:
    if not online_configured():
        return False, "Supabase não configurado — usando arquivos JSON locais."
    url, _ = _config()
    try:
        response = _SESSION.get(
            f"{url}/rest/v1/app_data",
            headers=_headers(),
            params={"select": "key", "limit": "1"},
            timeout=TIMEOUT,
        )
        response.raise_for_status()
        return True, "Banco online conectado."
    except requests.RequestException as exc:
        return False, f"Sem conexão com o banco online ({exc.__class__.__name__}). Usando cópia local."


def _catalog_image_data_url(content: bytes, content_type: str = "image/jpeg") -> str:
    """Cria uma representação persistente e compacta para fallback do catálogo.

    O filesystem do Streamlit Cloud é efêmero. Se o Storage do Supabase não
    estiver disponível, guardar apenas um caminho local faz a foto desaparecer
    no próximo restart/deploy. Este fallback grava a imagem dentro do documento
    JSON do catálogo como data URL, reduzindo resolução/peso quando Pillow está
    disponível.
    """
    raw = bytes(content or b"")
    if not raw:
        return ""

    if Image is not None:
        try:
            with Image.open(io.BytesIO(raw)) as img:
                if ImageOps is not None:
                    img = ImageOps.exif_transpose(img)
                img = img.convert("RGB")
                img.thumbnail((1600, 1600))
                out = io.BytesIO()
                img.save(out, format="WEBP", quality=82, method=6)
                raw = out.getvalue()
                content_type = "image/webp"
        except Exception:
            pass

    mime = str(content_type or "image/jpeg").split(";", 1)[0].strip().lower()
    if not mime.startswith("image/"):
        mime = "image/jpeg"
    return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"


def upload_catalog_image(upload: Any, local_upload_dir: str = "uploads") -> str:
    """Envia imagem ao bucket público ``catalogo``; usa arquivo local como fallback."""
    if upload is None:
        return ""

    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", str(upload.name))
    unique_name = f"{datetime.now().strftime('%Y%m%d%H%M%S%f')}_{safe_name}"
    content = bytes(upload.getbuffer())
    content_type = getattr(upload, "type", None) or "application/octet-stream"

    if online_configured():
        url, _ = _config()
        encoded_name = quote(unique_name, safe="")
        try:
            response = _SESSION.post(
                f"{url}/storage/v1/object/catalogo/{encoded_name}",
                headers={
                    **_headers(),
                    "Content-Type": content_type,
                    "x-upsert": "false",
                },
                data=content,
                timeout=TIMEOUT,
            )
            response.raise_for_status()
            return f"{url}/storage/v1/object/public/catalogo/{encoded_name}"
        except requests.RequestException:
            pass

    # IMPORTANTE: não usar caminho local como persistência final no Streamlit
    # Cloud. O disco é efêmero e o cadastro sobreviveria sem a foto.
    return _catalog_image_data_url(content, content_type)


def upload_library_file(upload: Any, produto_nome: str = "produto", local_upload_dir: str = "biblioteca_uploads") -> str:
    """Envia qualquer arquivo da memória do produto ao bucket público ``catalogo``.

    Usa ``biblioteca/<produto>`` no Supabase e fallback local apenas offline.
    Com armazenamento online configurado, nunca simula sucesso no disco efêmero.
    """
    if upload is None:
        return ""

    produto_seguro = re.sub(r"[^A-Za-z0-9._-]", "_", str(produto_nome).strip()) or "produto"
    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", str(upload.name))
    unique_name = f"{datetime.now().strftime('%Y%m%d%H%M%S%f')}_{safe_name}"
    object_path = f"biblioteca/{produto_seguro}/{unique_name}"
    content = bytes(upload.getbuffer())
    content_type = getattr(upload, "type", None) or "application/octet-stream"

    if online_configured():
        url, _ = _config()
        encoded_path = quote(object_path, safe="/")
        try:
            response = _SESSION.post(
                f"{url}/storage/v1/object/catalogo/{encoded_path}",
                headers={
                    **_headers(),
                    "Content-Type": content_type,
                    "x-upsert": "false",
                },
                data=content,
                timeout=TIMEOUT,
            )
            response.raise_for_status()
            return f"{url}/storage/v1/object/public/catalogo/{encoded_path}"
        except requests.RequestException:
            # O arquivo precisa sobreviver ao reinicio do Manager online.
            # Falha no Supabase nao pode virar sucesso em caminho local efemero.
            return ""

    local_dir = Path(local_upload_dir) / produto_seguro
    local_dir.mkdir(parents=True, exist_ok=True)
    local_path = local_dir / unique_name
    local_path.write_bytes(content)
    return str(local_path).replace("\\", "/")



BIBLIOTECA_3D_BUCKET = "biblioteca3d"


def _ensure_private_3d_bucket() -> bool:
    """Garante o bucket privado da Biblioteca 3D.

    O bucket é criado sob demanda. A operação exige a credencial de servidor
    já usada pelo Manager; se ela não tiver permissão, a gravação é abortada
    em vez de cair para disco efêmero.
    """
    if not online_configured():
        return False
    url, _ = _config()
    try:
        response = _SESSION.get(
            f"{url}/storage/v1/bucket/{BIBLIOTECA_3D_BUCKET}",
            headers=_headers(),
            timeout=TIMEOUT,
        )
        if response.ok:
            return True
        if response.status_code not in (400, 404):
            return False
        create = _SESSION.post(
            f"{url}/storage/v1/bucket",
            headers=_headers(),
            json={
                "id": BIBLIOTECA_3D_BUCKET,
                "name": BIBLIOTECA_3D_BUCKET,
                "public": False,
            },
            timeout=TIMEOUT,
        )
        return bool(create.ok or create.status_code in (200, 201, 409))
    except requests.RequestException:
        return False


def upload_private_3d_file(upload: Any, folder: str = "modelos") -> str:
    """Salva arquivo da Biblioteca 3D em bucket privado e retorna object path.

    Não existe fallback local: o objetivo desta biblioteca é preservar o
    arquivo. Se a nuvem não confirmar a gravação, retorna vazio e o cadastro
    não deve ser concluído.
    """
    if upload is None or not _ensure_private_3d_bucket():
        return ""

    pasta = re.sub(r"[^A-Za-z0-9._/-]", "_", str(folder or "modelos").strip()).strip("/") or "modelos"
    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", str(getattr(upload, "name", "arquivo.bin")))
    unique_name = f"{datetime.now().strftime('%Y%m%d%H%M%S%f')}_{safe_name}"
    object_path = f"{pasta}/{unique_name}"
    content = bytes(upload.getbuffer())
    if not content:
        return ""
    content_type = getattr(upload, "type", None) or "application/octet-stream"
    url, _ = _config()
    encoded_path = quote(object_path, safe="/")
    try:
        response = _SESSION.post(
            f"{url}/storage/v1/object/{BIBLIOTECA_3D_BUCKET}/{encoded_path}",
            headers={**_headers(), "Content-Type": content_type, "x-upsert": "false"},
            data=content,
            timeout=max(TIMEOUT, 45),
        )
        response.raise_for_status()
        return object_path
    except requests.RequestException:
        return ""


GALERIA_TRABALHOS_BUCKET = "galeriatrabalhos"
_PRIVATE_GALLERY_BUCKET_READY = False


def _ensure_private_gallery_bucket() -> bool:
    """Garante o bucket privado uma vez por processo, evitando uma chamada HTTP por foto."""
    global _PRIVATE_GALLERY_BUCKET_READY
    if _PRIVATE_GALLERY_BUCKET_READY:
        return True
    if not online_configured():
        return False
    url, _ = _config()
    try:
        response = _SESSION.get(
            f"{url}/storage/v1/bucket/{GALERIA_TRABALHOS_BUCKET}",
            headers=_headers(), timeout=TIMEOUT,
        )
        if response.ok:
            _PRIVATE_GALLERY_BUCKET_READY = True
            return True
        if response.status_code not in (400, 404):
            return False
        create = _SESSION.post(
            f"{url}/storage/v1/bucket",
            headers=_headers(),
            json={"id": GALERIA_TRABALHOS_BUCKET, "name": GALERIA_TRABALHOS_BUCKET, "public": False},
            timeout=TIMEOUT,
        )
        pronto = bool(create.ok or create.status_code in (200, 201, 409))
        if pronto:
            _PRIVATE_GALLERY_BUCKET_READY = True
        return pronto
    except requests.RequestException:
        return False


def _gallery_image_content(upload: Any) -> tuple[bytes, str, str]:
    """Reduz fotos de celular para portfólio antes do armazenamento privado."""
    content = bytes(upload.getbuffer()) if upload is not None else b""
    content_type = getattr(upload, "type", None) or "image/jpeg"
    extension = Path(str(getattr(upload, "name", "foto.jpg"))).suffix.lower() or ".jpg"
    if not content:
        return b"", content_type, extension
    try:
        from PIL import Image, ImageOps
        import io
        with Image.open(io.BytesIO(content)) as img:
            img = ImageOps.exif_transpose(img).convert("RGB")
            # HF46.1-HF2 — 1600 px é suficiente para portfólio/site e deixa
            # o tratamento das fotos de celular sensivelmente mais rápido.
            img.thumbnail((1600, 1600))
            saida = io.BytesIO()
            img.save(saida, format="WEBP", quality=80, method=3)
            return saida.getvalue(), "image/webp", ".webp"
    except Exception:
        return content, content_type, extension


def upload_private_gallery_image(upload: Any, folder: str = "trabalhos") -> str:
    """Guarda foto da Galeria em bucket privado; sem fallback para bucket público."""
    if upload is None or not _ensure_private_gallery_bucket():
        return ""
    pasta = re.sub(r"[^A-Za-z0-9._/-]", "_", str(folder or "trabalhos").strip()).strip("/") or "trabalhos"
    content, content_type, extension = _gallery_image_content(upload)
    if not content:
        return ""
    base_name = Path(str(getattr(upload, "name", "foto"))).stem
    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", base_name) or "foto"
    unique_name = f"{datetime.now().strftime('%Y%m%d%H%M%S%f')}_{safe_name}{extension}"
    object_path = f"{pasta}/{unique_name}"
    url, _ = _config()
    encoded_path = quote(object_path, safe="/")
    try:
        response = _SESSION.post(
            f"{url}/storage/v1/object/{GALERIA_TRABALHOS_BUCKET}/{encoded_path}",
            headers={**_headers(), "Content-Type": content_type, "x-upsert": "false"},
            data=content, timeout=max(TIMEOUT, 45),
        )
        response.raise_for_status()
        _bytes_cache_put(GALERIA_TRABALHOS_BUCKET, object_path, content)
        return object_path
    except requests.RequestException:
        return ""


def read_private_gallery_image(object_path: str) -> bytes | None:
    caminho = str(object_path or "").strip().lstrip("/")
    if not caminho or not online_configured():
        return None
    # Nome único e imutável: reexibir a foto não precisa baixar de novo.
    cached = _bytes_cache_get(GALERIA_TRABALHOS_BUCKET, caminho)
    if cached is not None:
        return cached
    url, _ = _config()
    encoded_path = quote(caminho, safe="/")
    try:
        response = _SESSION.get(
            f"{url}/storage/v1/object/{GALERIA_TRABALHOS_BUCKET}/{encoded_path}",
            headers=_headers(), timeout=max(TIMEOUT, 45),
        )
        response.raise_for_status()
        content = bytes(response.content)
        _bytes_cache_put(GALERIA_TRABALHOS_BUCKET, caminho, content)
        return content
    except requests.RequestException:
        return None


def delete_private_gallery_image(object_path: str) -> bool:
    caminho = str(object_path or "").strip().lstrip("/")
    if not caminho or not online_configured():
        return False
    url, _ = _config()
    encoded_path = quote(caminho, safe="/")
    try:
        response = _SESSION.delete(
            f"{url}/storage/v1/object/{GALERIA_TRABALHOS_BUCKET}/{encoded_path}",
            headers=_headers(), timeout=TIMEOUT,
        )
        if response.ok:
            _bytes_cache_drop(GALERIA_TRABALHOS_BUCKET, caminho)
        return bool(response.ok)
    except requests.RequestException:
        return False


def read_private_3d_file(object_path: str) -> bytes | None:
    """Lê um objeto privado da Biblioteca 3D usando a credencial do servidor."""
    caminho = str(object_path or "").strip().lstrip("/")
    if not caminho or not online_configured():
        return None
    cached = _bytes_cache_get(BIBLIOTECA_3D_BUCKET, caminho)
    if cached is not None:
        return cached
    url, _ = _config()
    encoded_path = quote(caminho, safe="/")
    try:
        response = _SESSION.get(
            f"{url}/storage/v1/object/{BIBLIOTECA_3D_BUCKET}/{encoded_path}",
            headers=_headers(),
            timeout=max(TIMEOUT, 45),
        )
        response.raise_for_status()
        content = bytes(response.content)
        _bytes_cache_put(BIBLIOTECA_3D_BUCKET, caminho, content)
        return content
    except requests.RequestException:
        return None


def delete_private_3d_file(object_path: str) -> bool:
    """Remove um objeto privado; usado para limpar uploads incompletos."""
    caminho = str(object_path or "").strip().lstrip("/")
    if not caminho or not online_configured():
        return False
    url, _ = _config()
    encoded_path = quote(caminho, safe="/")
    try:
        response = _SESSION.delete(
            f"{url}/storage/v1/object/{BIBLIOTECA_3D_BUCKET}/{encoded_path}",
            headers=_headers(),
            timeout=TIMEOUT,
        )
        if response.ok:
            _bytes_cache_drop(BIBLIOTECA_3D_BUCKET, caminho)
        return bool(response.ok)
    except requests.RequestException:
        return False

def catalog_public_url(object_path: str) -> str:
    """Retorna a URL pública determinística de um catálogo no bucket `catalogo`."""
    if not online_configured():
        return ""
    url, _ = _config()
    caminho = str(object_path or "").strip().lstrip("/")
    if not caminho:
        return ""
    return f"{url}/storage/v1/object/public/catalogo/{quote(caminho, safe='/')}"


def _catalog_viewer_url() -> str:
    """Retorna o visualizador público do catálogo.

    O HTML permanece armazenado no Supabase. O GitHub Pages atua somente
    como camada de apresentação, recebendo ``?path=...`` e buscando o objeto
    público do bucket ``catalogo``.
    """
    viewer = ""
    try:
        viewer = str(st.secrets.get("CATALOG_VIEWER_URL", "")).strip()
    except Exception:
        pass
    viewer = viewer or os.getenv("CATALOG_VIEWER_URL", "").strip() or DEFAULT_CATALOG_VIEWER_URL
    return viewer.rstrip("/") + "/" if viewer else ""


def catalog_render_url(object_path: str) -> str:
    """URL que o cliente abre no GitHub Pages (I8.9.2.1).

    Publicações antigas continuam compatíveis porque a URL é reconstruída
    a partir do ``object_path`` já persistido na Central.
    """
    caminho = str(object_path or "").strip().lstrip("/")
    if not caminho:
        return ""
    # Mesma blindagem do visualizador publicado no GitHub Pages: nunca gerar
    # um link para objetos fora da árvore oficial de catálogos públicos.
    if not re.fullmatch(r"catalogos-publicos/[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+\.html", caminho):
        return ""
    viewer = _catalog_viewer_url()
    if not viewer:
        return ""
    # I8.9.2.1: a URL real do Supabase acompanha o link. O visualizador
    # deixa de depender de um project-ref hardcoded e continua validando
    # que a origem pertence ao domínio oficial supabase.co.
    supabase_url, _ = _config()
    if not supabase_url:
        return ""
    return (
        f"{viewer}?path={quote(caminho, safe='')}"
        f"&base={quote(supabase_url.rstrip('/'), safe='')}"
    )


@st.cache_data(ttl=300, show_spinner=False)
def catalog_render_available() -> bool:
    """Indica se o visualizador GitHub Pages I8.9.2.1 está configurado.

    A publicação não fica dependente de um teste de rede a cada rerun do
    Streamlit. O endereço padrão já foi homologado e pode ser substituído por
    ``CATALOG_VIEWER_URL`` em secrets/env se a AlphaFest trocar de domínio.
    """
    viewer = _catalog_viewer_url()
    return bool(viewer and viewer.startswith("https://"))


def publish_catalog_html(content: str | bytes, object_path: str) -> str:
    """Guarda o HTML imutável no Storage e retorna a URL técnica do objeto.

    A URL técnica não deve ser enviada ao cliente, pois o Supabase Storage
    serve HTML como texto puro. Use :func:`catalog_render_url` para a URL de apresentação
    via GitHub Pages que deve ser enviada ao cliente.
    """
    if not online_configured():
        return ""
    caminho = str(object_path or "").strip().lstrip("/")
    if not caminho:
        return ""
    bruto = content.encode("utf-8") if isinstance(content, str) else bytes(content or b"")
    if not bruto:
        return ""
    url, _ = _config()
    encoded_path = quote(caminho, safe="/")
    try:
        response = _SESSION.post(
            f"{url}/storage/v1/object/catalogo/{encoded_path}",
            headers={
                **_headers(),
                "Content-Type": "text/html; charset=utf-8",
                "x-upsert": "false",
            },
            data=bruto,
            timeout=TIMEOUT,
        )
        response.raise_for_status()
        return catalog_public_url(caminho)
    except requests.RequestException:
        return ""
