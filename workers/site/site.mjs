// Only public HTML is transformed. The catalogue remains owned by alphafest-novo.
import {siteHeader,headerStyle} from '../estudio-3d/navegacao.mjs';

import {highlights, homeStyle} from './destaques.mjs';
import {fontResponse} from './inter.mjs';

// Verificação de domínio do Pinterest (reivindicação de alphafest.com.br).
export const notFoundRobots='<meta name="robots" content="noindex,follow"/>';
export const localBusinessSchema='<script type="application/ld+json">'+JSON.stringify({
 '@context':'https://schema.org','@type':'LocalBusiness',name:'AlphaFest Personalizados e Balões',
 url:'https://alphafest.com.br/',telephone:'+55 11 97294-9533',
 address:{'@type':'PostalAddress',streetAddress:'Av. Manoel Virgínio de Almeida, 442',
  addressLocality:'Itatiba',addressRegion:'SP',postalCode:'13251-530',addressCountry:'BR'},
 areaServed:'Itatiba e região',
 description:'Personalizados para festas, balões, brindes, convites e papelaria, impressão 3D e gravação a laser em Itatiba-SP.'
})+'</script>';
export const pinterestVerify='<meta name="p:domain_verify" content="6c632594e0b9edd8f2e7e44fe2ef4373"/>';
const services={
 'baloes-personalizados':'Balões personalizados','grafica-rapida':'Gráfica rápida',
 'topos-de-bolo':'Topos de bolo','impressao-3d':'Impressão 3D','papel-de-arroz':'Papel de arroz',
 'convites-papelaria':'Convites & papelaria','gravacao-laser':'Gravação a laser',
 'alphafest-digital':'AlphaFest Digital','guias-e-ferramentas':'Guias e ferramentas'
};
export function currentPage(path,status){
 const [section,part]=path.split('/').filter(Boolean);
 if(status===404||section==='404')return ['','Página não encontrada'];
 if(!section||section==='index.html')return ['/#inicio',''];
 if(Object.hasOwn(services,section))return ['/#servicos',services[section]];
 if(section==='empresas'||section==='criae')return ['/'+section+'/',''];
 if(section==='dicas')return ['/#dicas-alphafest','Dicas &amp; Inspirações','/dicas/'];
 if(section==='novidades'){
  const page=/^pagina-([0-9]+)$/.exec(part||'');
  return ['/#novidades-alphafest','Novidades &amp; Ofertas'+(page?' · Página '+page[1]:''),'/novidades/'];
 }
 if(section==='arquivos-digitais')return ['/arquivos-digitais/','Arquivos digitais'];
 if(section==='como-encomendar')return ['/como-encomendar/','Como encomendar'];
 if(section==='privacidade')return ['/privacidade/','Política de Privacidade'];
 if(section==='offline')return ['','Sem conexão'];
 return ['',''];
}
const style=`<style>
.af-page{display:flex;align-items:center;gap:10px;max-width:1180px;margin:auto;padding:18px 22px 0;font:14px/1.45 Inter,Arial,Helvetica,sans-serif;color:#41607e;text-align:left}
.af-page a,.af-page [aria-current]{background:none;padding:0;color:#075fa9;text-decoration:none}
.af-page a:hover{text-decoration:underline}
.af-page [aria-current]{font-weight:750}
.af-page span[aria-hidden]{color:#7292b1}
#produtos .taxonomy-nav{grid-template-columns:minmax(0,1fr)}
#produtos .taxonomy-nav>*{min-width:0}
#produtos .subfilter[hidden]{display:none}
#produtos .subfilters{flex-wrap:wrap}
#produtos .subfilter{max-width:100%;white-space:normal;overflow-wrap:anywhere}
#servicos .service-card:has(a[data-af-service]){position:relative}
#servicos a[data-af-service]::after{content:"";position:absolute;inset:0;z-index:1;border-radius:18px}
#servicos a[data-af-service]:focus-visible::after{outline:3px solid #075a9c}
html{scroll-padding-top:0}
:where(main,section,article,div)[id]{scroll-margin-top:176px!important}
@media(max-width:900px){:where(main,section,article,div)[id]{scroll-margin-top:145px!important}}
@media(max-width:620px){:where(main,section,article,div)[id]{scroll-margin-top:120px!important}.af-page{padding:15px 16px 0;font-size:13px}}
</style>`;
function trail(current,name,index){
 if(!name)return '';
 const parent=current==='/#servicos'?'<a href="/#servicos">Serviços</a><span aria-hidden="true">›</span>':'';
 const title=index?'<a href="'+index+'" aria-current="location">'+name+'</a>':'<span aria-current="page">'+name+'</span>';
 return '<div class="af-page" role="navigation" aria-label="Localização"><a href="/">Início</a><span aria-hidden="true">›</span>'+parent+title+'</div>';
}
// O catálogo publicado pelo Manager já inicializa o identificador e o transporte
// de métricas. Reutilize a mesma configuração pública apenas na página inicial.
function trackHighlights(endpoint,key,clientId){
 const links=new Map([['/criae/','criae'],['/estudio-3d/','estudio-3d'],['/arquivos-digitais/','arquivos-digitais']]);
 const headers={apikey:key,'Content-Type':'application/json',Prefer:'return=minimal'};
 if(!key.startsWith('sb_publishable_'))headers.Authorization='Bearer '+key;
 function record(event){
  if(!event.isTrusted||event.button!==(event.type==='auxclick'?1:0))return;
  const anchor=event.target.closest?.('#atalhos a.feature');
  const code=anchor&&links.get(anchor.getAttribute('href'));
  if(!code)return;
  const body=JSON.stringify({event_type:'home_highlight_click',event_context:code,
   page_path:'/',client_id:String(clientId||'').slice(0,100)});
  try{fetch(endpoint,{method:'POST',headers,body,keepalive:true,credentials:'omit',
   referrerPolicy:'no-referrer'}).catch(()=>{})}catch{}
 }
 for(const type of ['click','auxclick'])document.addEventListener(type,record,true);
}

// O HTMLRewriter pode dividir o marcador em vários blocos. Só o script de
// métricas é acumulado, sem copiar chaves para o Worker ou para novas variáveis globais.
export function metricsScript(){
 const marker='window.__alphafestMetricsReady=true;';
 let source='';
 return {text(chunk){
  source+=chunk.text;
  if(!chunk.lastInTextNode){chunk.remove();return}
  if(source.includes('const endpoint=')&&source.includes('const clientId=')&&source.includes('const CFG=')&&
     !source.includes('home_highlight_click')){
   source=source.replace(marker,()=>marker+'\n('+trackHighlights.toString()+')(endpoint,CFG.key,clientId);');
  }
  chunk.replace(source,{html:true});
  source='';
 }};
}

// Convites & papelaria e Gravação a laser ganharam páginas próprias e o
// link já vem no HTML da home. Personalizados continua no catálogo filtrado;
// a injeção abaixo é só reserva para HTML publicado sem o link estático.
const catalogueLinks=new Map([
 ['Personalizados para festas',['personalizados','Ver personalizados para festas']]
]);
function catalogueServices(rewriter){
 let title='',hasLink=false;
 const subs=new Set();
 rewriter
  .on('#servicos article.service-card',{element(e){
   title='';hasLink=false;
   e.onEndTag(end=>{
    const service=catalogueLinks.get(title.trim().replaceAll('&amp;','&'));
    if(!service||hasLink)return;
    const [slug,label]=service;
    end.before('<a class="service-action" href="/?servico='+slug+'#produtos" data-af-service="'+slug+'">'+label+'</a>',{html:true});
   });
  }})
  .on('#servicos article.service-card h3',{text(chunk){title+=chunk.text}})
  .on('#servicos article.service-card a',{element(){hasLink=true}})
  // A união das categorias reutiliza o filtro, a busca e a contagem da vitrine.
  .on('#taxonomy-cats .filters',{element(e){
   e.append('<button type="button" hidden style="display:none" class="filter" data-cat="convites-papelaria" data-label="Convites e papelaria">Convites e papelaria</button>',{html:true});
  }})
  .on('#subfilters .subfilter',{element(e){
   if(!['convite','papelaria'].includes(e.getAttribute('data-parent')))return;
   const slug=e.getAttribute('data-sub'), label=e.getAttribute('data-label');
   if(!slug||!/^[a-z0-9_-]+$/.test(slug)||!label||subs.has(slug))return;
   subs.add(slug);
   const safe=label.replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;');
   e.after('<button type="button" hidden class="subfilter" data-parent="convites-papelaria" data-sub="'+slug+'" data-label="'+safe+'"><span>'+safe+'</span></button>',{html:true});
  }})
  .on('.product-card[data-cats]',{element(e){
   const cats=e.getAttribute('data-cats');
   if(cats.split(/\s+/).some(cat=>cat==='convite'||cat==='papelaria'))e.setAttribute('data-cats',cats+' convites-papelaria ');
  }});
}

function navigation(){
 const nav=document.getElementById('af-v2');
 if(!nav)return;
 const toggle=nav.querySelector('#af-menu-toggle');
 const menu=nav.querySelector('#af-menu');
 function close(){
  for(const group of menu.querySelectorAll('details[open]'))group.open=false;
  toggle.checked=false;
 }
 document.addEventListener('click',e=>{
  if(!nav.contains(e.target)||e.target.closest('a'))close();
  else if(!menu.contains(e.target))for(const group of menu.querySelectorAll('details[open]'))group.open=false;
 });
 document.addEventListener('keydown',e=>{
  if(e.key!=='Escape')return;
  const group=menu.querySelector('details[open]');
  if(group){group.open=false;group.querySelector('summary').focus()}
  else if(toggle.checked){close();toggle.focus()}
 });
 const media=matchMedia('(max-width:850px)');
 media.addEventListener('change',close);
 if(!['/','/index.html'].includes(location.pathname))return;
 const links=[...menu.querySelectorAll('a[href^="/#"]')];
 const targets=links.map(a=>document.getElementById(a.hash.slice(1))).filter(Boolean);
 let scheduled=false,tracking=false;
 function activate(id){
  const selected=links.find(a=>a.hash==='#'+id)||links[0];
  for(const a of links){
   if(a===selected)a.setAttribute('aria-current','location');
   else a.removeAttribute('aria-current');
  }
  for(const group of menu.querySelectorAll('details'))group.classList.toggle('current',group.contains(selected));
 }
 function fromHash(){
  tracking=false;
  activate(location.hash.slice(1)||(new URLSearchParams(location.search).has('produto')?'produtos':'inicio'));
 }
 function follow(){
  scheduled=false;
  if(!tracking)return;
  let best='inicio',nearest=-Infinity;
  for(const el of targets){
   const box=el.getBoundingClientRect();
   if(box.height&&box.top<=nav.offsetHeight+55&&box.top>nearest){nearest=box.top;best=el.id}
  }
  activate(best);
 }
 const scroll=()=>{if(tracking&&!scheduled){scheduled=true;requestAnimationFrame(follow)}};
 for(const kind of ['wheel','touchstart','keydown','pointerdown'])window.addEventListener(kind,()=>{tracking=true},{passive:true});
 window.addEventListener('scroll',scroll,{passive:true});
 window.addEventListener('hashchange',fromHash);
 fromHash();
 const form=nav.querySelector('form');
 form.addEventListener('submit',()=>{close();tracking=false;activate('produtos')});
 const serviceLinks=[...document.querySelectorAll('#servicos a[data-af-service]')];
 function showService(link){
  const id=link.dataset.afService;
  const filter=[...document.querySelectorAll('#taxonomy-cats .filter')].find(el=>el.dataset.cat===id);
  const section=document.getElementById('produtos');
  if(!filter||!section)return false;
  for(const input of document.querySelectorAll('#search,#hf48-header-search-input'))input.value='';
  const hasItems=[...section.querySelectorAll('.product-card')].some(card=>card.dataset.cats?.split(/\s+/).includes(id));
  (hasItems?filter:document.querySelector('.filter[data-cat="todos"]'))?.click();
  tracking=false;
  activate('produtos');
  section.setAttribute('tabindex','-1');
  section.focus({preventScroll:true});
  section.scrollIntoView({block:'start'});
  return true;
 }
 for(const link of serviceLinks)link.addEventListener('click',event=>{
  if(event.button||event.ctrlKey||event.metaKey||event.shiftKey||event.altKey||event.defaultPrevented)return;
  if(showService(link)){
   event.preventDefault();
   if(location.hash!=='#produtos')history.pushState(null,'','#produtos');
  }
 });
 const requested=serviceLinks.find(link=>link.dataset.afService===new URLSearchParams(location.search).get('servico'));
 if(requested){
  history.replaceState(null,'','/#produtos');
  window.addEventListener('DOMContentLoaded',()=>showService(requested),{once:true});
  return;
 }
 const term=(new URLSearchParams(location.search).get('busca')||'').trim().slice(0,120);
 if(term){
  history.replaceState(null,'','/#produtos');
  window.addEventListener('DOMContentLoaded',()=>{
   const field=form.querySelector('input[name=busca]');
   if(field){field.value=term;form.requestSubmit()}
  },{once:true});
 }
}
export function transform(response,path){
 if(!response.headers.get('content-type')?.includes('text/html')||![200,404].includes(response.status))return response;
 const [current,name,index]=currentPage(path,response.status);
 const special=response.status===404||path==='/404'||path==='/offline';
 const home=current==='/#inicio';
 const active=current==='/#servicos'?'/'+path.split('/')[1]+'/':current;
 const block=siteHeader(active,home)+trail(current,name,index);
 const extra=special?'<style>body{display:block!important;padding:0!important;margin:0!important;max-width:none!important}body>main{margin:48px auto}body>h1,body>p{margin:24px auto;max-width:680px;padding:0 20px}</style>':'';
 const headers=new Headers(response.headers);
 for(const h of ['etag','content-length','last-modified','content-md5'])headers.delete(h);
 headers.set('X-AlphaFest-Menu','site-v2');
 if(response.status===404)headers.set('X-Robots-Tag','noindex, follow');
 const html=new Response(response.body,{status:response.status,statusText:response.statusText,headers});
 const rewriter=new HTMLRewriter()
  .on('head',{element(e){e.append(pinterestVerify+(response.status===404?notFoundRobots:'')+(home?localBusinessSchema:'')+headerStyle+style+extra+(home?homeStyle:''),{html:true})}})
  .on('body',{element(e){
   e.prepend(block,{html:true});
   e.append('<script>('+navigation.toString()+')()</script>',{html:true});
  }})
  .on('body > header:not(.corp-hero)',{element(e){e.remove()}})
  .on('nav.site-nav',{element(e){e.remove()}});
 if(home){
  rewriter.on('#inicio > .hero-in',{element(e){e.append(highlights,{html:true})}})
   .on('script#alphafest-site-metrics',metricsScript());
  catalogueServices(rewriter);
 }
 return rewriter.transform(html);
}
export default {async fetch(req,env){
 const path=new URL(req.url).pathname;
 if(path==='/af-inter-latin-v2.woff2'&&['GET','HEAD'].includes(req.method))return fontResponse(req.method==='HEAD');
 if(req.method!=='GET'||path.startsWith('/assets/')||path.startsWith('/estudio-3d/')||
    /\.[a-z0-9]+$/i.test(path)&&!path.endsWith('.html'))return env.MAIN_SITE.fetch(req);
 const headers=new Headers(req.headers);
 for(const key of ['If-None-Match','If-Modified-Since'])headers.delete(key);
 const response=await env.MAIN_SITE.fetch(new Request(req,{headers}));
 return transform(response,path);
}};
