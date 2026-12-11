"""HF286: comparação real (sem deploy) das páginas públicas com a prévia Criaê."""
from __future__ import annotations

import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from site_criae_hf285_service import criae_page, inject_criae_home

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
    preview=criae_page("11972949533",inject_criae_home(live_home))
    (OUT/"criae-local.html").write_text(preview,encoding="utf-8")
    url=(OUT/"criae-local.html").resolve().as_uri()
    page=browser.new_page(viewport={"width":1365,"height":900},device_scale_factor=1)
    response=page.goto(url,wait_until="domcontentloaded",timeout=30000)
    inspect(page,"criae",url,response)
    page.close()

    mobile=browser.new_page(viewport={"width":390,"height":844},device_scale_factor=1,
                            is_mobile=True,has_touch=True)
    mobile.goto(url,wait_until="domcontentloaded")
    mobile.wait_for_timeout(500)
    overflow=mobile.evaluate("document.documentElement.scrollWidth-document.documentElement.clientWidth")
    assert overflow <= 4, f"Criaê com overflow mobile: {overflow}"
    mobile.screenshot(path=str(OUT/"criae-mobile.png"),full_page=True,animations="disabled")
    mobile.close()
    browser.close()

(OUT/"computed-styles.json").write_text(json.dumps(styles,ensure_ascii=False,indent=2),encoding="utf-8")
for key,data in styles.items():
    print(key,data.get("status"),data.get("error"),data.get("horizontalOverflow"))
assert styles["home"]["status"] == styles["topos"]["status"] == styles["criae"]["status"] == 200
