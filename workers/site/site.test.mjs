import {test} from 'node:test';
import assert from 'node:assert/strict';
import {currentPage,transform} from './site.mjs';
import {siteHeader} from '../estudio-3d/navegacao.mjs';

test('seção ativa e localização das páginas da loja',()=>{
 for(const [path,href,title] of [
  ['/','/#inicio',''],['/criae/','/criae/',''],['/empresas/','/empresas/',''],
  ['/grafica-rapida/','/#servicos','Gráfica rápida'],['/dicas/artigo/','/#dicas-alphafest','Dicas'],
  ['/novidades/pagina-3/','/#novidades-alphafest','Página 3'],['/privacidade/','','Privacidade']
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
