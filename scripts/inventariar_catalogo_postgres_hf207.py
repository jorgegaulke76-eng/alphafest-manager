"""HF207: inventario ESPERADO de catalogo PostgreSQL via leitura opt-in.

Nao faz backup, nao coleta linhas, nao certifica cobertura ou restauracao.
IDs sao HMAC-SHA256 com chave privada do operador (nunca no repositorio).
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import stat
import subprocess

DOMINIOS = frozenset({
    "dados_aplicacao", "auth_usuarios", "storage_metadados",
    "auth_politicas", "rls_permissoes", "funcoes_triggers_extensoes",
})
MAX_CATALOGO = 30000
MAX_BYTES = 4 * 1024 * 1024
REF = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")
HEX = re.compile(r"^[0-9a-f]{64}$")
IDENT = re.compile(r"^[^\x00-\x1f]{1,256}$")

# Consulta unica e fixa; exclui linhas da aplicacao e dados pessoais.
# NOTA: trata apenas de descoberta no catalogo, nao de permissao para restaurar.
SQL_CATALOGO = """
SELECT COALESCE(json_agg(z), '[]'::json)::text
FROM (
  SELECT 'relacao'::text AS tipo, n.nspname::text AS esquema,
         c.relname::text AS nome, c.relkind::text AS detalhe
    FROM pg_catalog.pg_class AS c
    JOIN pg_catalog.pg_namespace AS n ON n.oid = c.relnamespace
   WHERE n.nspname <> 'information_schema'
     AND n.nspname NOT LIKE 'pg_%' AND c.relkind IN ('r','p','v','m','f')
  UNION ALL
  SELECT 'politica', schemaname::text, policyname::text,
         tablename::text
    FROM pg_catalog.pg_policies
  UNION ALL
  SELECT 'funcao', n.nspname::text, p.proname::text,
         p.oid::text
    FROM pg_catalog.pg_proc AS p
    JOIN pg_catalog.pg_namespace AS n ON n.oid = p.pronamespace
   WHERE n.nspname <> 'information_schema' AND n.nspname NOT LIKE 'pg_%'
  UNION ALL
  SELECT 'gatilho', n.nspname::text, t.tgname::text,
         c.relname::text
    FROM pg_catalog.pg_trigger AS t
    JOIN pg_catalog.pg_class AS c ON c.oid = t.tgrelid
    JOIN pg_catalog.pg_namespace AS n ON n.oid = c.relnamespace
   WHERE NOT t.tgisinternal AND n.nspname <> 'information_schema'
     AND n.nspname NOT LIKE 'pg_%'
  UNION ALL
  SELECT 'extensao', 'extensions', e.extname::text, e.extversion::text
    FROM pg_catalog.pg_extension AS e
  ORDER BY tipo, esquema, nome, detalhe
  LIMIT 30001
) AS z;
""".strip()


def _privado(p, *, diretorio=False):
    try:
        st = p.lstat()
        tipo = stat.S_ISDIR(st.st_mode) if diretorio else stat.S_ISREG(st.st_mode)
        return tipo and st.st_uid == os.getuid() and (st.st_mode & 0o077) == 0
    except OSError:
        return False


def _chave(path):
    p = Path(path)
    if not _privado(p.parent, diretorio=True) or not _privado(p):
        raise ValueError("chave_nao_privada")
    fd = os.open(p, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    with os.fdopen(fd, "rb") as f:
        st = os.fstat(f.fileno())
        if (not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid()
                or st.st_mode & 0o077 or not 32 <= st.st_size <= 4096):
            raise ValueError("chave_invalida")
        return f.read(4097)


def _dominio(item):
    tipo, esquema = item["tipo"], item["esquema"]
    if tipo == "politica":
        return "auth_politicas" if esquema == "auth" else "rls_permissoes"
    if tipo in ("funcao", "gatilho", "extensao"):
        return "funcoes_triggers_extensoes"
    if esquema == "auth":
        return "auth_usuarios"
    if esquema == "storage":
        return "storage_metadados"
    return "dados_aplicacao"


def _converter(raw, chave):
    if not isinstance(raw, list) or len(raw) > MAX_CATALOGO:
        raise ValueError("catalogo_invalido_ou_truncado")
    itens = {}
    for registro in raw:
        if not isinstance(registro, dict) or set(registro) != {
                "tipo", "esquema", "nome", "detalhe"}:
            raise ValueError("registro_invalido")
        if registro["tipo"] not in ("relacao", "politica", "funcao",
                                    "gatilho", "extensao"):
            raise ValueError("tipo_invalido")
        if any(not isinstance(registro[k], str) or not IDENT.fullmatch(registro[k])
               for k in ("esquema", "nome", "detalhe")):
            raise ValueError("identificador_invalido")
        d = _dominio(registro)
        if d not in DOMINIOS:
            raise ValueError("dominio_invalido")
        # Separe campos com serializacao JSON canonica (sem colisoes de delimitador).
        canon = json.dumps([registro[k] for k in (
            "tipo", "esquema", "nome", "detalhe")], ensure_ascii=False,
            separators=(",", ":")).encode("utf-8")
        digest = hmac.new(chave, canon, hashlib.sha256).hexdigest()
        opaco = "a" + digest[:32]
        k = (d, opaco)
        if k in itens:
            raise ValueError("catalogo_duplicado")
        itens[k] = {"dominio": d, "id": opaco}
    return [itens[k] for k in sorted(itens)]


def coletar_catalogo_hf207(destino, chave_privada, *, projeto, snapshot,
                          executar=False, runner=None):
    """Por padrao NAO consulta DB e NAO escreve nada."""
    if not isinstance(projeto, str) or not REF.fullmatch(projeto):
        raise ValueError("projeto_invalido")
    if not isinstance(snapshot, str) or not HEX.fullmatch(snapshot):
        raise ValueError("snapshot_invalido")
    out = Path(destino)
    if not _privado(out.parent, diretorio=True) or out.exists() or out.is_symlink():
        raise ValueError("destino_nao_privado_ou_ocupado")
    chave = _chave(chave_privada)
    if not executar:
        return {"consulta_executada": False, "inventario_gerado": False,
                "origem_auditada": False, "backup_completo": False}
    # Sem URI/senha na linha de comando. Exige conexao privada fornecida via
    # variaveis PG* ao operador e aplica transacao read-only no cliente.
    if any(not os.environ.get(k) for k in ("PGHOST", "PGUSER", "PGDATABASE")):
        raise ValueError("conexao_nao_configurada")
    comando = ["psql", "-X", "-w", "-q", "-A", "-t",
               "-v", "ON_ERROR_STOP=1", "-c", SQL_CATALOGO]
    env = dict(os.environ)
    env["PGOPTIONS"] = ("-c default_transaction_read_only=on"
                        " -c statement_timeout=15000 -c lock_timeout=5000")
    func = subprocess.run if runner is None else runner
    try:
        resposta = func(comando, env=env, stdout=subprocess.PIPE,
                        stderr=subprocess.DEVNULL, check=False, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError("falha_consulta_catalogo") from exc
    if resposta.returncode != 0 or not isinstance(resposta.stdout, bytes):
        raise ValueError("falha_consulta_catalogo")
    if len(resposta.stdout) > MAX_BYTES:
        raise ValueError("catalogo_grande")
    try:
        catalogo = json.loads(resposta.stdout)
    except (ValueError, UnicodeError) as exc:
        raise ValueError("resposta_invalida") from exc
    itens = _converter(catalogo, chave)
    doc = {"versao": 1, "projeto": projeto, "snapshot": snapshot, "itens": itens}
    # Criacao exclusiva: nao sobrescreve arquivos ou segue symlinks.
    fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                 getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, sort_keys=True)
            f.write("\n")
    except Exception:
        out.unlink(missing_ok=True)
        raise
    resumo = {d: sum(i["dominio"] == d for i in itens) for d in sorted(DOMINIOS)}
    return {"consulta_executada": True, "inventario_gerado": True,
            "itens_catalogados": len(itens), "dominios": resumo,
            "origem_auditada": False, "backup_completo": False,
            "restauracao_comprovada": False}


def main():
    p = argparse.ArgumentParser(description="HF207 — catalogo PostgreSQL (opt-in)")
    p.add_argument("destino")
    p.add_argument("chave_hmac")
    p.add_argument("--projeto", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--execute", action="store_true")
    a = p.parse_args()
    try:
        out = coletar_catalogo_hf207(a.destino, a.chave_hmac,
                                    projeto=a.projeto, snapshot=a.snapshot,
                                    executar=a.execute)
        ok = True
    except (OSError, ValueError, TypeError):
        out = {"consulta_executada": False, "inventario_gerado": False,
               "backup_completo": False, "erros": ["operacao_invalida"]}
        ok = False
    print(json.dumps(out, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
