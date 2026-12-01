"""HF157: criptografia autenticada em blocos de arquivo LOCAL.

Nao conecta ao Supabase, nao gera dump, nao transfere backup. Uso apenas
offline e com autorizacao explicita. Cada bloco tem nonce unico, tamanho
autenticado e marcador final autenticado (detecta truncamento e anexos).
Nenhum arquivo de texto claro e criado durante verificacao.
"""
from __future__ import annotations

import os
import secrets
import struct
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag

MAGIC = b"ALPHAFEST-HF157" + bytes((0, 1))
BLOCK = 1024 * 1024
HEADER = struct.Struct(">I")
FINAL = 0
MAX_BLOCKS = (2**32) - 2


class StreamError(RuntimeError):
    pass


def _validar_chave(chave):
    if not isinstance(chave, bytes) or len(chave) != 32:
        raise StreamError("Chave AES-256 invalida.")


def _ler_exato(handle, n):
    if n < 0 or n > BLOCK + 16:
        raise StreamError("Tamanho de bloco invalido.")
    buf = handle.read(n)
    if len(buf) != n:
        raise StreamError("Pacote truncado.")
    return buf


def _nonce(prefixo, indice):
    return prefixo + indice.to_bytes(4, "big")


def _aad(prefixo, indice, tamanho, fim):
    return MAGIC + prefixo + indice.to_bytes(4, "big") + HEADER.pack(tamanho) + bytes([fim])


def cifrar_arquivo_local(origem, destino, chave, *, autorizado=False):
    """Grava somente bytes cifrados; rejeita links, sobrescrita e origem=destino."""
    if autorizado is not True:
        raise StreamError("Requer autorizacao local explicita.")
    _validar_chave(chave)
    src = Path(origem)
    dst = Path(destino)
    if not src.is_file() or src.is_symlink() or dst.exists() or dst.is_symlink():
        raise StreamError("Origem ou destino invalido.")
    if src.resolve() == dst.resolve(strict=False):
        raise StreamError("Origem e destino iguais.")
    prefixo = secrets.token_bytes(8)
    cipher = AESGCM(chave)
    # Criacao exclusiva; nenhuma dependencia de servico externo.
    fd = None
    criado = False
    concluido = False
    try:
        fd = os.open(dst, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        criado = True
        with src.open("rb") as entrada, os.fdopen(fd, "wb") as saida:
            fd = None
            saida.write(MAGIC + prefixo)
            indice = 0
            total = 0
            while True:
                bloco = entrada.read(BLOCK)
                if not bloco:
                    break
                if indice >= MAX_BLOCKS:
                    raise StreamError("Arquivo acima do limite de blocos.")
                tamanho = len(bloco)
                cifra = cipher.encrypt(_nonce(prefixo, indice), bloco,
                                       _aad(prefixo, indice, tamanho, 0))
                saida.write(HEADER.pack(tamanho) + cifra)
                total += tamanho
                indice += 1
            # Marcador autenticado de terminacao impede truncar blocos inteiros.
            fim = cipher.encrypt(_nonce(prefixo, indice), b"",
                                 _aad(prefixo, indice, FINAL, 1))
            saida.write(HEADER.pack(FINAL) + fim)
            saida.flush()
            os.fsync(saida.fileno())
        concluido = True
        return {"cifrado": True, "bytes_origem": total, "blocos": indice,
                "restauracao_comprovada": False}
    except (OSError, ValueError, InvalidTag) as e:
        raise StreamError("Falha ao cifrar arquivo local.") from None
    finally:
        if fd is not None:
            os.close(fd)
        if criado and not concluido:
            try:
                dst.unlink(missing_ok=True)
            except OSError:
                pass


def conferir_arquivo_cifrado(caminho, chave):
    """Autentica sem extrair bytes claros para disco."""
    _validar_chave(chave)
    src = Path(caminho)
    if not src.is_file() or src.is_symlink():
        raise StreamError("Arquivo cifrado invalido.")
    try:
        with src.open("rb") as f:
            cabecalho = f.read(len(MAGIC) + 8)
            if len(cabecalho) != len(MAGIC) + 8 or not cabecalho.startswith(MAGIC):
                raise StreamError("Cabecalho invalido.")
            prefixo = cabecalho[len(MAGIC):]
            cifra = AESGCM(chave)
            indice = 0
            total = 0
            while indice <= MAX_BLOCKS:
                tamanho = HEADER.unpack(_ler_exato(f, 4))[0]
                if tamanho > BLOCK:
                    raise StreamError("Bloco excede limite.")
                criptografado = _ler_exato(f, tamanho + 16)
                fim = int(tamanho == FINAL)
                try:
                    claro = cifra.decrypt(_nonce(prefixo, indice), criptografado,
                                         _aad(prefixo, indice, tamanho, fim))
                except InvalidTag:
                    raise StreamError("Falha de autenticacao.") from None
                if len(claro) != tamanho:
                    raise StreamError("Tamanho autenticado divergente.")
                if fim:
                    if f.read(1):
                        raise StreamError("Dados apos o marcador final.")
                    return {"autenticado": True, "blocos": indice, "bytes": total,
                            "restauracao_comprovada": False}
                indice += 1
                total += tamanho
        raise StreamError("Ausencia de marcador final.")
    except (OSError, ValueError, struct.error):
        raise StreamError("Arquivo cifrado corrompido.") from None
