"""HF286: comparação real (sem deploy) das páginas públicas com a prévia Criaê."""
from __future__ import annotations

import json
import re
from pathlib import Path
from playwright.sync_api import sync_playwright
from site_alphafest.site_criae_hf285_service import criae_page, inject_criae_home

OUT = Path("hf286-design-reference")
OUT.mkdir(exist_ok=True)
styles = {}


def inspect(page, key: str, url: str, response):
    page.wait_for_timeout(700)
    page.evaluate("window.scrollTo(0,0)")
    page.screenshot(path=str(OUT / (key + "-desktop.png")), animations="disabled")
    if key != "home":
        page.screenshot(path=str(OUT / (key + "-full.png")), full_page=True,
                        animations="disabled")
    data = page.evaluate("""() => {
        const result = {};
        for (const s of ['body','.header','.site-nav','.site-nav-in','h1','h2',
                          'main','.afsp-main','.afsp-card','.ac','.ac-hero',
                          '.ac-card','.ac-form','#corp-form','footer']) {
            let el=document.querySelector(s); if(!el)continue;
            let st=getComputedStyle(el), r=el.getBoundingClientRect();
            result[s]={fontFamily:st.fontFamily,fontSize:st.fontSize,fontWeight:st.fontWeight,
                       color:st.color,background:st.backgroundColor,bgImage:st.backgroundImage,
                       borderRadius:st.borderRadius,padding:st.padding,maxWidth:st.maxWidth,
                       width:Math.round(r.width)};
        }
        return {title:document.title,styles:result,
                horizontalOverflow:document.documentElement.scrollWidth-document.documentElement.clientWidth};
    }""")
    styles[key] = {"url":url,"status":response.status if response else 200,**data}


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-sandbox"], headless=True)
    live_home = None
    for key, url in [("home","https://alphafest.com.br/"),
                     ("empresas","https://alphafest.com.br/empresas/"),
                     ("topos","https://alphafest.com.br/topos-de-bolo/")]:
        page=browser.new_page(viewport={"width":1365,"height":900},device_scale_factor=1)
        try:
            response=page.goto(url,wait_until="domcontentloaded",timeout=30000)
            if key == "home" and response and response.status == 200:
                live_home=page.content()
            inspect(page,key,url,response)
        except Exception as e:
            styles[key]={"url":url,"error":str(e)}
        finally:
            page.close()

    if not live_home:
        raise RuntimeError("Não foi possível capturar o cabeçalho oficial AlphaFest.")
    # Para aferir o padrão visual, renderizar o main Criaê *dentro* da página
    # de Topos (capturada ao vivo), preservando o CSS, a marca e o header reais.
    preview=criae_page("11972949533",inject_criae_home(live_home))
    main_match=re.search(r'<main class="ac">.*?</main>', preview, flags=re.S)
    style_match=re.search(r'<style>\s*/\* HF286: Criae visual alinhado ao site \*/.*?</style>', preview, flags=re.S)
    assert main_match and style_match, "Marcações da prévia Criaê não encontradas."
    main_html=main_match.group(0)
    criae_css=style_match.group(0)
    def apply_to_live(page):
        page.goto("https://alphafest.com.br/topos-de-bolo/",wait_until="domcontentloaded",timeout=30000)
        page.evaluate("""({markup,style}) => {
            document.querySelector('main').outerHTML=markup;
            document.head.insertAdjacentHTML('beforeend',style);
            document.title='Criaê - Uma Experiência AlphaFest | Prévia visual';
            const nav=document.querySelector('.site-nav-in');
            if(nav && !nav.querySelector('a[href="/criae/"]'))nav.insertAdjacentHTML('beforeend','<a href="/criae/">Criaê · Eventos</a>');
        }""", {"markup":main_html,"style":criae_css})
        page.wait_for_timeout(300)

    page=browser.new_page(viewport={"width":1365,"height":900},device_scale_factor=1)
    apply_to_live(page)
    assert page.locator('#historia').count() == 1
    assert page.locator('.ac-story-card').count() == 3
    assert page.locator('.ac-story-mascots img').count() == 1
    assert page.get_by_role('link',name='Conheça nossa história').count() == 1
    inspect(page,"criae","preview-from-live-shell",None)
    # Copia da prévia para conferência estética online, com links e imagens
    # rebaseados para o endereço público; as solicitações ainda não são enviadas.
    html_preview=page.content().replace("<head>","<head><base href='https://alphafest.com.br/'>",1)
    (OUT/"criae-visual.html").write_text(html_preview,encoding="utf-8")
    page.close()

    mobile=browser.new_page(viewport={"width":390,"height":844},device_scale_factor=1,
                            is_mobile=True,has_touch=True)
    apply_to_live(mobile)
    assert mobile.locator('#historia').count() == 1
    assert mobile.locator('.ac-story-card').count() == 3
    overflow=mobile.evaluate("document.documentElement.scrollWidth-document.documentElement.clientWidth")
    assert overflow <= 4, f"Criaê com overflow mobile: {overflow}"
    mobile.screenshot(path=str(OUT/"criae-mobile.png"),full_page=True,animations="disabled")
    mobile.close()
    browser.close()

(OUT/"computed-styles.json").write_text(json.dumps(styles,ensure_ascii=False,indent=2),encoding="utf-8")
for key,data in styles.items():
    print(key,data.get("status"),data.get("error"),data.get("horizontalOverflow"))
assert styles["home"]["status"] == styles["topos"]["status"] == styles["criae"]["status"] == 200
