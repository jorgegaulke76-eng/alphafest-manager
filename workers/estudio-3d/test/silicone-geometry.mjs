import assert from 'node:assert/strict';
import {readFile,writeFile,mkdtemp,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {studioModelWorker} from '../ejetor.mjs';
import {coloring,coloringExample} from '../colorir.mjs';
import {miniature,rocket} from '../miniatura.mjs';
import {glyphs} from '../fontes.mjs';
import {glass,glassArt} from '../tacas.mjs';
import {pencil,keychain,afNameArt} from '../lapis.mjs';
import {thermo} from '../termo.mjs';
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
  verifyImageOutline(lib,An);
  verifyThermo(lib,An);
  verifyDouble(lib,An);
  verifyPencils(lib,An);
  verifyKeychains(lib,An);
  verifyGlass(lib,An);
  verifyMiniatures(lib,An,[rocket(),hollow,marks]);
  for(const model of [coloringExample(),hollow,marks])for(const form of ['silhueta','placa'])for(const size of [30,150,240]){
   const settings={...coloring.defaults,size,form};
   const result=An[coloring.id](lib,{...model,settings});
   const [mesh]=result.parts;verifyMesh(mesh);
   assert.ok(Math.abs(mesh.height-2)<.0001);assert.ok(Math.abs(Math.max(mesh.width,mesh.depth)-size)<.002);
   assert.equal(mesh.plateZ,1.2);assert.equal(mesh.layerZ,2);
  }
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
  for(const letterSpacing of [-10,50]){
   const {parts:[mesh]}=generate({...s,letterSpacing,style:'outline'});
   verifyMesh(mesh);
  }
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

function verifyKeychains(lib,An){
 const generate=settings=>An[keychain.id](lib,{settings,...afNameArt(settings)});
 for(const [j,font] of Object.keys(glyphs).entries()){
  for(const [i,style] of ['classic','outline','capsule','cloud'].entries()){
   const k=(i+j)%4,ringSide=['left','top','right'][(i+j)%3];
   const s={...keychain.defaults,font,style,ringSide,text:['Jorge Gaulke','João & Lívia','Ágata','i'][k],
    letterStyle:['alternate','wave','straight','dance'][k],letterSpacing:[0,50,10,-10][k],
    diameter:[2,4,5.4,8][k],plate:[2,3,4,5][k],ringWall:[1.6,2,3,3.5][k]};
   const {parts,info}=generate(s);
   assert.equal(parts.length,1);
   const [mesh]=parts;
   verifyMesh(mesh);
   assert.equal(mesh.id,'chaveiro');
   assert.equal(mesh.plateZ,s.plate);
   assert.ok(Math.abs(mesh.height-s.plate-s.relief)<.001);
   const [cx,cy]=info.ring;
   assert.ok(ringSide==='top'?cy>0:ringSide==='left'?cx<0:cx>0);
   assert.equal(topAt(mesh,cx,cy),-Infinity);
   // Meça nas duas faces e também em todas as arestas internas do furo.
   const {positions:v,indices:t}=mesh,minima=[Infinity,Infinity,Infinity];
   for(let n=0;n<t.length;n++){
    const a=3*t[n],b=3*t[n%3===2?n-2:n+1];
    const x=v[a]-cx,y=v[a+1]-cy,dx=v[b]-v[a],dy=v[b+1]-v[a+1];
    const f=Math.min(1,Math.max(0,-(x*dx+y*dy)/(dx*dx+dy*dy||1)));
    const face=v[a+2]===v[b+2]&&v[a+2]===0?0:v[a+2]===v[b+2]&&v[a+2]===s.plate?1:2;
    minima[face]=Math.min(minima[face],Math.hypot(x+f*dx,y+f*dy));
   }
   for(const d of minima)assert.ok(Math.abs(2*d-s.diameter)<.002,font+' '+style+' '+d);
  }
 }
 for(const patch of [{ringSide:'missing'},{diameter:1.9},{diameter:8.1},{plate:0},{ringWall:1.5}]){
  assert.throws(()=>generate({...keychain.defaults,...patch}));
 }
 console.log('Chaveiros verificados em 24 fontes e 4 formatos, com 3 posições da argola.');
}

// Mede o topo de uma malha por interseção vertical, sem usar a prévia ou o tamanho declarado.
function topAt({positions:p,indices:t},x,y){
 let z=-Infinity;
 for(let i=0;i<t.length;i+=3){
  const a=t[i]*3,b=t[i+1]*3,c=t[i+2]*3;
  const dx=x-p[a],dy=y-p[a+1],u=p[b]-p[a],v=p[b+1]-p[a+1],s=p[c]-p[a],r=p[c+1]-p[a+1];
  const area=u*r-v*s;
  if(Math.abs(area)<1e-9)continue;
  const m=(dx*r-dy*s)/area,n=(u*dy-v*dx)/area;
  if(m< -1e-6||n< -1e-6||m+n>1.000001)continue;
  z=Math.max(z,p[a+2]*(1-m-n)+p[b+2]*m+p[c+2]*n);
 }
 return z;
}

function checkPair({parts:[plate,male,female],seated,info},base){
 const {w,h,inner,outer,half,t,gap,guide,flange,rimZ,seatZ}=info;
 const close=(a,b,eps=.005)=>assert.ok(Math.abs(a-b)<eps,a+' difere de '+b);
 for(const mold of [male,female]){
  close(mold.width,w+2*flange,.04);
  // As duas referências centrais retiram parte da borda, sem entrar no encaixe.
  assert.equal(topAt(mold,0,h/2+flange-.5),-Infinity);
  assert.ok(topAt(mold,0,h/2+flange-2)>0);
 }
 close(female.height,rimZ);
 close(male.height-base,info.crown);
 assert.ok(seatZ+t<rimZ);
 for(const k of [-1,1]){
  close(topAt(female,k*(w/2+guide+.05),0),rimZ);
  close(topAt(female,k*(w/2+guide-.05),0),seatZ);
  close(topAt(female,0,k*(h/2+guide+.05)),rimZ);
  close(topAt(female,0,k*(h/2+guide-.05)),base);
  close(topAt(male,k*(w/2+guide+.05),0),base);
  close(topAt(female,k*(w/2-.01),0),seatZ);
 }
 // Amostra pontos correspondentes na mesma direção radial com as abas encostadas.
 for(let i=-12;i<=12;i++){
  const sin=i/12*.99*half/inner;
  const x=sin*inner,y=sin*outer;
  const z=rimZ+base-topAt(male,x,0);
  close(Math.hypot(x,base+outer-z),inner,.012);
  // A zona de apoio plano nas pontas pode dar mais espaço à borda.
  const q=topAt(female,y,0);
  if(Math.abs(y)<info.land-.01){
   close(Math.hypot(y,base+outer-q),outer,.012);
   close(Math.hypot(y-x,z-q),t+gap,.012);
  }else assert.ok(Math.hypot(y-x,z-q)>=t+gap-.012);
 }
 assert.equal(seated[0],female);
 assert.notEqual(seated[1].positions,plate.positions);
 for(let j=0;j<plate.positions.length;j+=3){
  close(seated[1].positions[j],-plate.positions[j]);
  close(seated[1].positions[j+1],plate.positions[j+1]);
  close(seated[1].positions[j+2],seatZ+t-plate.positions[j+2]);
 }
}


function verifyThermo(lib,An){
 const gen=(patch={})=>{
  const settings={...thermo.defaults,...patch};
  const model=settings.source==='image'?rocket():afNameArt(settings);
  return An.termomoldagem(lib,{settings,...model});
 };
 for(const form of ['disc','rounded','oval'])for(const angle of [20,80,100]){
  for(const source of ['image','name'])for(const molds of [true,false]){
   const result=gen({form,angle,source,molds,hanging:angle!==20});
   const {parts,mounted:[preview],info}=result;
   assert.deepEqual(parts.map(p=>p.id),molds?['placa','convexo','concavo']:['placa']);
   for(const p of parts)verifyMesh(p);
   assert.equal(preview.id,'curvo');
   assert.ok(preview.positions.every(Number.isFinite));
   assert.ok(preview.thermal.includes(1));
   assert.ok(Math.abs(parts[0].height-info.t)<.001);
   assert.ok(Math.abs(info.r*angle*Math.PI/180-info.w)<.0001);
   assert.ok(Math.abs(info.outer-info.inner-info.t-info.gap)<.0001);
   if(molds)checkPair(result,thermo.defaults.base);
   else assert.equal(result.seated,undefined);
  }
 }
 // Mede a gravação diretamente pelos vértices do fundo, sem usar o furo ou a borda.
 for(const letterStyle of ['straight','alternate','wave','dance']){
  for(const size of [4,8.5,16]){
   const {parts:[plate],info}=gen({letterStyle,letterSpacing:8,size,text:'Lívia',width:130,height:64,molds:false});
   verifyMesh(plate);
   const ys=[],v=plate.positions;
   for(let j=0;j<v.length;j+=3)if(Math.abs(v[j+2]-(info.t-thermo.defaults.cut))<.001)ys.push(v[j+1]);
   assert.ok(Math.abs(Math.max(...ys)-Math.min(...ys)-size)<.012);
   assert.ok(Math.abs(info.nameHeight-size)<.001&&!info.limited);
   assert.equal(info.w,130);
  }
 }
 const big=gen({size:60,text:'Jorge Gaulke',width:60});
 assert.ok(big.info.limited&&big.info.nameHeight<60);
 const old=gen({size:undefined,autoSize:undefined});
 assert.ok(Math.abs(old.info.nameHeight-gen({autoSize:true}).info.nameHeight)<.001);
 assert.equal(gen({source:'image',size:60}).info.nameHeight,undefined);
 for(const size of [0,NaN,60.5])assert.throws(()=>gen({size}),/altura do nome/);
 console.log('Altura gravada, quatro estilos, limite da placa e ajuste automático verificados.');
 for(const patch of [{flange:3.9},{guide:0},{flange:Infinity},{guide:.81}]){
  assert.throws(()=>gen(patch),/borda/);
 }
 for(const patch of [
  {form:'rounded',width:40,height:30,angle:100,thickness:2.4,base:3,guide:.2,flange:4,gap:1},
  {form:'oval',width:140,height:120,angle:20,thickness:.8,cut:.2,base:8,guide:.8,flange:12,gap:.1},
  {form:'disc',width:140,angle:100,base:5,guide:.45,flange:8},
  {form:'rounded',angle:80,base:4,guide:undefined,flange:undefined}
 ]){
  const result=gen(patch);
  for(const p of result.parts)verifyMesh(p);
  checkPair(result,patch.base);
 }
 assert.throws(()=>gen({thickness:.8,cut:.6}),/fundo/);
 assert.throws(()=>gen({angle:200}),/medidas/);
 console.log('Enfeites, 40 configurações de placa, encaixe, curso e ferramentas verificadas.');
}

function verifyImageOutline(lib,An){
 const shape=[[[0,0],[.27,0],[.27,.67],[1,.67],[1,1],[0,1]]];
 const generate=(paths,options={})=>An.termomoldagem(lib,{paths,settings:{
  ...thermo.defaults,source:'image',form:'contour',width:90,hanging:false,...options}});
 for(const mirror of [true,false])for(const angle of [20,80,100]){
  const result=generate(shape,{mirror,angle});
  const {parts:[plate,male,female],info,seated}=result;
  for(const piece of result.parts)verifyMesh(piece);
  // A parte estreita do L muda de lado na fêmea e no encaixe.
  const x=mirror?31:-31,y=22;
  assert.ok(topAt(plate,x,y)>0);
  assert.equal(topAt(plate,-x,y),-Infinity);
  assert.equal(topAt(seated[1],x,y),-Infinity);
  assert.ok(topAt(seated[1],-x,y)>info.seatZ);
  assert.ok(topAt(male,info.inner*Math.sin(x/info.r),y)>thermo.defaults.base);
  assert.equal(topAt(male,-x,y),-Infinity);
  assert.equal(topAt(female,x,y),-Infinity);
  assert.ok(topAt(female,-x,y)>0&&topAt(female,-x,y)<info.rimZ);
  // Em todo o curso os vértices da placa devem cair dentro do berço.
  for(let j=0;j<plate.positions.length;j+=3){
   const p=plate.positions[j],q=plate.positions[j+1],b=info.inner*Math.sin(p/info.r);
   for(const f of [.25,.5,1]){
    const r=info.r/f;
    const z=topAt(female,-(r+info.t/2)*Math.sin(p/r),q);
    assert.ok(Number.isFinite(z)&&z<=info.seatZ+.01);
   }
   for(const f of [0,.5,1]){
    const z=topAt(female,-(p+(b-p)*f),q);
    assert.ok(Number.isFinite(z)&&z<=info.seatZ+.01);
   }
  }
 }
 const outline=[[[.5,0],[1,.53],[.8,.53],[1,.92],[.57,.92],[.57,1],[.43,1],[.43,.92],[0,.92],[.2,.53],[0,.53]]];
 for(const margin of [1,2,6]){
  const result=generate(outline,{hanging:true,margin});
  for(const p of result.parts)verifyMesh(p);
  const {info,parts:[plate]}=result;
  assert.ok(Math.abs(info.h-90)<.1);
  assert.equal(topAt(plate,0,info.h/2-4.2),-Infinity);
  assert.ok(topAt(plate,0,info.h/2-1)>0);
 }
 const plateOnly=generate(shape,{molds:false});
 assert.equal(plateOnly.parts.length,1);
 assert.equal(plateOnly.seated,undefined);
 assert.throws(()=>generate(shape,{margin:.7}),/borda/);
 assert.throws(()=>generate(shape,{source:'name'}),/Imagem/);
 assert.throws(()=>generate([[[0,0],[.1,0],[.1,1],[0,1]],[[.9,0],[1,0],[1,1],[.9,1]]]),/separadas/);
 console.log('Contorno, alça, espelhamento e passagem no berço verificados.');
}

function verifyDouble(lib,An){
 const shapes=[rocket().paths,heart().paths,
  [[[0,0],[.3,0],[.3,.62],[1,.62],[1,1],[0,1]]],
  [Array.from({length:10},(_,i)=>{const a=i*Math.PI/5,r=i%2?.21:.5;return [.5+Math.sin(a)*r,.5-Math.cos(a)*r]})],
  [[[0,.1],[.3,.1],[.3,.78],[0,.8]],[[.57,.1],[1,.15],[1,.94],[.66,.9]]]];
 const gen=(paths,opts)=>An.termomoldagem(lib,{paths,settings:{...thermo.defaults,double:true,source:'image',form:'contour',width:105,...opts}});
 for(const [i,paths] of shapes.entries()){
  const opts={thickness:[1.2,2.4,1.4,1.6,1.8][i],clipPhase:[0,-39,37,0,15][i],molds:i!==4,hanging:i!==2,clipFit:i===2?.4:.2};
  const {parts,mounted,info,seated,secondSeat,preview}=gen(paths,opts);
  assert.equal(preview.parts.length,parts.length);
  assert.equal(preview.seated?.length,seated?.length);
  assert.equal(preview.secondSeat?.length,secondSeat?.length);
  for(const p of [...preview.parts.slice(0,2),...mounted.slice(0,2),...(preview.seated||[]).slice(1),...(preview.secondSeat||[]).slice(1)]){
   assert.equal(p.weave,true);
   assert.ok(p.positions.every(Number.isFinite));
   assert.ok(p.indices.every(i=>i<p.positions.length/3));
   assert.equal(p.indices.length/3,p.thermal.length);
  }
  assert.ok(parts.every(p=>!p.weave));
  assert.ok(preview.parts.slice(2).every((p,j)=>p===parts[j+2]));
  assert.deepEqual(parts.map(p=>p.id),['frente','verso',...(opts.molds?['convexo','concavo']:[]),'presilha1','presilha2','presilha3']);
  assert.equal(parts[0].plateInfill,'gyroid25');
  assert.ok(parts.slice(1).every(p=>p.plateInfill===undefined));
  if(i===0||i===1||i===3)assert.equal(info.shared,true);
  if(i===2)assert.equal(info.shared,false);
  assert.equal(seated?.length,opts.molds?(info.shared?2:3):undefined);
  assert.equal(secondSeat?.length,opts.molds&&info.shared?2:undefined);
  assert.ok(info.deep>10&&info.deep<=info.target);
  for(const p of parts)verifyMesh(p);
  assert.equal(mounted.length,5);
  assert.equal(info.anchors.length,3);
  assert.ok(Math.abs(info.arcs.reduce((a,b)=>a+b,0)-info.length)<1e-5);
  for(const a of info.arcs)assert.ok(Math.abs(a/info.length-1/3)<.11);
  const vertices=(p,sign)=>new Set(Array.from({length:p.positions.length/3},(_,i)=>
   [0,1,2].map(k=>Math.round(1000*p.positions[i*3+k]*(k===0?sign:1))).join(',')));
  assert.deepEqual(vertices(parts[0],1),vertices(parts[1],-1));
  const cleanup=[],own=x=>(cleanup.push(x),x);
  const solid=p=>own(lib.Manifold.ofMesh(new lib.Mesh({vertProperties:p.positions.slice(),triVerts:p.indices.slice()})));
  try{
   const front=solid(parts[0]),back=own(solid(parts[1]).rotate([0,180,0]));
   const clips=[];
   for(const [j,{x,y,ux,uy}] of info.anchors.entries()){
    const X=x+uy*4.3,Y=y-ux*4.3;
    assert.equal(topAt(parts[0],X,Y),-Infinity);
    assert.equal(topAt(parts[1],-X,Y),-Infinity);
    assert.equal(topAt(preview.parts[0],X,Y),-Infinity);
    assert.equal(topAt(preview.parts[1],-X,Y),-Infinity);
    const clip=own(solid(mounted[j+2]).translate([0,0,-mounted[0].height/2]));
    const shifted=own(clip.translate([uy,-ux,0]));
    for(const plate of [front,back]){
     assert.ok(own(plate.intersect(clip)).volume()<.0001,'Presilha colide com a placa');
     assert.ok(own(plate.intersect(shifted)).volume()>.01,'Ressalto sem retenção na janela');
    }
    for(const other of clips)assert.ok(own(other.intersect(clip)).volume()<.0001);
    clips.push(clip);
   }
   if(opts.molds){
    const [,,male,female]=parts,base=thermo.defaults.base;
    const z=female.height+base;
    assert.ok(Math.abs(male.height-base-info.deep)<.03);
    // O pé do macho precisa cobrir também a parte enterrada da grade.
    const punch=solid(male);
    const foot=own(punch.slice(.5)),mid=own(punch.slice(base-.5));
    assert.ok(own(mid.subtract(foot)).area()<.01,'Sobra retangular na base do macho');
    assert.ok(female.height<=30.001);
    assert.ok(Math.abs(female.height-info.deep-2-info.t-info.gap)<.03);
    const closed=own(own(punch.rotate([0,180,0])).translate([0,0,z]));
    const frame=solid(female);
    assert.ok(own(closed.intersect(frame)).volume()<.001);
    // Distância tridimensional do macho ao assento da fêmea: precisa caber
    // toda a placa, além da folga, inclusive no canto arredondado.
    const seat=own(own(frame.slice(1)).extrude(female.height-info.t-info.gap));
    assert.ok(closed.minGap(seat,info.t+info.gap+.2)>=info.t+info.gap-.001,'Rampa invade a folga da placa');

    assert.ok(Math.abs(closed.boundingBox().min[2]-2-info.t-info.gap)<.03);
    // Ensaie as duas placas separadamente, inclusive as abas fora do eixo.
    const blanks=secondSeat?[seated[1],secondSeat[1]]:seated.slice(1);
    for(const plate of blanks){
     const blank=solid(plate);
     assert.ok(own(blank.intersect(frame)).volume()<.002,'A placa não cabe na fêmea');
     assert.ok(own(own(blank.translate([0,0,-.1])).intersect(frame)).volume()>1,'Sem apoio na borda');
    }
    let points=0;
    for(let x=-male.width/2;x<male.width/2;x+=4)for(let y=-male.depth/2;y<male.depth/2;y+=4){
     const a=topAt(male,x,y);
     if(a>base+.05){
      const b=topAt(female,-x,y);
      assert.equal(b,-Infinity,'O relevo precisa passar livremente pela fêmea vazada');
      points++;
     }
    }
    assert.ok(points>8);
   }
  }finally{for(const x of cleanup.reverse())x.delete()}
 }
 for(const width of [70,124]){
  const {parts,info}=gen(shapes[0],{width});
  assert.equal(info.shared,true);
  assert.ok(parts[2].width<width+12,'O foguete deve usar um único berço');
  assert.ok(Math.abs(info.deep-(width===70?18.9:26.3))<.05);
  const {info:manual}=gen(shapes[0],{width,autoDepth:false,pocket:14});
  assert.ok(Math.abs(manual.deep-14)<.05);
 }
 const solidModel=gen(shapes[0],{width:70,screen:false});
 const openModel=gen(shapes[0],{width:70,screen:true});
 assert.equal(solidModel.parts[0].plateInfill,undefined);
 assert.equal(solidModel.preview,undefined);
 assert.ok(!solidModel.mounted[0].weave);
 // Os mesmos raios atravessam a tela plana, a peça espelhada e a montagem.
 const {parts,preview,mounted,info}=openModel;
 let holes=0,wires=0,peak=0;
 for(let x=-7.13;x<7;x+=.88)for(let y=-6.02;y<6;y+=.92){
  if(topAt(parts[0],x,y)<.2)continue;
  const hole=topAt(preview.parts[0],x,y)===-Infinity;
  const z=topAt(mounted[0],x,y);
  assert.equal(topAt(preview.parts[1],-x,y)===-Infinity,hole);
  assert.equal(z===-Infinity,hole);
  assert.equal(topAt(mounted[1],x,y)===-Infinity,hole);
  if(hole)holes++;
  else{wires++;peak=Math.max(peak,z-mounted[0].height/2)}
 }
 assert.ok(holes>10&&wires>10);
 assert.ok(peak>info.deep/2&&peak<=info.deep+info.t+.01);
 for(const [j,p] of solidModel.parts.entries()){
  assert.deepEqual(p.positions,openModel.parts[j].positions);
  assert.deepEqual(p.indices,openModel.parts[j].indices);
 }
 // A porcentagem só afeta a simulação e as duas configurações do fatiador.
 assert.equal(info.gyroid,25);
 const strands=[];
 for(const gyroid of [10,25,37,50]){
  const result=gyroid===25?openModel:gen(shapes[0],{width:70,gyroid});
  assert.equal(result.info.gyroid,gyroid);
  assert.equal(result.parts[0].plateInfill,'gyroid'+gyroid);
  for(const [j,p] of result.parts.entries()){
   assert.deepEqual(p.positions,parts[j].positions);
   assert.deepEqual(p.indices,parts[j].indices);
  }
  const mesh=result.preview.parts[0];
  let area=0;
  for(let j=0;j<mesh.indices.length;j+=3){
   const p=mesh.positions,[a,b,c]=[0,1,2].map(k=>mesh.indices[j+k]*3);
   area+=Math.abs((p[b]-p[a])*(p[c+1]-p[a+1])-(p[c]-p[a])*(p[b+1]-p[a+1]))/2;
  }
  strands.push(area);
 }
 assert.ok(strands.every((a,i)=>!i||a>strands[i-1]),'A tela deve fechar ao aumentar a densidade');
 for(const gyroid of [0,9,51,25.2,'25',null])assert.throws(()=>gen(shapes[0],{gyroid}),/densidade/);
 // Braços de 8,62 mm que antes ficavam inteiramente planos. Ambos devem
 // receber relevo, com fêmea vazada e faixa de apoio preservada.
 const cross=[[[0,.4],[.27,.4],[.27,0],[.73,0],[.73,.4],[1,.4],[1,.47],[.73,.47],[.73,1],[.27,1],[.27,.47],[0,.47]]];
 const arms=gen(cross,{width:70,margin:2});
 assert.equal(arms.info.shared,true);
 for(const x of [-25,25]){
  const y=0,high=topAt(arms.parts[2],x,y)-thermo.defaults.base;
  assert.ok(high>2.7&&high<arms.info.deep);
  // Na v16 esta faixa ainda ficava plana.
  assert.ok(topAt(arms.parts[2],x,y+2.7)-thermo.defaults.base>.06);
  assert.equal(topAt(arms.parts[3],-x,y+2.7),-Infinity);
  assert.equal(topAt(arms.parts[3],-x,y),-Infinity);
  assert.ok(Math.abs(topAt(arms.parts[2],x,y+3.8)-thermo.defaults.base)<.005);
  assert.ok(topAt(arms.parts[3],-x,y+3.8)>0);
 }
 // Numa placa regular, a curva começa perto do apoio e ganha altura
 // antes do miolo; as medidas do berço e a profundidade não mudam.
 const regular=gen(cross,{form:'rounded',width:70,height:42,screen:false});
 const male=regular.parts[2],female=regular.parts[3],relief=y=>topAt(male,0,y)-thermo.defaults.base;
 assert.equal(regular.info.deep,18.9);
 assert.equal(regular.info.land,.8);
 assert.ok(relief(18)>.33&&relief(16)>2.9&&relief(14)>6);
 assert.ok(Math.abs(relief(20))<.005&&topAt(female,0,20.6)>0);
 for(let y=18;y>0;y-=.5)assert.ok(relief(y-.5)>=relief(y)-.03,'Rampa sem reentrâncias');
 // A junção da rampa com a base não pode gerar arestas repetidas em Float32.
 for(const [i,width,thickness,clipPhase] of [[1,80,1.4,0],[4,80,2.4,37],[4,120,1.2,-39],[4,120,1.4,0],[4,120,2.4,37]]){
  const kit=gen(shapes[i],{width,thickness,clipPhase,hanging:clipPhase!==37});
  verifyMesh(kit.parts[2]);
 }
 const tall=gen(shapes[0],{width:124,frameMax:45});
 assert.equal(tall.info.deep,33.5);
 assert.equal(tall.info.frameLimited,false);
 for(const base of [3,8])for(const frameMax of [10,20,30]){
  const {parts,info}=gen(shapes[0],{width:124,base,frameMax,thickness:2.4,gap:.6});
  assert.equal(info.frameLimited,true);
  assert.ok(Math.abs(parts[3].height-frameMax)<.001);
  assert.ok(Math.abs(parts[2].height-base-(frameMax-5))<.001);
  assert.ok(parts[3].height-info.deep-info.t-info.gap>=1.999);
 }
 for(const frameMax of [9,71,NaN])assert.throws(()=>gen(shapes[0],{frameMax}),/altura máxima/);
 const small=gen(shapes[0],{width:70,pocket:60,autoDepth:false});
 assert.ok(small.info.deep<small.info.target);
 assert.throws(()=>gen(shapes[0],{autoDepth:false,pocket:61}),/profundidade/);
 assert.throws(()=>gen(shapes[0],{clipFit:.05}),/folga/);
 assert.throws(()=>gen(shapes[0],{thickness:1.1}),/1,2 mm/);
 console.log('Enfeite duplo, espelhamento, três presilhas, retenção e folgas verificados.');
}

function verifyGlass(lib,An){
 const gen=s=>An[glass.id](lib,{settings:s,...glassArt(s,afNameArt)});
 for(const [i,font] of Object.keys(glyphs).entries()){
  for(const style of ['fine','outline','capsule']){
   const settings={...glass.defaults,font,style,text:['João & Lívia','Ágata','Conceição','i','D’Ávila','José Antônio'][i%6],
    clipSide:['left','center','right'][i%3],clipGap:[.8,1.6,3,5][i%4],clipDepth:[8,12,18][i%3],clipWall:[1.6,2,3][i%3],border:style==='fine'?[.1,.15,.4][i%3]:[.8,1.25,3][i%3]};
   const {parts:[mesh],info}=gen(settings);
   verifyMesh(mesh);assert.equal(info.count,1);assert.equal(mesh.id,'marcador');assert.ok(mesh.width<=settings.maxWidth+.01);
   assert.ok(Math.abs(mesh.height-settings.plate-settings.relief)<.001);
   const solid=new lib.Manifold(new lib.Mesh({numProp:3,vertProperties:mesh.positions,triVerts:mesh.indices}));
   const components=solid.decompose();
   try{
    assert.equal(components.length,1,'Nome ou presilha desconectados');
    assert.equal(solid.status(),'NoError');
    const {x,y,root,mouth}=info.details[0].clip;
    // A região interna tem abertura útil do parâmetro e acesso livre até a boca.
    for(const k of [.3,.5,.7,.95]){
     const xx=x+root+(mouth-root)*k;
     assert.equal(topAt(mesh,xx,y),-Infinity, 'Vão obstruído');
     assert.equal(topAt(mesh,xx,y+settings.clipGap*.47),-Infinity);
     assert.equal(topAt(mesh,xx,y-settings.clipGap*.47),-Infinity);
     if(k<.7){
      assert.ok(topAt(mesh,xx,y+settings.clipGap/2+.3)>settings.plate-.01,'Parede superior');
      assert.ok(topAt(mesh,xx,y-settings.clipGap/2-.3)>settings.plate-.01,'Parede inferior');
     }
    }
   }finally{for(const x of components)x.delete();solid.delete()}
  }
 }
 // A nova aparência não depende de diminuir a altura das letras: compara
 // o volume real com a configuração V18 à mesma altura nominal de 14 mm.
 for(const text of ['Sofia','Helena','José Antônio','Conceição']){
  const fine=gen({...glass.defaults,text}),old=gen({...glass.defaults,text,style:'outline',border:1.25,clipWall:2,clipDepth:12});
  assert.ok(fine.info.details[0].volume<old.info.details[0].volume*.7,'Redução real de volume');
  assert.ok(fine.info.details[0].baseArea<old.info.details[0].baseArea*.7);
 }
 const s={...glass.defaults,text:'Sofia, Jorge, João, Conceição, Lívia, Ana, Bruna, Ágata, Eloá, José, Tiago, Nescau'};
 const {parts:[m],info}=gen(s);verifyMesh(m);assert.equal(info.count,12);assert.ok(m.width<=250&&m.depth<=250);
 const solid=new lib.Manifold(new lib.Mesh({numProp:3,vertProperties:m.positions,triVerts:m.indices}));
 const components=solid.decompose();try{assert.equal(components.length,12);assert.equal(solid.status(),'NoError')}finally{for(const x of components)x.delete();solid.delete()}
 for(const patch of [{clipGap:.3},{clipWall:1},{clipDepth:99},{text:''},{text:Array(13).fill('Sofia').join(',')},{clipSide:'invalid'},{maxWidth:1}]){
  assert.throws(()=>gen({...glass.defaults,...patch}));
 }
 console.log('Marcadores: 72 combinações de fontes/forma/presilha, lote de 12, malha fechada e vão aberto.');
}
