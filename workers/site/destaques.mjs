// Inserted in the Manager hero. The campaign, catalog and editor remain live.
export const highlights=`<div id="atalhos"><nav class="features" aria-label="Crie com a gente"><a class="feature pink" href="/criae/"><div class="content"><h2>CRIAÊ</h2><p>Cada convidado cria sua lembrança na oficina da festa.</p><span class="action">Conhecer oficinas<svg aria-hidden="true" focusable="false" class="lucide lucide-arrow-right" xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M5 12h14"></path>
  <path d="m12 5 7 7-7 7"></path>
</svg></span></div><span class="art"><img width="360" height="360" src="/assets/img/7b12b588dd1fc3c931c5a365.webp" alt="" draggable="false"></span><i class="stars" aria-hidden="true"><b></b><b></b><b></b></i></a>
<a class="feature blue" href="/estudio-3d/"><div class="content"><h2>Estúdio 3D</h2><p>Crie cortadores, chaveiros e moldes para impressão 3D.</p><span class="action">Abrir o Estúdio<svg aria-hidden="true" focusable="false" class="lucide lucide-arrow-right" xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M5 12h14"></path>
  <path d="m12 5 7 7-7 7"></path>
</svg></span></div><span class="art"><img width="360" height="360" src="/assets/img/e40beadc12ded6b4820a1b7c.webp" alt="" draggable="false"></span><i class="stars" aria-hidden="true"><b></b><b></b><b></b></i></a>
<a class="feature gold" href="/arquivos-digitais/"><div class="content"><h2>Arquivos Digitais</h2><p>Escolha um topo de bolo para imprimir e montar em casa.</p><span class="action">Ver arquivos<svg aria-hidden="true" focusable="false" class="lucide lucide-arrow-right" xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M5 12h14"></path>
  <path d="m12 5 7 7-7 7"></path>
</svg></span></div><span class="art"><img width="360" height="360" src="/assets/img/da220b88adb99427b1d698a0.webp" alt="" draggable="false"></span><i class="stars" aria-hidden="true"><b></b><b></b><b></b></i></a>
<a class="feature mint" href="/alphafest-digital/"><div class="content"><h2>AlphaFest Digital</h2><p>Site, vitrine de vendas e ferramentas de precificação 3D para o seu negócio.</p><span class="action">Conhecer<svg aria-hidden="true" focusable="false" class="lucide lucide-arrow-right" xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
  <path d="M5 12h14"></path>
  <path d="m12 5 7 7-7 7"></path>
</svg></span></div><span class="art"><svg aria-hidden="true" focusable="false" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect width="20" height="14" x="2" y="3" rx="2"></rect><path d="M8 21h8"></path><path d="M12 17v4"></path><path d="m6 14 3.5-3.5 2.5 2.5L16 9"></path><path d="M13.5 9H16v2.5"></path></svg></span><i class="stars" aria-hidden="true"><b></b><b></b><b></b></i></a>
</nav></div>`;
export const homeStyle=`<style>
@font-face{font-family:AFInter;font-weight:100 900;font-display:swap;src:url('/af-inter-latin-v2.woff2') format('woff2')}
#atalhos{--ink:#102c52;--link:#0068c2;--rule:#deecfa;--pad:clamp(24px,5vw,88px);--whats:#0aaf58;color:var(--ink);font:16px AFInter,Inter,Arial,sans-serif;}
#atalhos *{box-sizing:border-box}
#atalhos h2,#atalhos p{margin:0}
#atalhos img,#atalhos svg{display:block}
#atalhos img{max-width:100%}
#atalhos a{color:inherit;text-decoration:none}
#atalhos a{-webkit-tap-highlight-color:transparent}
#atalhos svg{flex-shrink:0;width:1.2em;height:1.2em}
#atalhos :focus-visible{outline:3px solid #003582;outline-offset:4px}
#atalhos .action{display:flex;align-items:center}
#atalhos .stars{position:absolute;pointer-events:none;width:54px;height:56px;transform:rotate(7deg)}
#atalhos .stars b{position:absolute;aspect-ratio:1;background:#ffc526;clip-path:polygon(50% 0,59% 31%,68% 41%,100% 50%,68% 59%,59% 69%,50% 100%,41% 69%,32% 59%,0 50%,32% 41%,41% 31%);width:55%;top:0;right:0}
#atalhos .stars b:nth-child(2){width:38%;bottom:4%;left:12%;top:auto;background:#f14e9a}
#atalhos .stars b:nth-child(3){width:26%;left:0;top:12%;background:#17b5ec}
#atalhos .features{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:18px;isolation:isolate}
#atalhos .pink{--light:#fff2fa;--dark:#ffd7ed;--stroke:#ffc6e4;--accent:#bc1167;--button:#c81772;--spot:#ffa6cf}
#atalhos .blue{--light:#effbff;--dark:#c9eaff;--stroke:#acdffa;--accent:#005ab5;--button:#046ccc;--spot:#80ccff}
#atalhos .mint{--light:#eafff5;--dark:#c9f5df;--stroke:#a9e8c8;--accent:#046c4e;--button:#047857;--spot:#6ee7b7}
#atalhos .gold{--light:#fff9df;--dark:#ffe59a;--stroke:#ffda82;--accent:#793d00;--button:#903f07;--spot:#ffcc54}
#atalhos .feature{position:relative;isolation:isolate;overflow:hidden;background:linear-gradient(114deg,var(--light) 4%,var(--dark));border:1px solid var(--stroke);border-radius:25px;box-shadow:0 7px 15px #1349770d}
#atalhos .feature{min-height:212px;display:flex;padding:25px 0 24px clamp(16px,1.9vw,27px);transition:transform .2s ease,box-shadow .2s ease}
#atalhos .feature::before{content:"";position:absolute;z-index:-1;inset:auto -10% -45% auto;width:53%;aspect-ratio:1;border-radius:50%;background:var(--spot);opacity:.38}
#atalhos .feature .stars{right:4.2%;top:6%;transform:scale(.63) rotate(15deg)}
#atalhos .feature.pink .stars{display:none}
#atalhos .gold .stars b:first-child{background:#fb9a14}
#atalhos .feature .content{display:flex;flex-direction:column;align-items:flex-start;width:56%}
#atalhos .feature h2{font-size:clamp(20px,1.7vw,26px);color:var(--accent);line-height:1.12;letter-spacing:-.045em;font-weight:860;white-space:nowrap}
#atalhos .feature p{font-size:clamp(14px,1.075vw,15.7px);line-height:1.45;font-weight:500;color:#213c59;margin:10px 0 20px;letter-spacing:-.012em}
#atalhos .action{font-size:14px;line-height:1.25;gap:9px;font-weight:730;color:white;background:var(--button);padding:12px 15px;border-radius:12px;margin-top:auto;box-shadow:0 4px 8px #0a23431c;letter-spacing:-.02em;white-space:nowrap}
#atalhos .action svg{stroke-width:2.4;transition:transform .2s ease}
#atalhos .art{position:absolute;right:0;top:12%;bottom:7%;width:44%;z-index:-1;display:flex;align-items:center;justify-content:center}
#atalhos .art img{width:100%;height:auto;filter:drop-shadow(0 8px 6px #2430681c)}
#atalhos .mint .art{color:var(--accent);opacity:.85}
#atalhos .mint .art svg{width:78%;height:auto}
#atalhos .pink .art{width:42%;right:1.9%;top:7%}
#atalhos .blue .art{width:47%;right:-1%}
#atalhos .gold .art{right:.6%;top:16%}
@media(hover:hover){#atalhos .feature:hover{transform:translateY(-4px);box-shadow:0 14px 25px #1f59831a}#atalhos .feature:hover .action svg{transform:translateX(4px)}}
@media(max-width:1150px) and (min-width:851px){
 #atalhos .features{grid-template-columns:repeat(2,minmax(0,1fr))}
}
@media(max-width:1150px){
 #atalhos{--pad:3vw}
 #atalhos .features{gap:15px}
 #atalhos .feature{min-height:202px}
 #atalhos .action{font-size:13px;padding:12px;gap:5px}
 #atalhos .feature .content{width:59%}
 #atalhos .feature p{font-size:13.5px}
 #atalhos .pink .art{width:39%;right:2%}
 #atalhos .blue .art{right:-2%;width:44%}
 #atalhos .gold .art{width:41%}
}
@media(max-width:970px) and (min-width:851px){
 #atalhos .feature{padding:17px 12px 19px}
 #atalhos .feature h2{font-size:20px}
 #atalhos .feature p{font-size:13px}
 #atalhos .action{font-size:12px}
 #atalhos .feature .art{top:18%;right:0;width:38%}
}
@media(max-width:850px){
 #atalhos{--pad:clamp(14px,4vw,26px)}
 #atalhos .features{grid-template-columns:1fr;gap:13px}
 #atalhos .feature{min-height:149px;padding:18px 22px;border-radius:21px}
 #atalhos .feature h2{font-size:25px}
 #atalhos .feature p{font-size:15px;margin:6px 0 12px}
 #atalhos .feature .content{width:65%}
 #atalhos .feature::before{width:220px;bottom:-95px;right:-39px}
 #atalhos .feature .art{right:5%;top:3%;bottom:3%;width:30%}
 #atalhos .art img{height:100%;object-fit:contain}
 #atalhos .pink .art{top:7%;bottom:7%}
 #atalhos .blue .art{top:0;bottom:0}
 #atalhos .feature .stars{right:2%;top:1%}
 #atalhos .action{gap:8px;padding:10px 13px;font-size:14px}
}
@media(max-width:610px){
 #atalhos .feature{padding:15px 0 15px 17px;min-height:144px}
 #atalhos .feature .content{width:62%}
 #atalhos .feature p{font-size:13.5px;line-height:1.38;margin:7px 0 11px}
 #atalhos .feature h2{font-size:clamp(21px,5.95vw,25px)}
 #atalhos .feature .art{right:1%;top:4%;bottom:3%;width:38%}
 #atalhos .feature.pink .art{right:2.5%;width:35%}
 #atalhos .feature.blue .art{width:41%;right:-.7%}
 #atalhos .feature .stars{right:-1%;top:-4%;transform:scale(.47)}
 #atalhos .feature::before{bottom:-64px;right:-37px;width:164px}
 #atalhos .action{font-size:13px;padding:10px 12px}
 #atalhos .features{gap:11px}
}
@media(max-width:365px){
 #atalhos .feature{padding-left:12px}
 #atalhos .feature p{font-size:13px}
 #atalhos .feature .art{width:35%}
 #atalhos .action{font-size:12px;padding:10px}
}
@media(prefers-reduced-motion:reduce){#atalhos *{transition:none!important}}
#atalhos .gold{--button:#5733b2;--accent:#392588}
@media(min-width:971px){
 #atalhos .feature.pink .content{width:54%}
}
@media(max-width:610px){
 #atalhos .feature{min-height:134px;padding-block:11px}
 #atalhos .feature p{margin:5px 0 9px}
 #atalhos .feature .stars{display:none}
}
@media(max-width:365px){#atalhos .feature .action{padding:9px 10px}#atalhos .feature p{font-size:12.6px}}

html{scroll-padding-top:var(--af-v2-offset,152px)}
#inicio,#categorias,#produtos,#servicos,#galeria,#dicas-alphafest,#depoimentos,#quem-somos,#contato,#novidades-alphafest{scroll-margin-top:0!important}
#inicio{background:linear-gradient(0deg,#fff,#ffffff00 45%),linear-gradient(105deg,#e8f7ff,#f9fcff 40%,#fff2fa)}
#inicio .hero-in{width:min(1240px,100% - clamp(48px,10vw,176px));padding:34px 0 4px;display:grid;grid-template-columns:1.16fr 1fr;gap:24px 3.7%;align-items:center;font-family:AFInter,Inter,Arial,sans-serif}
#inicio .hero-in>div:first-child{padding-left:2%;min-width:0}
#inicio h1{font-size:clamp(36px,3.3vw,49px);font-weight:860;line-height:1.06;letter-spacing:-.05em;margin:0 0 14px;color:#102c52}
#inicio h1 span{-webkit-box-decoration-break:clone;box-decoration-break:clone}
#inicio .hero-in>div:first-child p{font-size:clamp(14px,1.1vw,16.5px);margin:0;line-height:1.5;color:#405774}
#inicio .hero-actions{margin:16px 0 0}
#inicio .hero-actions a{padding:12px 18px;font-size:15px}
#inicio .hf48-trust{gap:6px;margin-top:14px}
#inicio .hf48-trust span{padding:7px 9px;font-size:clamp(11px,.83vw,12px);font-weight:670}
#inicio .hf48-real-balloons{top:40px;left:-9px;width:5.9vw;max-width:140px;mask-image:linear-gradient(#000 72%,transparent)}
#inicio .hf48-mascot-hero{padding:0 0 0;display:grid;grid-template-columns:52% 48%;min-height:0;gap:0;align-items:center}
#inicio .hf48-mascot-hero::before{top:0;right:7%;font-size:19px;letter-spacing:7px}
#inicio .hf48-mascot-copy h2{font-size:clamp(21px,1.9vw,27px);color:#102c52;margin:0 0 11px;letter-spacing:-.035em;line-height:1.12}
#inicio .hf48-mascot-copy p{font-size:14px;line-height:1.5;color:#405774;margin:0}
#inicio .hf48-hero-benefits{display:grid;gap:6px;margin:14px 0 0}
#inicio .hf48-hero-benefit{font-size:12px;line-height:1.3;padding:5px 9px;background:#fff;font-weight:690}
#inicio .hf48-hero-benefit b{width:25px;height:25px;flex:none}
#inicio .hf48-mascot-note{font-size:12px;margin:12px 0 0;line-height:1.3}
#inicio .hf48-hero-mascot-img{position:relative;right:0;bottom:0;width:108%;max-width:none;max-height:302px;align-self:end}
#inicio #atalhos{grid-column:1/-1;min-width:0}
#atalhos .feature{min-height:188px;padding-block:20px}
#atalhos .feature p{margin:8px 0 17px}
#atalhos .content{min-width:0}
#novidades .hf6514-banner-shell{max-width:1240px}
@media(min-width:851px) and (max-width:1150px){
 #inicio .hero-in{width:94%;column-gap:2.2%;padding-top:26px}
 #inicio .hf48-real-balloons{opacity:.34;width:5%}
 #inicio .hero-in>div:first-child{padding-left:0}
 #inicio .hf48-trust span{padding:6px 7px;font-size:11px}
 #inicio .hf48-mascot-hero{grid-template-columns:57% 43%}
 #inicio .hf48-hero-mascot-img{width:106%;align-self:center}
 #inicio .hf48-mascot-copy p{font-size:13px}
 #inicio .hf48-mascot-note{font-size:11px}
 #inicio .hf48-hero-benefit{font-size:11.5px}
}
@media(max-width:850px){
 #inicio .hero-in{width:calc(100% - 2 * clamp(14px,4vw,26px));grid-template-columns:1fr;gap:19px;padding-top:20px}
 #inicio .hero-in>div:first-child{padding:0}
 #inicio .hf48-real-balloons{display:none}
 #inicio h1{font-size:clamp(29px,6.8vw,40px);margin-bottom:10px}
 #inicio .hero-in>div:first-child p{font-size:14.5px;line-height:1.47}
 #inicio .hero-actions{margin-top:13px}
 #inicio .hero-actions a{min-height:43px;justify-content:center}
 #inicio .hf48-trust{margin-top:11px;gap:6px;justify-content:flex-start}
 #inicio .hf48-trust span{font-size:11px;padding:6px 8px}
 #inicio #atalhos{grid-row:2}
 #atalhos .feature{min-height:132px;padding-block:12px}
 #atalhos .feature p{margin:6px 0 10px;line-height:1.38}
 #inicio .hf48-mascot-hero{grid-row:3;margin:5px 0 8px;grid-template-columns:55% 45%}
 #inicio .hf48-mascot-copy{max-width:none}
 #inicio .hf48-hero-mascot-img{align-self:center;width:100%}
 #inicio .hf48-mascot-copy h2{font-size:24px}
 #inicio .hf48-mascot-hero::before{display:none}
 #inicio .hf48-mascot-copy p{max-width:390px}
}
@media(max-width:610px){
 #inicio .hf48-mascot-hero{display:block;position:relative;padding:0}
 #inicio .hf48-mascot-copy h2{font-size:22px}
 #inicio .hf48-hero-mascot-img{position:absolute;right:-6px;bottom:0;width:39%;max-height:185px}
 #inicio .hf48-hero-benefits{width:62%}
 #inicio .hf48-hero-benefit{padding:6px 8px;font-size:11.5px;gap:7px}
 #inicio .hf48-mascot-note{font-size:10.8px;margin-top:9px;padding:7px 6px}
 #inicio .hf48-mascot-copy p{font-size:14px}
 #inicio .hf48-trust span{font-size:10.8px}
 #atalhos .feature .content p{font-size:13.5px}
}
@media(max-width:365px){
 #atalhos .feature .content p{font-size:12.6px}
 #inicio .hf48-mascot-note{max-width:62%}
 #inicio h1{font-size:27px}
}
#corporativo-alphafest .corp-in>a{max-width:100%;text-align:center;white-space:normal}
#inicio .hf48-mascot-copy .hf48-hero-benefit{font-weight:690}
#inicio .hf48-mascot-copy .hf48-mascot-note{font-weight:740}
@media(min-width:851px) and (max-width:1070px){#af-v2 .header .top .afBrand{flex-basis:247px}#af-v2 form input::placeholder{font-size:12px}}
@media(min-width:851px){#inicio .hf48-mascot-copy .hf48-hero-benefit{letter-spacing:-.012em}}
@media(min-width:851px) and (max-width:1030px){
 #inicio .hf48-mascot-hero::before{font-size:14px;letter-spacing:4px;right:9%}
}

#atalhos a{font-family:AFInter,Inter,Arial,sans-serif;line-height:1.2;text-decoration:none}
#atalhos .action{width:fit-content}
</style>`;
