import {test} from 'node:test';
import assert from 'node:assert/strict';
import {currentPage,transform,pinterestVerify,notFoundRobots,localBusinessSchema} from './site.mjs';
import {siteHeader} from '../estudio-3d/navegacao.mjs';

test('seção ativa e localização das páginas da loja',()=>{
 for(const [path,href,title] of [
  ['/','/#inicio',''],['/criae/','/criae/',''],['/empresas/','/empresas/',''],
  ['/grafica-rapida/','/#servicos','Gráfica rápida'],['/dicas/artigo/','/#dicas-alphafest','Dicas'],
  ['/convites-papelaria/','/#servicos','Convites'],['/gravacao-laser/','/#servicos','Gravação a laser'],
  ['/novidades/pagina-3/','/#novidades-alphafest','Página 3'],['/privacidade/','/privacidade/','Privacidade']
 ]){
  const [active,name]=currentPage(path,200);
  assert.equal(active,href);
  assert.ok(name.includes(title));
  if(active)assert.ok(siteHeader(active).includes('href="'+href+'" aria-current="location"'));
 }
 assert.equal(currentPage('/inexistente/',404)[1],'Página não encontrada');
 assert.ok(!currentPage('/novidades/<x>/',200)[1].includes('<x>'));
});
test('preserva arquivos e redirecionamentos da loja',()=>{
 for(const response of [new Response('arquivo'),Response.redirect('https://alphafest.com.br/')]){
  assert.equal(transform(response,'/'),response);
 }
});

test('a busca do Estúdio volta à loja sem carregar um segundo cabeçalho',async()=>{
 const {default:editor}=await import('../estudio-3d/editor.mjs');
 const host='https://alphafest.com.br';
 const url=new URL(host+'/estudio-3d/buscar/');
 url.searchParams.set('busca','  balão & fita #  ');
 url.searchParams.set('url','https://example.net/');
 const response=await editor.fetch(new Request(url),{});
 assert.equal(response.status,302);
 const dest=new URL(response.headers.get('location'));
 assert.equal(dest.origin,host);
 assert.equal(dest.pathname,'/');
 assert.equal(dest.hash,'#produtos');
 assert.deepEqual([...dest.searchParams],[['busca','balão & fita #']]);
});

test('o menu tem seis entradas e mantém cada destino original uma vez',()=>{
 const header=siteHeader('/arquivos-digitais/');
 const menu=header.slice(header.indexOf('<nav'),header.indexOf('</nav>'));
 assert.equal(menu.match(/class="navItem"/g).length,6);
 assert.equal(menu.match(/aria-current="location"/g).length,1);
 assert.ok(menu.includes('href="/arquivos-digitais/" aria-current="location"'));
 assert.ok(menu.includes('class="group creative current"'));
 assert.ok(!header.includes('undefined'));
 assert.ok(!header.includes('<script'));
 assert.ok(header.includes('aria-controls="af-menu"'));
 assert.ok(header.includes('id="hf48-header-search-input" name="busca"'));
 const destinations=Array.from(menu.matchAll(/href="([^"]+)"/g),m=>m[1]);
 for(const href of ['/#inicio','/#categorias','/#produtos','/#servicos','/estudio-3d/',
  '/arquivos-digitais/','/#quem-somos','/#contato','/#galeria','/#depoimentos',
  '/#dicas-alphafest','/#novidades-alphafest','/empresas/','/criae/']){
  assert.equal(destinations.filter(url=>url===href).length,1,href);
 }
});

test('os quatro destaques são links diretos e usam as artes do site',async()=>{
 const {highlights}=await import('./destaques.mjs');
 const {creative}=await import('../estudio-3d/navegacao.mjs');
 assert.deepEqual(Array.from(highlights.matchAll(/href="([^"]+)"/g),m=>m[1]),creative.map(row=>row[2]));
 assert.equal(highlights.match(/src="\/assets\/img\/[a-f0-9]+\.webp"/g).length,3);
 assert.ok(!highlights.includes('<script'));
});

test('a fonte da abertura é local e pode ser armazenada em cache',async()=>{
 const {default:worker}=await import('./site.mjs');
 const url='https://alphafest.com.br/af-inter-latin-v2.woff2';
 const response=await worker.fetch(new Request(url),{});
 assert.equal(response.headers.get('content-type'),'font/woff2');
 assert.match(response.headers.get('cache-control'),/immutable/);
 assert.equal(Buffer.from(await response.arrayBuffer()).toString('ascii',0,4),'wOF2');
 assert.equal((await worker.fetch(new Request(url,{method:'HEAD'}),{})).body,null);
});

test('os destaques usam o coletor da home sem contar menu, robôs ou clique direito',async()=>{
 const {metricsScript}=await import('./site.mjs');
 const {runInNewContext}=await import('node:vm');
 const {readFile}=await import('node:fs/promises');
 const generator=await readFile(new URL('../../site_metrics_service.py',import.meta.url),'utf8');
 const marker='window.__alphafestMetricsReady=true;';
 for(const token of [marker,'const endpoint=','const clientId=','const CFG='])assert.ok(generator.includes(token));
 const script=metricsScript();
 let source='';
 const chunks=["(function(){const endpoint='/events', key='sb_publishable_demo';const CFG={key};const clientId='one';",
  marker.slice(0,12),marker.slice(12),'})();',''];
 chunks.forEach((text,i)=>script.text({text,lastInTextNode:i===chunks.length-1,
  remove(){},replace(code){source=code}}));
 const events=[], listeners={};
 runInNewContext(source,{
  window:{},document:{addEventListener(type,fn){listeners[type]=fn}},
  fetch(url,{body,keepalive,credentials,referrerPolicy}){
   events.push({url,body:JSON.parse(body),keepalive,credentials,referrerPolicy});
   return Promise.resolve();
  }
 });
 function fire(href,{type='click',button=0,trusted=true,inCard=true}={}){
  listeners[type]({type,button,isTrusted:trusted,target:{closest(selector){
   assert.equal(selector,'#atalhos a.feature');
   return inCard?{getAttribute(){return href}}:null;
  }}});
 }
 fire('/criae/',{inCard:false});
 fire('/criae/',{trusted:false});
 fire('/empresas/');
 fire('/criae/',{type:'auxclick',button:2});
 fire('/criae/');
 fire('/estudio-3d/',{type:'auxclick',button:1});
 fire('/arquivos-digitais/');
 assert.deepEqual(events,['criae','estudio-3d','arquivos-digitais'].map(code=>({
  url:'/events',keepalive:true,credentials:'omit',referrerPolicy:'no-referrer',
  body:{event_type:'home_highlight_click',event_context:code,page_path:'/',client_id:'one'}
 })));
});

test('meta tag de verificação do Pinterest presente uma única vez',()=>{
 assert.equal(pinterestVerify,'<meta name="p:domain_verify" content="6c632594e0b9edd8f2e7e44fe2ef4373"/>');
});

test('404 nao indexavel e dados locais da AlphaFest',()=>{
 assert.equal(notFoundRobots,'<meta name="robots" content="noindex,follow"/>');
 const schema=JSON.parse(localBusinessSchema.replace(/^<script[^>]*>/,'').replace(/<\/script>$/,''));
 assert.equal(schema['@type'],'LocalBusiness');
 assert.equal(schema.address.addressLocality,'Itatiba');
 assert.equal(schema.telephone,'+55 11 97294-9533');
 assert.equal(currentPage('/arquivos-digitais/',200)[1],'Arquivos digitais');
});
