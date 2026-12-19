import assert from 'node:assert/strict';
import {readFile,writeFile,mkdtemp,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {studioModelWorker} from '../ejetor.mjs';
import {heart,silicone} from '../silicone.mjs';

// Teste opcional com os dois ativos originais e confiáveis do próprio Estúdio.
// O bootstrap do pacote do navegador precisa do carregador de módulos do Node.
async function run(modelPath,wasmPath){
 const dir=await mkdtemp(join(tmpdir(),'alphafest-silicone-'));
 const script=join(dir,'test-worker.mjs');
 try{
  const src=studioModelWorker(await readFile(modelPath,'utf8'));
  assert.ok(src,'Alteração de versão do motor 3D');
  await writeFile(join(dir,'manifold.wasm'),await readFile(wasmPath));
  await writeFile(script,src.replace('Promise.resolve().then(function(){return Bn})','import("node:module")')
    .replace('var $n="/assets/estudio-3d/manifold-B_yLhOkb.wasm"','var $n='+JSON.stringify(join(dir,'manifold.wasm')))
    +'\nexport {Rn,An};');
  globalThis.self=globalThis;
  const {Rn,An}=await import(pathToFileURL(script).href);
  const lib=await Rn;
  const generate=(model,options)=>An[silicone.id](lib,{...model,settings:{...silicone.defaults,...options}});
  const hollow={paths:[[[0,0],[0,1],[1,1],[1,0]],[[.25,.25],[.25,.75],[.75,.75],[.75,.25]]]};
  const marks={paths:[[[0,0],[.2,0],[.2,1],[0,1]],[[.5,0],[1,0],[1,.2],[.5,.2]]]};
  for(const model of [heart(),hollow,marks]){
   for(const size of [10,22,30,31,32,33,34,35,44,77])for(const form of ['retangular','circular']){
    const result=generate(model,{size,form});
    assert.deepEqual(result.parts.map(p=>p.id),['forma']);
    assert.equal(result.cured[0].id,'silicone');
    assert.equal(result.info.count,4);
    for(const mesh of [...result.parts,...result.cured])verifyMesh(mesh);
   }
  }
  const one=generate(hollow,{rows:1,cols:1});
  const roundedArea=42*42-(4-Math.PI)*6*6;
  const volume=(roundedArea*11-(30*30-15*15)*6)/1000;
  assert.ok(Math.abs(one.info.ml-volume)<.01);
  for(const withBase of [true,false]){
   const result=generate(heart(),{mode:'positiva',withBase});
   assert.equal(result.cured,undefined);
   assert.equal(result.info.count,withBase?4:1);
   assert.equal(result.parts[0].id,'matriz');
   verifyMesh(result.parts[0]);
  }
  assert.throws(()=>generate(marks,{mode:'positiva',withBase:false}),/separadas/);
  assert.throws(()=>generate(heart(),{size:180,cols:2}),/300 mm/);
  console.log('Formas, cavidades, volume e matrizes verificados.');
 }finally{await rm(dir,{recursive:true,force:true})}
}

function verifyMesh({positions:v,indices:t}){
 const vertices=new Map(),edges=new Set();
 const key=i=>{
  const p=v.slice(i*3,i*3+3);
  assert.ok(p.every(Number.isFinite)&&p[2]>=-1e-5);
  const code=p.join(',');
  if(!vertices.has(code))vertices.set(code,vertices.size);
  return vertices.get(code);
 };
 for(let i=0;i<t.length;i+=3){
  const a=key(t[i]),b=key(t[i+1]),c=key(t[i+2]);
  for(const [p,q] of [[a,b],[b,c],[c,a]]){
   assert.notEqual(p,q);
   const edge=p+','+q;
   assert.ok(!edges.has(edge));
   edges.add(edge);
  }
 }
 for(const edge of edges)assert.ok(edges.has(edge.split(',').reverse().join(',')));
}

if(process.argv[2]&&process.argv[3])await run(process.argv[2],process.argv[3]);
