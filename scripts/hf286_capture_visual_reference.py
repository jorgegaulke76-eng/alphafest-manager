"""HF286: capture real AlphaFest design references; read-only browser, no publication."""
from __future__ import annotations
import json
import pathlib
from playwright.sync_api import sync_playwright
from site_criae_hf285_service import criae_page
from site_completo_service import gerar_html_site_completo

OUT=pathlib.Path("hf286-design-reference")
OUT.mkdir(exist_ok=True)
company={"nome":"AlphaFest", "subtitulo":"Personalizados & Balões",
         "celular":"(11) 97294-9533","whatsapp_catalogo":"11972949533",
         "cidade":"Itatiba","uf":"SP"}
home=gerar_html_site_completo([],company,modo_preview=True)
(OUT/"criae-local.html").write_text(criae_page("11972949533",home),encoding="utf-8")
styles={}
with sync_playwright() as p:
    browser=p.chromium.launch(args=["--no-sandbox"],headless=True)
    for key,url in [
        ("home","https://alphafest.com.br/"),
        ("empresas","https://alphafest.com.br/empresas/"),
        ("topos","https://alphafest.com.br/topos-de-bolo/"),
        ("criae","file://"+str((OUT/"criae-local.html").resolve())),
    ]:
        page=browser.new_page(viewport={"width":1365,"height":900},device_scale_factor=1)
        try:
            response=page.goto(url,wait_until="domcontentloaded",timeout=30000)
            page.wait_for_timeout(1200)
            page.evaluate("window.scrollTo(0,0)")
            page.screenshot(path=str(OUT/(key+"-desktop.png")),animations="disabled")
            if key in ("empresas","topos","criae"):
                page.screenshot(path=str(OUT/(key+"-full.png")),full_page=True,animations="disabled")
            data=page.evaluate("""() => {
              const result = {};
              for (const s of ['body','.site-header','.site-nav','.site-nav-in','h1','h2','main','section','.corp-main','.corp-card','.afsp-main','.afsp-card','.afsp-quote','.ac','.ac-hero','.ac-card','.ac-form','#corp-form','footer']) {
                let el=document.querySelector(s); if(!el)continue;
                let st=getComputedStyle(el);
                let r=el.getBoundingClientRect();
                result[s]={tag:el.tagName,classes:el.className?.toString().slice(0,100),fontFamily:st.fontFamily,fontSize:st.fontSize,fontWeight:st.fontWeight,color:st.color,background:st.backgroundColor,bgImage:st.backgroundImage,borderRadius:st.borderRadius,padding:st.padding,margin:st.margin,maxWidth:st.maxWidth,width:Math.round(r.width),x:Math.round(r.x)};
              }
              return {title:document.title,styles:result,bodyFont:document.fonts?.status,horizontalOverflow:document.documentElement.scrollWidth-document.documentElement.clientWidth}
            }""")
            styles[key]={"url":url,"status":response.status if response else None,...data}
        except Exception as e:
            styles[key]={"url":url,"error":str(e)}
        finally:
            page.close()
    browser.close()
(OUT/"computed-styles.json").write_text(json.dumps(styles,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps({k:{"status":v.get("status"),"error":v.get("error"),"title":v.get("title")} for k,v in styles.items()},ensure_ascii=False))
