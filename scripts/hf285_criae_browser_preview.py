"""HF285: test render and quote intent in desktop/mobile Chromium; no production deploy."""
from __future__ import annotations

from pathlib import Path
from playwright.sync_api import sync_playwright
from site_alphafest.site_criae_hf285_service import criae_page
from site_alphafest.site_completo_service import gerar_html_site_completo

OUTPUT = Path("hf285-criae-preview")
OUTPUT.mkdir(exist_ok=True)
HTML = OUTPUT / "index.html"
empresa = {"nome": "AlphaFest", "subtitulo": "Personalizados & Balões",
           "celular": "(11) 97294-9533", "whatsapp_catalogo": "11972949533",
           "cidade": "Itatiba", "uf": "SP"}
home = gerar_html_site_completo([], empresa, modo_preview=True)
HTML.write_text(criae_page("11972949533", home), encoding="utf-8")


def exercise(page, *, mobile: bool):
    page.goto(HTML.resolve().as_uri(), wait_until="domcontentloaded")
    page.get_by_role("heading", name="CRIAÊ Oficinas Personalizadas", level=1, exact=True).wait_for()
    assert page.locator(".ac-pacote").count() == 4
    assert page.locator(".ac-3d-icon").count() == 22
    assert page.locator("#historia .ac-3d-icon").count() == 3
    assert page.locator('nav.site-nav a[href="/estudio-3d/"]').count() == 1
    assert page.locator(".ac-card .ac-3d-icon").count() == 15
    assert page.locator("#modalidades .ac-3d-icon").count() == 3
    assert page.locator("#pecas .ac-3d-icon").count() == 6
    assert page.locator("#monta-leva-3d .ac-3d-icon").count() == 3
    assert page.locator("#pacotes .ac-3d-icon").count() == 3
    assert page.locator(".ac-step .ac-3d-icon").count() == 4
    assert page.locator('link[rel="canonical"]').get_attribute("href") == "https://alphafest.com.br/criae/"
    # Catálogo horizontal: sete painéis e 20 ilustrações dos originais.
    panels = page.locator(".ac-art-paisagem")
    assert panels.count() == 7
    assert page.locator(".ac-art-crop").count() == 20
    for panel in panels.all():
        box = panel.bounding_box()
        assert box and box["width"] <= page.viewport_size["width"], box
        if not mobile:
            assert box["width"] > box["height"], (panel.get_attribute("data-catalogo"), box)
        assert panel.evaluate("(el) => el.scrollWidth <= el.clientWidth + 1")
    prod1 = page.locator('[data-catalogo="produtos-1"]')
    prod2 = page.locator('[data-catalogo="produtos-2"]')
    assert prod2.bounding_box()["y"] > prod1.bounding_box()["y"] + prod1.bounding_box()["height"]
    assert abs(prod1.bounding_box()["width"] - prod2.bounding_box()["width"]) < 2
    for panel in (prod1, prod2):
        panel.screenshot(path=str(OUTPUT / (panel.get_attribute("data-catalogo") + ("-mobile.png" if mobile else "-desktop.png"))))
    # Capturas visuais antes do preenchimento. Cabeçalho fixo só vira estático
    # no navegador de teste para evitar o deslocamento do screenshot full-page.
    page.add_style_tag(content=".header,.site-nav{position:static!important;top:auto!important}")
    page.evaluate("window.scrollTo(0, 0)")
    page.screenshot(path=str(OUTPUT / ("mobile.png" if mobile else "desktop.png")),
                    full_page=True, animations="disabled")
    page.locator("#criae-evento").select_option(label="Aniversário")
    page.locator("#corp-item").select_option(label="CRIAÊ Fun - 50 participantes")
    page.locator("#corp-qtd").fill("50")
    page.locator("#criae-peca").select_option(label="Camiseta")
    page.locator("#criae-modalidade").select_option(label="Cenário pré-estampado")
    page.locator("#criae-cidade").fill("Itatiba/SP")
    page.locator("#corp-detalhes").fill("Tema floresta e pets")
    page.evaluate("window._criaeWhatsApp = null; window.open=(url) => { window._criaeWhatsApp=url; }")
    page.locator("#corp-form button[type='submit']").click()
    dest = page.evaluate("window._criaeWhatsApp")
    assert dest and "wa.me/5511972949533" in dest, dest
    from urllib.parse import unquote
    msg = unquote(dest)
    for label in ("CRIAÊ Fun - 50", "Aniversário", "Cenário pré-estampado", "Itatiba", "floresta"):
        assert label in msg, label
    overflow = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    assert overflow <= 4, f"{'mobile' if mobile else 'desktop'} horizontal overflow: {overflow}px"
    return dest


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
    desktop = browser.new_page(viewport={"width": 1365, "height": 900},
                               device_scale_factor=1)
    exercise(desktop, mobile=False)
    mobile = browser.new_page(viewport={"width": 390, "height": 844},
                              device_scale_factor=1, is_mobile=True,
                              has_touch=True, user_agent="Mozilla/5.0 (Mobile)")
    exercise(mobile, mobile=True)
    browser.close()
print("HF285: Chromium desktop e mobile, pacote, CTA e WhatsApp aprovados.")
