"""HF190: verificador OFFLINE de integridade de pacotes de backup cifrado.

Verifica metadados declarados e SHA-256 dos arquivos locais. Nao abre nem
decifra os pacotes; nao acessa Supabase, GitHub ou dados de producao.
Nenhum resultado equivale a recuperacao validada em ambiente isolado.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


_HEX64 = re.compile(r"^[0-9a-f]{64}$")


def _inteiro(value):
    return type(value) is int and value >= 0


def verificar_pacote_hf190(diretorio, *, buckets_esperados, objetos_esperados, app_rows_esperadas):
    """Retorna apenas erros estruturais, contagens e marcadores conservadores."""
    pasta = Path(diretorio)
    erros = []
    if not all(_inteiro(v) for v in (buckets_esperados, objetos_esperados, app_rows_esperadas)):
        raise ValueError("Contagens externas devem ser inteiros nao negativos.")
    if not pasta.is_dir() or pasta.is_symlink():
        return {"integros": False, "escopo_declarado_consistente": False,
                "restauracao_comprovada": False, "erros": ["diretorio_invalido"]}
    manifesto = pasta / "manifesto.json"
    if manifesto.is_symlink() or not manifesto.is_file():
        return {"integros": False, "escopo_declarado_consistente": False,
                "restauracao_comprovada": False, "erros": ["manifesto_ausente"]}
    try:
        if manifesto.stat().st_size > 1024 * 1024:
            raise ValueError("manifesto excede limite")
        dados = json.loads(manifesto.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return {"integros": False, "escopo_declarado_consistente": False,
                "restauracao_comprovada": False, "erros": ["manifesto_invalido"]}
    if not isinstance(dados, dict) or dados.get("versao") != 1 or not isinstance(dados.get("arquivos"), list):
        return {"integros": False, "escopo_declarado_consistente": False,
                "restauracao_comprovada": False, "erros": ["formato_invalido"]}
    arquivos = dados["arquivos"]
    if len(arquivos) > 10000:
        erros.append("manifesto_grande_demais")
        arquivos = arquivos[:10000]
    vistos = set()
    buckets = set()
    objetos = 0
    dump = 0
    linhas_declaradas = None
    for item in arquivos:
        if not isinstance(item, dict):
            erros.append("entrada_invalida")
            continue
        role = item.get("tipo")
        nome = item.get("arquivo")
        sha = item.get("sha256")
        tamanho = item.get("bytes")
        if (role not in ("postgres", "storage") or not isinstance(nome, str)
                or not isinstance(sha, str) or not _HEX64.fullmatch(sha)
                or not _inteiro(tamanho) or tamanho == 0):
            erros.append("metadados_invalidos")
            continue
        # Nomes simples: bloqueia traversal, caminhos absolutos e links externos.
        if (not nome or nome != Path(nome).name or nome.startswith(".")
                or not nome.endswith((".age", ".enc")) or "/" in nome or "\\" in nome):
            erros.append("caminho_inseguro")
            continue
        if nome in vistos:
            erros.append("arquivo_duplicado")
            continue
        vistos.add(nome)
        if role == "postgres":
            dump += 1
            if item.get("bucket") is not None:
                erros.append("postgres_com_bucket")
            linhas_declaradas = item.get("app_data_rows")
            if not _inteiro(linhas_declaradas):
                erros.append("linhas_declaradas_invalidas")
        else:
            bucket = item.get("bucket")
            qtd = item.get("objetos")
            if not isinstance(bucket, str) or not bucket.strip() or bucket in buckets or not _inteiro(qtd):
                erros.append("inventario_bucket_invalido")
            else:
                buckets.add(bucket)
                objetos += qtd
        p = pasta / nome
        if p.is_symlink() or not p.is_file():
            erros.append("artefato_ausente_ou_link")
            continue
        try:
            if p.stat().st_size != tamanho:
                erros.append("tamanho_divergente")
                continue
            h = hashlib.sha256()
            with p.open("rb") as arquivo:
                for parte in iter(lambda: arquivo.read(1024 * 1024), b""):
                    h.update(parte)
            if h.hexdigest() != sha:
                erros.append("hash_divergente")
        except OSError:
            erros.append("erro_ao_ler_artefato")
    if dump != 1:
        erros.append("postgres_unico_ausente")
    if len(buckets) != buckets_esperados:
        erros.append("quantidade_buckets_divergente")
    if objetos != objetos_esperados:
        erros.append("quantidade_objetos_divergente")
    if linhas_declaradas != app_rows_esperadas:
        erros.append("quantidade_app_rows_divergente")
    # HF257: a HF190 antes ignorava arquivos extras. Um SQL em claro,
    # chave privada ou pacote órfão podia coexistir com os arquivos válidos
    # e ainda resultar em "integros=True". Recusar conteúdo não listado;
    # manifesto.hmac é o único auxiliar previsto pela HF191.
    permitidos = {"manifesto.json", "manifesto.hmac"} | vistos
    try:
        for entrada in pasta.iterdir():
            if (entrada.name not in permitidos or entrada.is_symlink()
                    or not entrada.is_file()):
                erros.append("arquivo_extra_ou_tipo_invalido")
                break
    except OSError:
        erros.append("listagem_do_pacote_indisponivel")
    # Manifestos e hashes nao verificam conteudo decifrado, permissoes
    # PostgreSQL, bytes originais de Storage nem restauracao.
    return {"integros": not erros, "escopo_declarado_consistente": not erros,
            "restauracao_comprovada": False,
            "buckets_declarados": len(buckets), "objetos_declarados": objetos,
            "erros": sorted(set(erros))}


def main():
    p = argparse.ArgumentParser(description="HF190: confere arquivos cifrados locais; NAO valida restauracao")
    p.add_argument("diretorio", help="Pasta privada que contem manifesto.json e arquivos cifrados")
    p.add_argument("--buckets", type=int, required=True, help="Quantidade de buckets consultada independentemente")
    p.add_argument("--objetos", type=int, required=True, help="Quantidade de objetos consultada independentemente")
    p.add_argument("--app-rows", type=int, required=True, help="Contagem atual independente de app_data")
    args = p.parse_args()
    resultado = verificar_pacote_hf190(
        args.diretorio, buckets_esperados=args.buckets,
        objetos_esperados=args.objetos, app_rows_esperadas=args.app_rows,
    )
    print(json.dumps(resultado, ensure_ascii=False, sort_keys=True))
    return 0 if resultado["integros"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
