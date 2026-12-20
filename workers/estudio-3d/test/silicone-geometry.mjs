import assert from 'node:assert/strict';
import {readFile,writeFile,mkdtemp,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {studioModelWorker} from '../ejetor.mjs';
import {miniature,rocket} from '../miniatura.mjs';
import {glyphs} from '../fontes.mjs';
import {pencil,afNameArt} from '../lapis.mjs';
import {thermo} from '../termo.mjs';
import {heart,silicone} from '../silicone.mjs';

// Teste opcional com os dois ativos originais e confiáveis do próprio Estúdio.
// O bootstrap do pacote do navegador precisa do carregador de módulos do Node.
async function run(modelPath,wasmPath){
 const dir=await mkdtemp(join(tmpdir(),'alphafest-silicone-'));
 const script=join(dir,'test-worker.mjs');
 try{
  const src=studioModelWorker(await readFile(modelPath,'utf8'),true);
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
  verifyThermo(lib,An);
  verifyPencils(lib,An);
  verifyMiniatures(lib,An,[rocket(),hollow,marks]);
  console.log('Formas, cavidades, volume e matrizes verificados.');
 }finally{await rm(dir,{recursive:true,force:true})}
}

function verifyMiniatures(lib,An,models){
 const near=(value,target)=>assert.ok(Math.abs(value-target)<.0001,`${value} ≠ ${target}`);
 const options=[{stand:false},{foot:'oval'},
  {foot:'retangular',autoFoot:false,footWidth:70,footDepth:30,footHeight:14,plate:6,clearance:.5}];
 for(const model of models)for(const form of ['silhueta','envolvente','placa']){
  for(const size of [20,65,160])for(const variant of options){
   const settings={...miniature.defaults,form,size,...variant};
   const {parts,mounted,info}=An[miniature.id](lib,{...model,settings});
   for(const mesh of parts)verifyMesh(mesh);
   near(parts[0].height,settings.plate+settings.relief);
   // Os arcos do contorno são aproximados por segmentos.
   assert.ok(Math.abs(info.height-size-2*settings.border)<.02);
   if(!settings.stand){
    assert.equal(mounted,undefined);
    assert.deepEqual(parts.map(p=>p.id),['miniatura']);
    near(parts[0].depth,info.height);
    continue;
   }
   assert.deepEqual(parts.map(p=>p.id),['miniatura','pedestal']);
   verifyMesh(mounted[0]);
   near(info.total,info.height+.8+settings.footHeight);
   near(parts[0].depth,info.height+.8+info.insertion);
   const [plaque,base]=mounted.map(m=>new lib.Manifold(new lib.Mesh({
    numProp:3,vertProperties:m.positions,triVerts:m.indices
   })));
   const overlap=plaque.intersect(base),section=base.slice(2.2);
   try{
    near(plaque.boundingBox().min[2],2);
    near(plaque.boundingBox().max[2],info.total);
    // É permitido apenas o contato entre o ombro e o pedestal.
    assert.ok(Math.abs(overlap.volume())<.001);
    const rings=section.toPolygons();
    assert.equal(rings.length,2);
    const span=(ring,k)=>Math.max(...ring.map(p=>p[k]))-Math.min(...ring.map(p=>p[k]));
    near(Math.min(...rings.map(r=>span(r,0))),info.tab+2*settings.clearance);
    near(Math.min(...rings.map(r=>span(r,1))),settings.plate+2*settings.clearance);
   }finally{for(const x of [section,overlap,base,plaque])x.delete()}
  }
 }
 console.log('Miniaturas com e sem base, folgas, malhas e montagem verificadas.');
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

function verifyPencils(lib,An){
 const shapes=new Set();
 const generate=settings=>An[pencil.id](lib,{settings,...afNameArt(settings)});
 for(const font of Object.keys(glyphs)){
  const s={...pencil.defaults,font,text:'João & Lívia'};
  shapes.add(JSON.stringify(afNameArt(s).paths));
  for(const letterStyle of ['alternate','wave','dance']){
   const {parts:[tag],info}=generate({...s,style:'outline',letterStyle});
   verifyMesh(tag);
   assert.ok(Math.abs(info.bore-7.2)<.001);
  }
  for(const [diameter,clearance,profile] of [[4,0,'round'],[7,.2,'hex'],[10.5,.3,'round'],[22,1,'hex']]){
   for(const style of ['classic','outline','capsule','cloud']){
    const {parts:[mesh],info}=generate({...s,diameter,clearance,profile,style});
    verifyMesh(mesh);
    assert.equal(mesh.id,'etiqueta');
    const {positions:v,indices:t}=mesh;
    assert.ok(Math.abs(mesh.height-(diameter+clearance+2*s.wall+s.relief))<.001);
    if(style!=='classic'){
     const floor=new Set(),top=new Set();
     for(let i=0;i<v.length;i+=3){
      const xy=v[i].toFixed(4)+','+v[i+1].toFixed(4);
      if(v[i+2]<.0001)floor.add(xy);
      if(Math.abs(v[i+2]-info.z)<.0001)top.add(xy);
     }
     assert.ok(floor.size>=12);
     for(const xy of floor)assert.ok(top.has(xy),'Faltou a parede vertical em '+xy);
    }
    // Distância do eixo longitudinal a cada segmento projetado no plano YZ.
    // As duas aberturas devem ter a medida pedida e o canal deve ser passante.
    const minima=[Infinity,Infinity,Infinity];
    for(let i=0;i<t.length;i++){
     const a=3*t[i],b=3*t[i%3===2?i-2:i+1];
     const x=v[a+1],y=v[a+2]-info.z/2,dx=v[b+1]-v[a+1],dy=v[b+2]-v[a+2];
     const f=Math.min(1,Math.max(0,-(x*dx+y*dy)/(dx*dx+dy*dy||1)));
     const k=v[a]*v[b]<=0?2:v[a]<0?0:1;
     minima[k]=Math.min(minima[k],Math.hypot(x+f*dx,y+f*dy));
    }
    for(const m of minima)assert.ok(Math.abs(2*m-diameter-clearance)<.001,font+' '+profile+' '+m);
   }
  }
 }
 assert.equal(shapes.size,24);
 for(const patch of [{style:'invalid'},{style:'outline',border:0},{text:''},{text:'💥'},{clearance:-1},{diameter:0},{diameter:23},{profile:'triangle'}]){
  assert.throws(()=>generate({...pencil.defaults,...patch}));
 }
 console.log('Etiquetas verificadas em 24 fontes, com 384 combinações de medidas e perfis e 72 de letras estilizadas.');
}

function verifyThermo(lib,An){
 const gen=(patch={})=>{
  const settings={...thermo.defaults,...patch};
  const model=settings.source==='image'?rocket():afNameArt(settings);
  return An.termomoldagem(lib,{settings,...model});
 };
 for(const form of ['disc','rounded','oval'])for(const angle of [20,80,100]){
  for(const source of ['image','name'])for(const molds of [true,false]){
   const {parts,mounted:[preview],info}=gen({form,angle,source,molds,hanging:angle!==20});
   assert.deepEqual(parts.map(p=>p.id),molds?['placa','convexo','concavo']:['placa']);
   for(const p of parts)verifyMesh(p);
   assert.equal(preview.id,'curvo');
   assert.ok(preview.positions.every(Number.isFinite));
   assert.ok(preview.thermal.includes(1));
   assert.ok(Math.abs(parts[0].height-info.t)<.001);
   assert.ok(Math.abs(info.r*angle*Math.PI/180-info.w)<.0001);
   assert.ok(Math.abs(info.outer-info.inner-info.t-info.gap)<.0001);
   if(molds)for(const [index,rad] of [[1,info.inner],[2,info.outer]]){
    const p=parts[index].positions;
    for(let j=0;j<p.length;j+=3){
     if(p[j+2]<.01)continue;
     const z=index===1?p[j+2]-thermo.defaults.base+Math.sqrt(rad**2-info.half**2):
      thermo.defaults.base+rad-p[j+2];
     assert.ok(Math.abs(Math.hypot(p[j],z)-rad)<.002);
    }
   }
  }
 }
 assert.throws(()=>gen({thickness:.8,cut:.6}),/fundo/);
 assert.throws(()=>gen({angle:200}),/medidas/);
 console.log('Enfeites, 36 configurações de placa, curvatura e ferramentas verificadas.');
}
