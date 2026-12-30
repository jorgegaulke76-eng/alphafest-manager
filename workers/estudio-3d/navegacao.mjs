// Shared by the storefront, Estúdio and digital files. Native disclosures also
// work on account and checkout pages which deliberately disallow scripts.
export const PLANS='/estudio-3d/pagamentos/planos/';
export const ACCOUNT='/estudio-3d/conta/';
export const creative=[
 ['palette','CRIAÊ','/criae/'],
 ['box','Estúdio 3D','/estudio-3d/'],
 ['file-image','Arquivos Digitais','/arquivos-digitais/'],
 ['monitor','AlphaFest Digital','/alphafest-digital/']
];
const sections=[
 ['Início','/#inicio'],
 ['Produtos',[
  ['layout-grid','Categorias','/#categorias'],['gift','Todos os produtos','/#produtos'],
  ['badge-percent','Novidades e ofertas','/#novidades-alphafest'],['shopping-bag','Como encomendar','/como-encomendar/']
 ]],
 ['Serviços',[
  ['cake','Topos de bolo','/topos-de-bolo/'],['party-popper','Balões e decoração','/baloes-personalizados/'],
  ['image','Papel de arroz','/papel-de-arroz/'],['box','Impressão 3D','/impressao-3d/'],
  ['printer','Gráfica rápida','/grafica-rapida/'],['file-image','Convites & papelaria','/convites-papelaria/'],
  ['sparkles','Gravação a laser','/gravacao-laser/'],['monitor','AlphaFest Digital','/alphafest-digital/'],
  ['lightbulb','Guias e ferramentas','/guias-e-ferramentas/'],
  ['grid-2x2','Todos os serviços','/#servicos']
 ]],
 ['Crie com a gente',creative],
 ['Para empresas','/empresas/'],
 ['A AlphaFest',[
  ['heart','Quem somos','/#quem-somos'],['images','Galeria','/#galeria'],
  ['messages-square','Depoimentos','/#depoimentos'],['lightbulb','Dicas e inspirações','/#dicas-alphafest'],
  ['map-pin','Contato','/#contato'],['shield-check','Privacidade','/privacidade/']
 ]]
];
// Lucide icons, see the accompanying license.
const paths={
 'monitor':'<rect width="20" height="14" x="2" y="3" rx="2" /><line x1="8" x2="16" y1="21" y2="21" /><line x1="12" x2="12" y1="17" y2="21" />',
 'palette':'<path d="M12 22a1 1 0 0 1 0-20 10 9 0 0 1 10 9 5 5 0 0 1-5 5h-2.25a1.75 1.75 0 0 0-1.4 2.8l.3.4a1.75 1.75 0 0 1-1.4 2.8z" /><circle cx="13.5" cy="6.5" r=".5" fill="currentColor" /><circle cx="17.5" cy="10.5" r=".5" fill="currentColor" /><circle cx="6.5" cy="12.5" r=".5" fill="currentColor" /><circle cx="8.5" cy="7.5" r=".5" fill="currentColor" />',
 'box':'<path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z" /><path d="m3.3 7 8.7 5 8.7-5" /><path d="M12 22V12" />',
 'file-image':'<path d="M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z" /><path d="M14 2v5a1 1 0 0 0 1 1h5" /><circle cx="10" cy="12" r="2" /><path d="m20 17-1.296-1.296a2.41 2.41 0 0 0-3.408 0L9 22" />',
 'layout-grid':'<rect width="7" height="7" x="3" y="3" rx="1" /><rect width="7" height="7" x="14" y="3" rx="1" /><rect width="7" height="7" x="14" y="14" rx="1" /><rect width="7" height="7" x="3" y="14" rx="1" />',
 'gift':'<path d="M12 7v14" /><path d="M20 11v8a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-8" /><path d="M7.5 7a1 1 0 0 1 0-5A4.8 8 0 0 1 12 7a4.8 8 0 0 1 4.5-5 1 1 0 0 1 0 5" /><rect x="3" y="7" width="18" height="4" rx="1" />',
 'badge-percent':'<path d="M3.85 8.62a4 4 0 0 1 4.78-4.77 4 4 0 0 1 6.74 0 4 4 0 0 1 4.78 4.78 4 4 0 0 1 0 6.74 4 4 0 0 1-4.77 4.78 4 4 0 0 1-6.75 0 4 4 0 0 1-4.78-4.77 4 4 0 0 1 0-6.76" /><path d="m15 9-6 6" /><path d="M9 9h.01" /><path d="M15 15h.01" />',
 'shopping-bag':'<path d="M16 10a4 4 0 0 1-8 0" /><path d="M3.103 6.034h17.794" /><path d="M3.4 5.467a2 2 0 0 0-.4 1.2V20a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6.667a2 2 0 0 0-.4-1.2l-2-2.667A2 2 0 0 0 17 2H7a2 2 0 0 0-1.6.8z" />',
 'cake':'<path d="M20 21v-8a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8" /><path d="M4 16s.5-1 2-1 2.5 2 4 2 2.5-2 4-2 2.5 2 4 2 2-1 2-1" /><path d="M2 21h20" /><path d="M7 8v3" /><path d="M12 8v3" /><path d="M17 8v3" /><path d="M7 4h.01" /><path d="M12 4h.01" /><path d="M17 4h.01" />',
 'party-popper':'<path d="M10 2.015a3 3 0 0 1 .836 3.216" /><path d="M14.53 8.849c0-.798.37-1.596 1.755-1.596 1.126 0 1.855-.515 1.855-1.684C18.153 2.948 20.6 2 22 2" /><path d="M15 2h.01" /><path d="M21 16h.01" /><path d="M22 11.764a3 3 0 0 0-4.246.247" /><path d="M22 7h.01" /><path d="M3.828 15.828 8.13 20.13" /><path d="m5.46 11.462 7.001 7" /><path d="M6 3h.01" /><path d="M6.591 8.465a1 1 0 0 1 1.585-.249l7.595 7.454a1 1 0 0 1-.341 1.646l-12.134 4.68A1 1 0 0 1 2 20.713L6.54 8.579z" />',
 'image':'<rect width="18" height="18" x="3" y="3" rx="2" ry="2" /><circle cx="9" cy="9" r="2" /><path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21" />',
 'printer':'<path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2" /><path d="M6 9V3a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v6" /><rect x="6" y="14" width="12" height="8" rx="1" />',
 'grid-2x2':'<path d="M12 3v18" /><path d="M3 12h18" /><rect x="3" y="3" width="18" height="18" rx="2" />',
 'heart':'<path d="M2 9.5a5.5 5.5 0 0 1 9.591-3.676.56.56 0 0 0 .818 0A5.49 5.49 0 0 1 22 9.5c0 2.29-1.5 4-3 5.5l-5.492 5.313a2 2 0 0 1-3 .019L5 15c-1.5-1.5-3-3.2-3-5.5" />',
 'images':'<path d="m22 11-1.296-1.296a2.4 2.4 0 0 0-3.408 0L11 16" /><path d="M4 8a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2" /><circle cx="13" cy="7" r="1" fill="currentColor" /><rect x="8" y="2" width="14" height="14" rx="2" />',
 'messages-square':'<path d="M16 10a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202A.71.71 0 0 1 2 14.286V4a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z" /><path d="M20 9a2 2 0 0 1 2 2v10.286a.71.71 0 0 1-1.212.502l-2.202-2.202A2 2 0 0 0 17.172 19H10a2 2 0 0 1-2-2v-1" />',
 'lightbulb':'<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5" /><path d="M9 18h6" /><path d="M10 22h4" />',
 'map-pin':'<path d="M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0" /><circle cx="12" cy="10" r="3" />',
 'shield-check':'<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z" /><path d="m9 12 2 2 4-4" />',
 'sparkles':'<path d="M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594z" /><path d="M20 2v4" /><path d="M22 4h-4" /><circle cx="4" cy="20" r="2" />',
 'chevron-down':'<path d="m6 9 6 6 6-6" />',
 'menu':'<path d="M4 5h16" /><path d="M4 12h16" /><path d="M4 19h16" />',
 'search':'<path d="m21 21-4.34-4.34" /><circle cx="11" cy="11" r="8" />',
 'arrow-right':'<path d="M5 12h14" /><path d="m12 5 7 7-7 7" />',
 'x':'<path d="M18 6 6 18" /><path d="m6 6 12 12" />'
};
function icon(name){
 return '<svg aria-hidden="true" focusable="false" class="lucide-'+name+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'+paths[name]+'</svg>';
}
export function siteHeader(current='/estudio-3d/',home=false){
 const active=url=>url===current?' aria-current="location"':'';
 const menu=sections.map(([title,items])=>{
  if(typeof items==='string')return '<a class="navItem" href="'+items+'"'+active(items)+'>'+title+'</a>';
  const currentGroup=items.some(item=>item[2]===current);
  const links=items.map(([glyph,text,url])=>'<a href="'+url+'"'+active(url)+'>'+icon(glyph)+text+'</a>').join('');
  return '<details name="af-sections" class="group'+(items===creative?' creative':'')+(currentGroup?' current':'')+'">'+
   '<summary class="navItem">'+(items===creative?icon('sparkles'):'')+title+icon('chevron-down')+'</summary>'+
   '<div class="drop">'+links+'</div></details>';
 }).join('');
 return `<div class="af-top" id="af-v2" role="banner">
 <div class="afShell">
  <input id="af-menu-toggle" type="checkbox" aria-controls="af-menu" aria-label="Menu principal">
  <div class="top w">
   <label id="af-hamb" for="af-menu-toggle" aria-hidden="true">${icon('menu')}${icon('x')}</label>
   <a class="afBrand" href="/#inicio" aria-label="AlphaFest, página inicial"><img src="/assets/img/96ca9a5f43a7aa0b57b8f805.jpg" alt="AlphaFest Personalizados e Balões" width="520" height="150"></a>
   <form role="search" id="hf48-header-search" action="${home?'/':'/estudio-3d/buscar/'}" method="get">${icon('search')}<input type="search" id="hf48-header-search-input" name="busca" maxlength="120" placeholder="O que você procura?" aria-label="Buscar produtos no site" required><button type="submit">Buscar</button></form>
   <a class="whats" href="https://wa.me/5511972949533?text=Ol%C3%A1%21%20Vim%20pelo%20site%20da%20AlphaFest%20e%20gostaria%20de%20fazer%20um%20or%C3%A7amento." aria-label="Falar no WhatsApp" target="_blank" rel="noopener noreferrer"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.5 3.5A11.8 11.8 0 0 0 12.08 0C5.54 0 .23 5.3.23 11.84c0 2.09.55 4.13 1.6 5.92L.13 24l6.4-1.68a11.84 11.84 0 0 0 5.54 1.41h.01c6.53 0 11.85-5.31 11.85-11.85 0-3.17-1.22-6.15-3.43-8.38Zm-8.42 18.23h-.01a9.83 9.83 0 0 1-5.02-1.38l-.36-.22-3.8 1 1.01-3.7-.24-.38a9.82 9.82 0 0 1-1.5-5.21c0-5.43 4.42-9.84 9.86-9.84a9.78 9.78 0 0 1 6.96 2.89 9.78 9.78 0 0 1 2.88 6.97c0 5.43-4.42 9.86-9.78 9.87Zm5.4-7.38c-.3-.15-1.76-.87-2.03-.97-.27-.1-.47-.15-.67.15-.2.3-.77.97-.94 1.17-.17.2-.35.22-.65.07-.3-.15-1.25-.46-2.38-1.47a8.92 8.92 0 0 1-1.65-2.05c-.17-.3-.02-.46.13-.61.13-.13.3-.35.44-.52.15-.17.2-.3.3-.5.1-.2.05-.37-.02-.52-.08-.15-.67-1.61-.91-2.21-.24-.58-.49-.5-.67-.51h-.57c-.2 0-.52.08-.79.37-.27.3-1.04 1.02-1.04 2.48 0 1.46 1.07 2.87 1.21 3.07.15.2 2.1 3.2 5.08 4.49.71.3 1.26.49 1.69.63.71.23 1.36.2 1.87.12.57-.09 1.76-.72 2.01-1.41.25-.7.25-1.3.17-1.42-.07-.13-.27-.2-.57-.35Z"></path></svg><span>Falar no WhatsApp</span></a>
  </div>
  <label for="af-menu-toggle" class="af-dismiss" aria-hidden="true"></label>
  <nav id="af-menu" aria-label="Navegação principal"><div class="w bar">${menu}</div></nav>
 </div>
</div>`;
}
export const header=siteHeader();

const studio=[['Editor 3D','/estudio-3d/'],['Planos',PLANS],['Minha conta',ACCOUNT],['Ajuda','/estudio-3d/central/ajuda/']];
export function studioHeader(current){
 return header+'<nav class="af-local" aria-label="Estúdio 3D">'+studio.map(([name,path])=>
   '<a href="'+path+'"'+(name===current?' aria-current="page"':'')+'>'+name+'</a>').join('')+'</nav>';
}

// The plan code only controls presentation. The checkout still requires a separate POST.
const labels={project:'Projeto avulso',weekly:'Semanal',monthly:'Mensal',annual:'Anual'};
export function selection(req){
 const plan=new URL(req.url).searchParams.get('plano');
 return Object.hasOwn(labels,plan)?{plan,label:labels[plan],query:'?plano='+plan}:null;
}
export function afterLogin(req,fallback){
 const chosen=selection(req);
 return chosen?PLANS+chosen.query+'#'+chosen.plan:fallback;
}


export const headerStyle=`<style>
#af-v2{--ink:#102c52;--link:#0068c2;--rule:#deecfa;--pad:clamp(24px,5vw,88px);--whats:#0aaf58;color:var(--ink);font:16px Inter,Arial,sans-serif;}
#af-v2 *{box-sizing:border-box}
#af-v2 form,#af-v2 button{margin:0}
#af-v2 img,#af-v2 svg{display:block}
#af-v2 img{max-width:100%}
#af-v2 a{color:inherit;text-decoration:none}
#af-v2 button,#af-v2 input{font:inherit;color:inherit;border:0;padding:0;background:transparent}
#af-v2 button{cursor:pointer}
#af-v2 a,#af-v2 button,#af-v2 input{-webkit-tap-highlight-color:transparent}
#af-v2 svg{flex-shrink:0;width:1.2em;height:1.2em}
#af-v2 :focus-visible{outline:3px solid #003582;outline-offset:4px}
#af-v2 #af-hamb{display:none!important}
#af-v2 .w{width:min(1240px,100% - 2 * var(--pad));margin:0 auto}
#af-v2 .afShell{position:sticky;z-index:20;top:0;background:linear-gradient(99deg,#0876d5 0%,#048edc 52%,#09abdc 100%);color:#fff;box-shadow:0 5px 16px #00539d1a}
#af-v2 .top,#af-v2 .bar,#af-v2 .navItem,#af-v2 form,#af-v2 .whats,#af-v2 .drop a{display:flex;align-items:center}
#af-v2 .top{height:96px;justify-content:space-between;gap:clamp(24px,5vw,96px)}
#af-v2 .afBrand{flex:0 1 309px}
#af-v2 .afBrand img{width:100%;height:auto}
#af-v2 form{height:46px;border-radius:14px;flex:1 1 460px;max-width:530px;min-width:210px;background:white;box-shadow:0 4px 15px #00589c29;padding:4px 4px 4px 16px;gap:11px}
#af-v2 form:focus-within{box-shadow:0 0 0 3px #ffdc38}
#af-v2 form svg{color:#4982ac;width:19px}
#af-v2 form input{flex:1;min-width:0;outline:none!important;font-size:14px;color:#172e50;height:100%}
#af-v2 form input::placeholder{color:#506883}
#af-v2 form button{font-size:14px;padding:0 20px;border-radius:11px;color:white;background:#076ac7;font-weight:750;height:100%}
#af-v2 form button:hover{background:#00569f}
#af-v2 .whats{height:46px;flex:none;justify-content:center;gap:10px;font-size:15px;letter-spacing:-.25px;font-weight:800;padding:0 20px;border-radius:14px;background:#13ba60;box-shadow:0 4px 13px #0475533d;text-shadow:0 1px 2px #006b33a6}
#af-v2 .whats svg{fill:currentColor;width:21px;height:21px}
#af-v2 .whats:hover{background:#078645}
#af-v2 #af-menu{border-top:1px solid #ffffff38;background:#0065bc2b}
#af-v2 .bar{gap:clamp(12px,3vw,58px);justify-content:center}
#af-v2 .group{position:relative}
#af-v2 .navItem{position:relative;justify-content:center;gap:7px;height:46px;font-size:15px;font-weight:700;padding:0 14px;text-shadow:0 1px 1px #0061a491;white-space:nowrap}
#af-v2 .navItem::after{content:"";position:absolute;inset:auto 9px 0;height:4px;border-radius:2px 2px 0 0}
#af-v2 .navItem[aria-current],#af-v2 .group.current .navItem,#af-v2 .navItem:hover{background:#ffffff14}
#af-v2 .navItem[aria-current]::after,#af-v2 .group.current .navItem::after{background:#ffdc32}
#af-v2 .navItem .lucide-chevron-down{width:15px;stroke-width:2.8}
#af-v2 .navItem .lucide-sparkles{width:18px;color:#ffea67;fill:#ffdf46}
#af-v2 .drop{position:absolute;top:calc(100% + 7px);left:50%;transform:translateX(-50%);padding:8px;background:#fff;color:var(--ink);border-radius:17px;border:1px solid var(--rule);box-shadow:0 16px 39px #143c6c2b,0 4px 10px #143c6c0d;min-width:224px}
#af-v2 .drop a{white-space:nowrap;gap:12px;font-weight:630;font-size:14px;padding:13px 15px;border-radius:10px}
#af-v2 .drop a svg{color:#0a76cf;width:20px;height:20px}
#af-v2 .drop a[aria-current],#af-v2 .drop a:hover{background:#eaf6ff;color:#0058ac}
#af-v2 .creative .drop a:first-child svg{color:#be2073}
#af-v2 .creative .drop a:last-child svg{color:#b85c04}
@media(max-width:1150px){
 #af-v2{--pad:3vw}
 #af-v2 .bar{gap:1.5vw}
 #af-v2 .top{gap:5vw}
 #af-v2 .navItem{padding:0 1vw;font-size:14px}
}
@media(max-width:970px) and (min-width:851px){
 #af-v2 .top{gap:3vw;height:86px}
 #af-v2 .navItem{font-size:13px}
 #af-v2 .bar{gap:1vw}
}
@media(max-width:850px){
 #af-v2{--pad:clamp(14px,4vw,26px)}
 #af-v2 .top{height:auto;display:grid;grid-template-columns:44px auto 44px;gap:6px 10px;align-items:center;justify-content:stretch;padding:5px 0 10px}
 #af-v2 .afBrand{justify-self:center;width:min(60vw,217px)}
 #af-v2 .whats,#af-v2 #af-hamb{width:44px;height:44px;padding:0}
 #af-v2 .whats svg{width:24px;height:24px}
 #af-v2 .whats span{display:none}
 #af-v2 #af-hamb{display:grid!important;place-items:center;border-radius:12px;background:#0060ad4a}
 #af-v2 #af-hamb svg{width:26px;height:26px}
 #af-v2 form{grid-area:2/1/3/4;height:41px;max-width:none;border-radius:12px;gap:7px;padding:3px 3px 3px 12px}
 #af-v2 form input{font-size:16px}
 #af-v2 form input::placeholder{font-size:13px}
 #af-v2 form button{font-size:14px;padding:0 17px;border-radius:10px}
 #af-v2 #af-menu{position:absolute;top:100%;background:#fff;color:var(--ink);border:0;box-shadow:0 18px 24px #0f29542b;width:100%;max-height:calc(100dvh - 127px);overflow-y:auto;display:none;border-radius:0 0 20px 20px;overscroll-behavior:contain}
 #af-v2 .bar{display:block;padding:8px 0 12px}
 #af-v2 .bar>*{border-bottom:1px solid #e4f1fb}
 #af-v2 .navItem{width:100%;justify-content:flex-start;text-shadow:none;font-size:16px;height:49px;padding:0 13px;gap:9px}
 #af-v2 .navItem .lucide-chevron-down{margin-left:auto;width:18px}
 #af-v2 .navItem .lucide-sparkles{color:#cd6e00;fill:#ffd550}
 #af-v2 .navItem[aria-current],#af-v2 .group.current .navItem{background:#edf7ff;color:#085aab;border-radius:9px}
 #af-v2 .navItem::after{inset:10px auto 10px 0;width:4px;height:auto;border-radius:3px}
 #af-v2 .drop{position:static;transform:none;box-shadow:none;border:none;width:100%;padding:2px 4px 6px 11px}
 #af-v2 .drop a{padding:13px;font-size:15px}
}
@media(max-width:365px){
 #af-v2 .afBrand{width:100%}
 #af-v2 form input::placeholder{font-size:11px}
}
@media(prefers-reduced-motion:reduce){#af-v2 *{transition:none!important}}
@media(max-width:365px){#af-v2 form input::placeholder{font-size:13px}}
@media(max-width:610px){
 #af-v2 .afBrand{max-width:197px}
 #af-v2 .top{gap:4px 10px;padding:3px 0 9px}
}
#af-v2{position:sticky;top:0;z-index:35;letter-spacing:normal;text-align:left;border:0;padding:0;margin:0;max-width:none;width:100%}
#af-v2 :where(a,summary){text-transform:none;cursor:pointer}
#af-v2 .afShell{position:relative;z-index:auto}
#af-v2 .afBrand{padding:0;min-width:0;border:0;background:none}
#af-v2 .afBrand img{width:100%;max-height:90px;object-fit:contain;border:0}
#af-v2 .top form{margin:0;border:0;flex-direction:row}
#af-v2 form input{border:0!important;box-shadow:none!important;padding:0!important;border-radius:0!important;width:auto;font-weight:400}
#af-v2 form button,#af-v2 .whats{margin:0;border:0;min-height:0;white-space:nowrap;text-align:center;width:auto}
#af-v2 .whats{color:white}
#af-v2 .group{border:0;margin:0;padding:0;box-shadow:none;background:none;border-radius:0;min-width:0}
#af-v2 .navItem{margin:0;border:none;border-radius:0;background:transparent;line-height:1.2;color:white;list-style:none;box-shadow:none}
#af-v2 summary::-webkit-details-marker{display:none}
#af-v2 .group[open] summary .lucide-chevron-down{transform:rotate(180deg)}
#af-v2 .drop{z-index:5;max-height:calc(100dvh - 162px);overflow:auto;text-align:left}
#af-v2 .drop a{background:none;border:none;box-shadow:none;line-height:1.2;color:var(--ink)}
#af-v2 .drop a[aria-current],#af-v2 .drop a:hover{background:#eaf6ff;color:#0058ac}
#af-v2 .bar>a[aria-current],#af-v2 .current summary,#af-v2 .group[open] summary,#af-v2 .navItem:hover{background:#ffffff16}
#af-v2 :focus-visible,.af-local a:focus-visible{outline:3px solid #ffdc54;outline-offset:-3px}
#af-v2 .drop a:focus-visible{outline-color:#0074cc}
#af-menu-toggle,#af-v2 .af-dismiss{display:none}
@media(min-width:851px){
 #af-v2 .group[open] summary::before{content:"";position:fixed;inset:143px 0 0;cursor:default;z-index:2}
}
@media(min-width:851px) and (max-width:1070px){
 #af-v2 .top .afBrand{flex-basis:247px}
 #af-v2 form input::placeholder{font-size:12px}
}
@media(max-width:850px){
 #af-v2 #af-menu-toggle{display:block;position:absolute;top:12px;left:var(--pad);width:1px;height:1px;margin:0;opacity:0}
 #af-menu-toggle:focus-visible~.top #af-hamb{outline:3px solid #ffdc54}
 #af-v2 #af-hamb{padding:0;margin:0;cursor:pointer}
 #af-v2 #af-menu-toggle:checked~.top .lucide-menu,#af-v2 #af-menu-toggle:not(:checked)~.top .lucide-x{display:none}
 #af-v2 #af-menu-toggle:checked~#af-menu{display:block}
 #af-v2 #af-menu-toggle:checked~.af-dismiss{display:block;position:absolute;height:100dvh;top:100%;inset-inline:0;background:#0c32592a;cursor:pointer}
 #af-v2 #af-menu{z-index:4;margin:0;left:0}
 #af-v2 .bar .navItem{color:var(--ink);text-align:left;border-bottom:1px solid #e4f1fb}
 #af-v2 .bar>a[aria-current],#af-v2 .current summary,#af-v2 .group[open] summary{background:#edf7ff;color:#085aab}
 #af-v2 .drop{max-height:none;overflow:visible}
 #af-v2 .whats{width:44px}
 #af-v2 .top form{display:flex}
}
.af-local,.af-local *{box-sizing:border-box}
.af-local{display:flex;align-items:center;max-width:1140px;gap:5px;border-bottom:1px solid #d2e6f9;padding:13px 16px;margin:0 auto}
.af-local a{display:flex;align-items:center;justify-content:center;white-space:nowrap;color:#345879;text-decoration:none;cursor:pointer;font:800 14px/1.2 Inter,Arial,Helvetica,sans-serif;padding:10px 14px;border-radius:7px}
.af-local a[aria-current],.af-local a:hover{background:#e4f2ff;color:#0061ae}
@media(max-width:620px){.af-local{gap:0;padding:9px 6px;justify-content:space-evenly;flex-wrap:wrap}.af-local a{font-size:12px;padding:10px 7px}}
#af-v2 #af-menu{margin:0;padding:0;gap:0;max-width:none}
@media(min-width:851px){#af-v2 #af-menu{display:block}}
@media(max-width:440px){#af-v2 form input::placeholder{font-size:12px}}

</style>`;
