"""Editor 3D integrado ao site público AlphaFest."""
from __future__ import annotations

import json
import re
from pathlib import Path

from site_corporativo_service import _usar_cabecalho_rodape_da_home

STUDIO_URL = "/estudio-3d/"
STUDIO_ASSETS = Path(__file__).resolve().parent / "assets" / "estudio-3d"
_ARQUIVO_BUILD = re.compile(r"(?:estudio|model-worker)-[\w-]{8,20}\.js|manifold-[\w-]{8,20}\.wasm", re.ASCII)


def studio_asset_publico(caminho: str) -> bool:
    prefixo = "assets/estudio-3d/"
    if not caminho.startswith(prefixo):
        return False
    nome = caminho[len(prefixo):]
    return nome == "licencas.txt" or bool(_ARQUIVO_BUILD.fullmatch(nome))


def carregar_estudio() -> tuple[str, dict[str, bytes]]:
    """Só carrega os arquivos compilados necessários para o editor público."""
    try:
        manifest = json.loads((STUDIO_ASSETS / "manifest.json").read_text(encoding="utf-8"))
        entrada = manifest["src/main.jsx"]["file"]
        arquivos = {
            f"assets/estudio-3d/{arquivo.name}": arquivo.read_bytes()
            for arquivo in STUDIO_ASSETS.iterdir()
            if arquivo.is_file() and studio_asset_publico(f"assets/estudio-3d/{arquivo.name}")
        }
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise ValueError("O build público do Estúdio 3D está ausente ou inválido.") from exc
    caminho_entrada = f"assets/estudio-3d/{entrada}"
    if (caminho_entrada not in arquivos
            or "assets/estudio-3d/licencas.txt" not in arquivos
            or not any(Path(c).name.startswith("model-worker-") for c in arquivos)
            or not any(c.endswith(".wasm") for c in arquivos)):
        raise ValueError("O build do Estúdio 3D está incompleto. Gere o pacote novamente.")
    return "/" + caminho_entrada, arquivos


def inject_estudio_navigation(html: str) -> str:
    """Inclui uma entrada na navegação oficial, inclusive na Home."""
    nav = re.search(r'(<nav class="site-nav"[^>]*>\s*<div class="site-nav-in"[^>]*>)(.*?)(</div>\s*</nav>)', html, re.S)
    if not nav or f'href="{STUDIO_URL}"' in nav.group(2):
        return html
    atalho = f'<a href="{STUDIO_URL}">Estúdio 3D</a>'
    return html[:nav.start(3)] + atalho + html[nav.start(3):]


def chamada_estudio() -> str:
    return (
        '<p class="afsp-studio-callout"><a href="/estudio-3d/">Abrir o Estúdio 3D</a>'
        ' · Crie um cortador e um carimbo com a sua arte.</p>'
    )


def estudio_page(shell: str, entrada: str, *, api_path: str = "") -> str:
    """Subpágina pública com identidade e navegação da Home AlphaFest."""
    if not entrada.startswith("/") or not studio_asset_publico(entrada[1:]) or not entrada.endswith(".js"):
        raise ValueError("Entrada do Estúdio 3D inválida.")
    if api_path and not re.fullmatch(r"/(?:[a-z0-9-]+/)*api", api_path):
        raise ValueError("Caminho da API do Estúdio 3D inválido.")
    atributo_api = f' data-api-path="{api_path}"' if api_path else ""
    pagina = '''<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Estúdio 3D | AlphaFest</title>
<meta name="description" content="Crie cortador e carimbo com sua arte, ajuste as medidas e confira as peças em 3D. Exporte STL com o plano Studio.">
<meta name="robots" content="index,follow">
<meta name="theme-color" content="#0760b9">
<link rel="canonical" href="https://alphafest.com.br/estudio-3d/">
<style>
.af-estudio{box-sizing:border-box;max-width:1180px;margin:0 auto;padding:28px 20px 52px;color:#173759}
.af-estudio-head{display:flex;align-items:flex-end;justify-content:space-between;flex-wrap:wrap;gap:13px 25px;padding:0 0 14px;margin-bottom:4px}
.af-estudio-head h1{color:#075a9c;font-size:clamp(29px,5vw,44px);line-height:1.18;margin:4px 0 7px}
.af-estudio-head p{max-width:660px;margin:0;color:#456179;line-height:1.6}
.af-estudio-head a{color:#075a9c;font-weight:700}
.af-estudio-quote{display:inline-flex;min-height:42px;align-items:center;padding:6px 12px;border:1px solid #d6e8f6;border-radius:9px;background:#f6fbff;text-decoration:none}
#alphafest-studio-root{scroll-margin-top:150px;min-height:90px}
.af-estudio+.footer nav a{color:#bde3ff}
@media(max-width:680px){.af-estudio{padding:20px 12px 36px}.af-estudio-head{padding-bottom:10px}.af-estudio-head p{font-size:14px}}
</style></head><body>
<header class="corp-hero"></header>
<main class="af-estudio" id="estudio-3d">
  <div class="af-estudio-head">
    <div>
      <a href="/impressao-3d/">Impressão 3D</a>
      <h1>Estúdio 3D AlphaFest</h1>
      <p>Transforme sua arte em um cortador e um carimbo. Ajuste as medidas e confira o encaixe em 3D. Os arquivos STL ficam disponíveis no plano Studio.</p>
    </div>
    <a class="af-estudio-quote" href="/impressao-3d/#afsp-quote-heading">Pedir fabricação</a>
  </div>
  <div id="alphafest-studio-root"__API__>
    <noscript>Ative o JavaScript para gerar e baixar suas peças.</noscript>
  </div>
</main>
<footer class="corp-simple-footer">AlphaFest · Estamos presentes em cada presente!</footer>
<script type="module" src="__ENTRADA__"></script>
</body></html>'''
    return _usar_cabecalho_rodape_da_home(pagina.replace("__ENTRADA__", entrada).replace("__API__", atributo_api), inject_estudio_navigation(shell))
