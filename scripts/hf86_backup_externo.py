"""HF86 - copia externa cifrada dos documentos operacionais AlphaFest.

Backup deliberadamente parcial: public.app_data sem backups historicos.
NAO substitui pg_dump nem o backup dos buckets do Supabase Storage.
Nunca imprime valores de documentos, nao grava JSON puro, nao restaura producao.
Ative somente em repositorio PRIVADO com branch protegida e segredos revisados.
"""
from __future__ import annotations

import argparse
import base64
import binascii
from datetime import datetime, timezone
import gzip
import zlib
import hashlib
import json
import os
from pathlib import Path
import secrets
import sys
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

PROJECT_HOST = "guejrwlblcxptzlobhit.supabase.co"
SCHEMA = "alphafest-operacional-appdata-v1"
MAGIC = b"ALPHAFEST-HF86\x00\x01"
AAD = b"alphafest:HF86:app_data:v1"
MAX_RESPONSE_BYTES = 72 * 1024 * 1024
MAX_SNAPSHOT_BYTES = 72 * 1024 * 1024
MAX_ROWS = 1000
MIN_DOCUMENTS = 25
REQUIRED_DOCUMENTS = frozenset((
    "historico_orcamentos", "clientes_db", "catalogo_db",
    "usuarios_config", "estoque_db",
))


class BackupError(RuntimeError):
    pass


class _SemRedirecionamento(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def validar_config(url: str, key: str, aes_key_b64: str) -> tuple[str, str, bytes]:
    endereco = urlsplit(str(url).strip())
    if not (endereco.scheme == "https" and endereco.hostname == PROJECT_HOST
            and not endereco.username and not endereco.password
            and not endereco.port and endereco.path in ("", "/")
            and not endereco.query and not endereco.fragment):
        raise BackupError("A URL do projeto Supabase não corresponde ao projeto de produção autorizado.")
    key = str(key).strip()
    if len(key) < 30 or any(c.isspace() for c in key):
        raise BackupError("A chave de servidor do Supabase não está configurada corretamente.")
    try:
        chave = base64.b64decode(str(aes_key_b64).strip(), validate=True)
    except (ValueError, binascii.Error):
        raise BackupError("A chave de cifragem deve estar em Base64 padrão.")
    if len(chave) != 32:
        raise BackupError("A chave de cifragem deve conter exatamente 32 bytes.")
    return f"https://{PROJECT_HOST}", key, chave


def carregar_chave(aes_key_b64: str) -> bytes:
    try:
        chave = base64.b64decode(str(aes_key_b64).strip(), validate=True)
    except (ValueError, binascii.Error):
        raise BackupError("Chave de cifragem inválida.")
    if len(chave) != 32:
        raise BackupError("Chave de cifragem incorreta.")
    return chave


def carregar_documentos(url: str, key: str, *, opener=None) -> list[dict[str, Any]]:
    """Uma consulta REST = uma fotografia SQL da tabela, sem paginação parcial."""
    url = f"{url}/rest/v1/app_data?select=key,value,updated_at&order=key.asc&limit={MAX_ROWS}"
    headers = {
        "apikey": key,
        "Accept": "application/json",
        "Cache-Control": "no-store",
    }
    # Uma chave opaca sb_secret_ nao e JWT; igual ao cloud_db do Manager.
    if not key.startswith(("sb_secret_", "sb_publishable_")):
        headers["Authorization"] = "Bearer " + key
    req = Request(url, headers=headers, method="GET")
    client = opener or build_opener(_SemRedirecionamento)
    try:
        with client.open(req, timeout=120) as response:
            if response.status != 200:
                raise BackupError("Leitura do banco não autorizada.")
            raw = response.read(MAX_RESPONSE_BYTES + 1)
    except HTTPError as e:
        raise BackupError(f"Supabase recusou consulta (HTTP {e.code}).") from None
    except (URLError, TimeoutError, OSError):
        raise BackupError("Falha na comunicação segura com Supabase.") from None
    if len(raw) > MAX_RESPONSE_BYTES:
        raise BackupError("Resposta excedeu limite de segurança; backup não criado.")
    try:
        rows = json.loads(raw)
    except (UnicodeError, ValueError):
        raise BackupError("Supabase retornou um documento inválido.") from None
    if not isinstance(rows, list) or len(rows) >= MAX_ROWS:
        raise BackupError("Quantidade de linhas inválida ou consulta incompleta.")
    return validar_documentos(rows)


def validar_documentos(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Bloqueia backup vazio, parcial, duplicado e backups antigos recursivos."""
    if not isinstance(rows, list) or len(rows) >= MAX_ROWS:
        raise BackupError("Consulta incompleta ou formato incorreto.")
    result = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("key"), str):
            raise BackupError("Linha de banco fora do formato esperado.")
        key = row["key"]
        if not key or key in seen:
            raise BackupError("Identificador ausente ou duplicado no banco.")
        seen.add(key)
        if key.startswith("backup_") or key == "backups_index":
            continue
        if "value" not in row or "updated_at" not in row:
            raise BackupError("Documento sem valor ou data de atualização.")
        result.append({
            "key": key, "value": row["value"], "updated_at": row["updated_at"],
        })
    if len(result) < MIN_DOCUMENTS or not REQUIRED_DOCUMENTS.issubset(
        {x["key"] for x in result}
    ):
        raise BackupError("Documentos essenciais ausentes; nenhuma cópia foi gerada.")
    return sorted(result, key=lambda d: d["key"])


def criar_envelope(rows: list[dict[str, Any]], chave: bytes,
                  *, agora: datetime | None = None) -> bytes:
    if len(chave) != 32:
        raise BackupError("Chave AES-256 inválida.")
    documentos = validar_documentos(rows)
    agora = agora or datetime.now(timezone.utc)
    if agora.tzinfo is None or agora.utcoffset() is None:
        raise BackupError("Data da cópia sem fuso horário.")
    snapshot = {
        "schema": SCHEMA,
        "created_at": agora.astimezone(timezone.utc).isoformat(),
        "source": PROJECT_HOST,
        "table": "public.app_data",
        "scope": "operational_documents_only_without_backup_history",
        "count": len(documentos),
        "documents": documentos,
    }
    plain = json.dumps(snapshot, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":")).encode("utf-8")
    if len(plain) > MAX_SNAPSHOT_BYTES:
        raise BackupError("Backup excede limite estabelecido.")
    compactado = gzip.compress(plain, compresslevel=6, mtime=0)
    nonce = secrets.token_bytes(12)
    cipher = AESGCM(chave).encrypt(nonce, compactado, AAD)
    return MAGIC + nonce + cipher


def verificar_envelope(envelope: bytes, chave: bytes) -> dict[str, Any]:
    if len(chave) != 32:
        raise BackupError("Chave AES-256 inválida.")
    if not isinstance(envelope, bytes) or not envelope.startswith(MAGIC):
        raise BackupError("Arquivo não é uma cópia HF86 válida.")
    if len(envelope) < len(MAGIC) + 12 + 16:
        raise BackupError("Arquivo cifrado está incompleto.")
    start = len(MAGIC)
    nonce, cipher = envelope[start:start + 12], envelope[start + 12:]
    try:
        compactado = AESGCM(chave).decrypt(nonce, cipher, AAD)
    except (InvalidTag, ValueError):
        raise BackupError("Assinatura autenticada inválida; arquivo corrompido ou chave errada.") from None
    try:
        # Limita a expansão de arquivos comprimidos antes de alocar memória.
        decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
        plain = decoder.decompress(compactado, MAX_SNAPSHOT_BYTES + 1)
        if len(plain) > MAX_SNAPSHOT_BYTES or not decoder.eof or decoder.unused_data:
            raise BackupError("Conteúdo comprimido inválido ou acima do limite permitido.")
        item = json.loads(plain)
    except (ValueError, OSError, UnicodeError):
        raise BackupError("Conteúdo recuperado está corrompido.") from None
    if not isinstance(item, dict) or item.get("schema") != SCHEMA \
            or item.get("source") != PROJECT_HOST:
        raise BackupError("Esquema de backup ou projeto não corresponde.")
    docs = item.get("documents")
    if not isinstance(docs, list) or item.get("count") != len(docs):
        raise BackupError("Contagem de documentos do backup não confere.")
    validar_documentos(docs)
    # Somente informações não pessoais no relatório. Não salva documentos decifrados.
    return {
        "verificado": True, "escopo": SCHEMA,
        "documentos": len(docs), "criado_em": item.get("created_at"),
        "restauracao_em_banco_testada": False,
    }


def gravar_copia(arquivo: Path, envelope: bytes) -> None:
    path = Path(arquivo)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as handle:
            os.chmod(path, 0o600)
            handle.write(envelope)
    except FileExistsError:
        raise BackupError("Arquivo de backup já existe; não sobrescrever.") from None


def main() -> None:
    parser = argparse.ArgumentParser(description="Copia cifrada HF86 (nunca restaura o banco)")
    parser.add_argument("comando", choices=("criar", "verificar"))
    parser.add_argument("--arquivo", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.comando == "criar":
            url, key, chave = validar_config(
                os.environ.get("ALPHAFEST_BACKUP_SUPABASE_URL", ""),
                os.environ.get("ALPHAFEST_BACKUP_SERVICE_KEY", ""),
                os.environ.get("ALPHAFEST_BACKUP_AES_KEY_B64", ""),
            )
            rows = carregar_documentos(url, key)
            content = criar_envelope(rows, chave)
            info = verificar_envelope(content, chave)
            gravar_copia(args.arquivo, content)
            print(json.dumps({"copia_cifrada_criada": True,
                "documentos": info["documentos"],
                "sha256_do_arquivo_cifrado": hashlib.sha256(content).hexdigest(),
                "tamanho_cifrado_bytes": len(content)}, ensure_ascii=False))
        else:
            chave = carregar_chave(os.environ.get("ALPHAFEST_BACKUP_AES_KEY_B64", ""))
            arquivo = args.arquivo.read_bytes()
            if len(arquivo) > MAX_RESPONSE_BYTES:
                raise BackupError("Arquivo excede limite permitido.")
            result = verificar_envelope(arquivo, chave)
            print(json.dumps(result, ensure_ascii=False))
    except BackupError as err:
        print("hf86_backup_bloqueado: " + str(err), file=sys.stderr)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
