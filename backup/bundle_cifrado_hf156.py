"""HF156 — empacotamento cifrado LOCAL, sem acesso a sistemas externos.

Protótipo com limite de 32 MiB: não serve para todo o Storage de produção.
Recebe arquivos pré-existentes e manifesto HF155, cifra em memória e grava
somente saída autenticada AES-256-GCM. Não executa dump nem restauração.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import io
import json
import os
from pathlib import Path
import secrets
import tarfile

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from backup.verificador_backup_hf155 import verificar_conjunto_hf155

MAX_BYTES = 32 * 1024 * 1024
MAGIC = b"ALPHAFEST-HF156" + bytes([0, 1])
AAD = b"alphafest:hf156:local-bundle:v1"


class PacoteErro(RuntimeError):
    pass


def chave_de_ambiente(nome="ALPHAFEST_HF156_AES_KEY_B64"):
    valor = os.environ.get(nome, "")
    try:
        chave = base64.b64decode(valor, validate=True)
    except (ValueError, binascii.Error):
        raise PacoteErro("Chave de ambiente em Base64 invalida.") from None
    if len(chave) != 32:
        raise PacoteErro("Chave AES-256 deve ter 32 bytes.")
    return chave


def criar_pacote_local(pasta, manifesto, chave, destino, *, autorizacao_local=False):
    if autorizacao_local is not True:
        raise PacoteErro("Empacotamento local exige autorizacao explicita.")
    if not isinstance(chave, bytes) or len(chave) != 32:
        raise PacoteErro("Chave AES-256 invalida.")
    if not verificar_conjunto_hf155(pasta, manifesto)["valido"]:
        raise PacoteErro("Conjunto local nao passou na verificacao HF155.")
    base = Path(pasta).resolve(strict=True)
    saida = Path(destino)
    if saida.exists() or saida.is_symlink():
        raise PacoteErro("Destino ja existe: nunca sobrescrever.")
    if saida.resolve(strict=False).is_relative_to(base):
        raise PacoteErro("Destino nao pode ficar dentro da origem.")
    total = 0
    # Nao cria tar intermediario em disco. Dados em memoria sao temporarios.
    memoria = io.BytesIO()
    with tarfile.open(fileobj=memoria, mode="w") as tar:
        encoded = json.dumps(manifesto, ensure_ascii=False, sort_keys=True).encode("utf-8")
        if len(encoded) > 1024 * 1024:
            raise PacoteErro("Manifesto excede limite.")
        info = tarfile.TarInfo("manifesto.json")
        info.size = len(encoded)
        info.mode = 0o600
        tar.addfile(info, io.BytesIO(encoded))
        total += len(encoded)
        for item in manifesto["arquivos"]:
            nome = item["caminho"]
            origem = base.joinpath(*nome.split("/"))
            tamanho = origem.stat().st_size
            total += tamanho
            if total > MAX_BYTES:
                raise PacoteErro("Conjunto excede limite do prototipo HF156.")
            info = tarfile.TarInfo("dados/" + nome)
            info.size = tamanho
            info.mode = 0o600
            if origem.is_symlink() or not origem.is_file():
                raise PacoteErro("Origem alterada apos a verificacao.")
            with origem.open("rb") as entrada:
                conteudo = entrada.read(MAX_BYTES + 1)
            if len(conteudo) != tamanho or hashlib.sha256(conteudo).hexdigest() != item["sha256"]:
                raise PacoteErro("Arquivo de origem alterado durante empacotamento.")
            tar.addfile(info, io.BytesIO(conteudo))
    if memoria.tell() > MAX_BYTES + 2 * 1024 * 1024:
        raise PacoteErro("Pacote temporario excede limite.")
    nonce = secrets.token_bytes(12)
    dados = MAGIC + nonce + AESGCM(chave).encrypt(nonce, memoria.getvalue(), AAD)
    # Reserva de nome atomica; grava somente bytes cifrados.
    try:
        fd = os.open(saida, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(dados)
    except FileExistsError:
        raise PacoteErro("Destino ja existe: nunca sobrescrever.") from None
    return {"cifrado": True, "bytes": len(dados), "sha256_cifrado": hashlib.sha256(dados).hexdigest(),
            "restauracao_comprovada": False}


def conferir_pacote_local(caminho, chave):
    if not isinstance(chave, bytes) or len(chave) != 32:
        raise PacoteErro("Chave AES-256 invalida.")
    arquivo = Path(caminho)
    if not arquivo.is_file() or arquivo.is_symlink():
        raise PacoteErro("Arquivo cifrado invalido.")
    if arquivo.stat().st_size > MAX_BYTES + 2 * 1024 * 1024 + 64:
        raise PacoteErro("Arquivo excede limite.")
    conteudo = arquivo.read_bytes()
    if not conteudo.startswith(MAGIC) or len(conteudo) < len(MAGIC) + 12 + 16:
        raise PacoteErro("Formato invalido.")
    nonce = conteudo[len(MAGIC):len(MAGIC) + 12]
    try:
        claro = AESGCM(chave).decrypt(nonce, conteudo[len(MAGIC) + 12:], AAD)
    except (InvalidTag, ValueError):
        raise PacoteErro("Falha de autenticacao do pacote.") from None
    try:
        with tarfile.open(fileobj=io.BytesIO(claro), mode="r:") as tar:
            membros = tar.getmembers()
            if not membros or membros[0].name != "manifesto.json":
                raise PacoteErro("Manifesto ausente.")
            if any(not m.isfile() or m.issym() or m.islnk() for m in membros):
                raise PacoteErro("Entrada nao regular.")
            raw = tar.extractfile(membros[0]).read()
            manifesto = json.loads(raw)
            nomes = ["dados/" + x["caminho"] for x in manifesto["arquivos"]]
            if [m.name for m in membros[1:]] != nomes:
                raise PacoteErro("Entradas nao correspondem ao manifesto.")
            for membro, meta in zip(membros[1:], manifesto["arquivos"]):
                h = hashlib.sha256(tar.extractfile(membro).read()).hexdigest()
                if h != meta["sha256"]:
                    raise PacoteErro("Integridade da entrada invalida.")
            tipos = {x["tipo"] for x in manifesto["arquivos"]}
            if not {"postgresql", "storage"}.issubset(tipos):
                raise PacoteErro("Categorias de backup incompletas.")
            return {"autenticado": True, "itens": len(nomes), "restauracao_comprovada": False}
    except (OSError, ValueError, KeyError, TypeError, tarfile.TarError):
        raise PacoteErro("Conteudo do pacote invalido.") from None
