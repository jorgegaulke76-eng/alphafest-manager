"""HF88 — auditoria somente leitura do historico Git para segredos comuns.

Examina blobs textuais alcançáveis por branches e tags no clone local; nunca
imprime conteúdo, tokens ou trechos encontrados. Nao envia dados para terceiros.
Um resultado sem achados NAO certifica a ausência de vazamentos.
"""
from __future__ import annotations

from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

# A mesma lista usada pela auditoria do HEAD da HF87.
try:
    from scripts.hf87_repo_security_audit import RULES, SCAN_SUFFIXES, _sensitive_name
except ModuleNotFoundError:
    from hf87_repo_security_audit import RULES, SCAN_SUFFIXES, _sensitive_name

MAX_BLOB_BYTES = 12 * 1024 * 1024
MAX_OBJECTS = 180_000
MAX_REV_LIST_BYTES = 64 * 1024 * 1024
_SHA = re.compile(rb"^[0-9a-f]{40}$")


class AuditoriaHistoricoError(RuntimeError):
    pass


def _git(root: Path, *args: str) -> bytes:
    try:
        return subprocess.run(
            ["git", "-C", str(root), *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, check=True,
            timeout=90,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        raise AuditoriaHistoricoError("Nao foi possivel ler o historico Git.") from None


def _alias(path: str) -> str:
    # A identidade do arquivo pode ser investigada localmente sem ser
    # revelada em logs publicos do GitHub Actions.
    return hashlib.sha256(path.encode("utf-8", errors="replace")).hexdigest()[:12]


def _textual(data: bytes) -> bool:
    if b"\x00" in data:
        return False
    trecho = data[:4096]
    control = sum(b < 9 or (13 < b < 32) for b in trecho)
    return control <= max(3, len(trecho) // 25)


def _objetos_candidatos(root: Path) -> tuple[list[tuple[str, str]], int]:
    raw = _git(root, "rev-list", "--objects", "--all")
    if len(raw) > MAX_REV_LIST_BYTES:
        raise AuditoriaHistoricoError("Historico excede limite de auditoria.")
    candidatos: list[tuple[str, str]] = []
    ids = set()
    nomes_sensiveis = 0
    for linha in raw.splitlines():
        dados = linha.split(b" ", 1)
        oid = dados[0]
        if not _SHA.fullmatch(oid) or len(dados) != 2:
            continue
        rel = dados[1].decode("utf-8", errors="replace")
        caminho = PurePosixPath(rel)
        if caminho.is_absolute() or ".." in caminho.parts:
            continue
        if _sensitive_name(rel):
            nomes_sensiveis += 1
        if caminho.suffix.lower() not in SCAN_SUFFIXES and not _sensitive_name(rel):
            continue
        chave = oid.decode("ascii")
        if chave not in ids:
            ids.add(chave)
            candidatos.append((chave, rel))
        if len(candidatos) > MAX_OBJECTS:
            raise AuditoriaHistoricoError("Historico possui objetos demais para o scanner.")
    return candidatos, nomes_sensiveis


def _read_exact(stream, length: int) -> bytes:
    """Pipes podem retornar leitura parcial; acumular até atingir o tamanho."""
    chunks = []
    remaining = length
    while remaining:
        data = stream.read(min(remaining, 65536))
        if not data:
            raise AuditoriaHistoricoError("Leitura Git incompleta.")
        chunks.append(data)
        remaining -= len(data)
    return b"".join(chunks)


def auditar(root: Path) -> dict:
    root = Path(root)
    candidatos, suspeitos_por_nome = _objetos_candidatos(root)
    resultados = Counter()
    if suspeitos_por_nome:
        resultados["arquivos_historicos_de_nome_sensivel"] = suspeitos_por_nome
    arquivos_verificados = 0
    grandes = 0
    exemplos = []
    try:
        proc = subprocess.Popen(
            ["git", "-C", str(root), "cat-file", "--batch"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, bufsize=0,
        )
        assert proc.stdin is not None and proc.stdout is not None
        for sha, arquivo in candidatos:
            proc.stdin.write((sha + "\n").encode("ascii"))
            proc.stdin.flush()
            header = proc.stdout.readline().strip().split()
            if len(header) != 3 or header[1] != b"blob":
                raise AuditoriaHistoricoError("Git retornou um objeto de tipo inesperado.")
            tamanho = int(header[2])
            if tamanho < 0 or tamanho > 1024 * 1024 * 1024:
                raise AuditoriaHistoricoError("Tamanho Git invalido.")
            if tamanho > MAX_BLOB_BYTES:
                grandes += 1
                restante = tamanho
                while restante:
                    bloco = proc.stdout.read(min(restante, 65536))
                    if not bloco:
                        raise AuditoriaHistoricoError("Conteudo Git incompleto.")
                    restante -= len(bloco)
            else:
                data = _read_exact(proc.stdout, tamanho)
                if len(data) != tamanho:
                    raise AuditoriaHistoricoError("Leitura Git incompleta.")
                if _textual(data):
                    arquivos_verificados += 1
                    texto = data.decode("utf-8", errors="replace")
                    for nome, regra in RULES.items():
                        if regra.search(texto):
                            resultados[nome] += 1
                            if len(exemplos) < 15:
                                exemplos.append({
                                    "arquivo_id": _alias(arquivo),
                                    "categoria": nome,
                                })
            if proc.stdout.read(1) != b"\n":
                raise AuditoriaHistoricoError("Separador do Git invalido.")
        proc.stdin.close()
        if proc.wait(timeout=20) != 0:
            raise AuditoriaHistoricoError("Git interrompeu a leitura do historico.")
    except (OSError, ValueError, subprocess.TimeoutExpired, BrokenPipeError):
        raise AuditoriaHistoricoError("Falha ao examinar o historico Git.") from None
    finally:
        if "proc" in locals() and proc.poll() is None:
            proc.kill()
            proc.wait()
    return {
        "metodo": "git_rev_list_objects_all_and_cat_file",
        "somente_leitura": True,
        "valor_de_segredo_exibido": False,
        "blobs_candidatos": len(candidatos),
        "blobs_textuais_analisados": arquivos_verificados,
        "blobs_acima_do_limite": grandes,
        "categorias_de_achado": dict(sorted(resultados.items())),
        "exemplos_com_alias_sem_valor": exemplos,
        "revisao_manual_necessaria": bool(resultados or grandes),
        "avaliacao_exaustiva": False,
        "cobertura": "blobs textuais conhecidos nas referencias locais; sem LFS, objetos inalcançaveis e sistemas externos",
    }


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, default=Path("."))
    args = p.parse_args()
    try:
        resultado = auditar(args.root)
        print(json.dumps(resultado, ensure_ascii=False, sort_keys=True))
    except AuditoriaHistoricoError as exc:
        print(json.dumps({"status": "auditoria_inconclusiva", "motivo": str(exc)}, ensure_ascii=False))
        raise SystemExit(2) from None
    # Alertas historicos nao derrubam site nem fazem exclusao automatica.
    # Analise manual e rotacao de eventuais credenciais ficam pendentes.


if __name__ == "__main__":
    main()
