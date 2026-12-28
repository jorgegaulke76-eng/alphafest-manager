// Only public HTML is transformed. The catalogue remains owned by alphafest-novo.
import {siteHeader,headerStyle} from '../estudio-3d/navegacao.mjs';

import {highlights, homeStyle} from './destaques.mjs';
import {fontResponse} from './inter.mjs';

const services={
 'baloes-personalizados':'Balões personalizados','grafica-rapida':'Gráfica rápida',
 'topos-de-bolo':'Topos de bolo','impressao-3d':'Impressão 3D','papel-de-arroz':'Papel de arroz'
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
 const html=new Response(response.body,{status:response.status,statusText:response.statusText,headers});
 const rewriter=new HTMLRewriter()
  .on('head',{element(e){e.append(headerStyle+style+extra+(home?homeStyle:''),{html:true})}})
  .on('body',{element(e){
   e.prepend(block,{html:true});
   e.append('<script>('+navigation.toString()+')()</script>',{html:true});
  }})
  .on('body > header:not(.corp-hero)',{element(e){e.remove()}})
  .on('nav.site-nav',{element(e){e.remove()}});
 if(home)rewriter.on('#inicio > .hero-in',{element(e){e.append(highlights,{html:true})}});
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
