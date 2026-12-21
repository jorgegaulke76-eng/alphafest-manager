// Medidas em milímetros. Ferramenta paramétrica original do Estúdio.
export const coloring={
 id:'placa-colorir',title:'Plaquinhas para colorir',
 description:'Transforme seus desenhos em placas para pintar, com áreas planas e linhas em relevo.',
 parts:[{id:'miniatura',name:'Plaquinha'}],
 defaults:{size:150,form:'silhueta',border:.4,plate:1.2,relief:.8,mirror:false,stroke:0,smoothing:.045,
  plateColor:'#ffffff',reliefColor:'#202020',baseColor:'#ffffff'}
};

// Flor original, vazada nas regiões que serão pintadas.
export function coloringExample(){
 const circle=(x,y,r,n=96)=>Array.from({length:n},(_,i)=>[x+r*Math.cos(2*Math.PI*i/n),y+r*Math.sin(2*Math.PI*i/n)]);
 const outer=Array.from({length:360},(_,i)=>{
  const a=i*Math.PI/180,r=.36+.112*Math.cos(6*a);
  return [.5+r*Math.cos(a),.5+r*Math.sin(a)];
 });
 const petals=Array.from({length:6},(_,i)=>{
  const center=i*Math.PI/3,half=Math.PI/6-.014,point=(a,r)=>[.5+r*Math.cos(a),.5+r*Math.sin(a)];
  const angles=Array.from({length:61},(_,j)=>center-half+j*2*half/60);
  return [...angles.map(a=>point(a,.36+.112*Math.cos(6*a)-.008)),
   ...angles.slice().reverse().map(a=>point(a,.126))];
 });
 return {name:'Flor para colorir',paths:[outer,circle(.5,.5,.118),...petals],example:true};
}

// Usa a biblioteca Manifold já presente no Worker local de geometria.
// O perfil inferior preserva a silhueta; detalhes internos nunca viram furos na placa.
export function buildColoring({CrossSection:C,Manifold:M},{settings:s,paths},part,area){
 const memory=[],own=x=>{memory.push(x);return x};
 const bad=msg=>{throw Error(msg)};
 const bounds=a=>{const {min,max}=a.bounds();return {w:max[0]-min[0],h:max[1]-min[1],x:(min[0]+max[0])/2,y:(min[1]+max[1])/2}};
 const offset=(a,n)=>own(a.offset(n,'Round',2,48));
 const outside=a=>own(new C(a.toPolygons().filter(loop=>area(loop)>0),'NonZero'));
 const solid=(a,h,z=0)=>{const p=own(a.extrude(h));return z?own(p.translate([0,0,z])):p};
 if(!s||!['silhueta','placa'].includes(s.form)||typeof s.mirror!=='boolean')bad('Restaure os ajustes da plaquinha.');
 for(const [k,min,max] of [['size',30,240],['border',.3,8],['plate',.8,4],['relief',.4,2],['stroke',-1.5,2],['smoothing',0,.5]])
  if(!Number.isFinite(s[k])||s[k]<min||s[k]>max)bad('Revise as medidas da plaquinha.');
 if(!Array.isArray(paths)||!paths.length)bad('Escolha uma imagem com contornos.');
 try{
  let art=own(new C(paths.map(r=>r.map(([x,y])=>[x-.5,.5-y])),'EvenOdd'));
  if(art.isEmpty())bad('Nenhum contorno encontrado.');
  if(s.mirror)art=own(art.mirror([1,0]));
  const a=bounds(art),span=Math.max(a.w,a.h);
  if(!Number.isFinite(span)||span<=0)bad('O desenho precisa ter largura e altura.');
  art=own(own(art.translate([-a.x,-a.y])).scale((s.size-2*s.border)/span));
  if(s.stroke)art=offset(art,s.stroke);
  art=own(art.simplify(Math.max(.012,s.smoothing)));
  if(art.isEmpty()||art.area()<.1)bad('Os traços ficaram muito finos. Engrosse o traço ou aumente o tamanho.');
  const b=bounds(art),warnings=[];
  let profile;
  if(s.form==='placa'){
   profile=offset(own(C.square([b.w,b.h],true).translate([b.x,b.y])),s.border);
  }else{
   const silhouette=outside(art);
   profile=outside(offset(silhouette,s.border));
   if(profile.toPolygons().length>1){
    // Feche lacunas pequenas antes de recorrer a um envolvente. A base sempre é uma peça.
    for(const gap of [.5,1,2,4]){
     const closed=outside(offset(outside(offset(silhouette,s.border+gap)),-gap));
     if(closed.toPolygons().length===1){profile=outside(own(closed.add(profile)));break}
    }
    if(profile.toPolygons().length>1){
     profile=offset(own(art.hull()),s.border);
     warnings.push('Traços separados: a base envolve todos os detalhes em uma peça. Para um recorte mais fiel, use uma silhueta fechada.');
    }
   }
  }
  // A medida escolhida é a da peça acabada, incluindo a margem.
  const p=bounds(profile),factor=s.size/Math.max(p.w,p.h);
  profile=own(own(profile.translate([-p.x,-p.y])).scale(factor));
  art=own(own(art.translate([-p.x,-p.y])).scale(factor));
  const safe=art;
  const floor=solid(profile,s.plate),walls=solid(safe,s.relief+.02,s.plate-.02);
  const body=own(floor.add(walls));
  if(body.isEmpty()||body.status()!=='NoError')bad('Não foi possível fechar a malha. Simplifique a imagem.');
  const mesh=part(own(body.simplify(.0005)),'Plaquinha para colorir','miniatura',own);
  const {positions:v,indices:t}=mesh,vertices=new Map(),edges=new Set();
  const ids=new Uint32Array(v.length/3);
  for(let i=0;i<ids.length;i++){
   const key=[v[i*3],v[i*3+1],v[i*3+2]].join(',');
   if(!vertices.has(key))vertices.set(key,vertices.size);
   ids[i]=vertices.get(key);
  }
  const invalid=()=>bad('O desenho gerou detalhes muito finos. Aumente a simplificação ou a espessura do traço.');
  for(let i=0;i<t.length;i+=3){
   const a=ids[t[i]],b=ids[t[i+1]],c=ids[t[i+2]];
   for(const [p,q] of [[a,b],[b,c],[c,a]]){
    const key=p+','+q;if(p===q||edges.has(key))invalid();edges.add(key);
   }
  }
  for(const key of edges)if(!edges.has(key.split(',').reverse().join(',')))invalid();
  mesh.plateZ=s.plate;mesh.layerZ=s.plate+s.relief;
  if(mesh.indices.length>360000)bad('Imagem muito detalhada. Aumente a simplificação ou use um desenho com menos linhas.');
  if(safe.area()/profile.area()>.55)warnings.push('Há muitas áreas preenchidas em relevo. Para deixar espaço para pintar, experimente Contornos de cores na aba Imagem.');
  return {parts:[mesh],info:{width:mesh.width,height:mesh.depth,total:mesh.height,artHeight:mesh.depth},warnings};
 }finally{for(let i=memory.length-1;i>=0;i--)memory[i].delete()}
}

// Traçado raster local. A composição sobre branco mantém contornos internos inclusive no PNG transparente.
// O modo de cores detecta fronteiras por contraste RGB, não usa IA nem transmite imagens.
export function coloringTrace(pixels,threshold,invert,mode,trace){
 const {width:w,height:h,data:d}=pixels,n=w*h,rgba=new Uint8ClampedArray(d.length),rgb=new Float32Array(n*3);
 for(let i=0;i<n;i++){
  const a=d[4*i+3]/255;
  for(let k=0;k<3;k++){const v=255+(d[4*i+k]-255)*a;rgba[4*i+k]=v;rgb[i*3+k]=v}
  rgba[4*i+3]=255;
 }
 if(mode!=='cores')return trace({width:w,height:h,data:rgba},threshold,invert);
 // Gradiente central, com média na direção tangente, para não perder transições coloridas iso-luminosas.
 const edges=new Uint8ClampedArray(n*4),limit=18+(235-threshold)*.32;
 const get=(x,y,k)=>rgb[3*(Math.max(0,Math.min(h-1,y))*w+Math.max(0,Math.min(w-1,x)))+k];
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
  let delta=0;
  for(let k=0;k<3;k++){
   let dx=0,dy=0;
   for(let j=-1;j<=1;j++){const weight=j===0?2:1;dx+=weight*(get(x+1,y+j,k)-get(x-1,y+j,k));dy+=weight*(get(x+j,y+1,k)-get(x+j,y-1,k))}
   delta=Math.max(delta,Math.hypot(dx,dy)/4);
  }
  const v=delta>=limit?0:255,i=(y*w+x)*4;
  edges[i]=edges[i+1]=edges[i+2]=invert?255-v:v;edges[i+3]=255;
 }
 return trace({width:w,height:h,data:edges},128,false);
}

function coloringMode(pixels){
 const d=pixels.data;let colorful=0,visible=0;
 for(let i=0;i<d.length;i+=4){
  if(d[i+3]<80)continue;visible++;
  if(Math.max(d[i],d[i+1],d[i+2])-Math.min(d[i],d[i+1],d[i+2])>35)colorful++;
 }
 return colorful>visible*.035?'cores':'linhas';
}

function coloringFields(h,tab,s,b,change,Select){
 if(tab==='imagem')return null;
 const hint=t=>h('p',{className:'field-hint'},t);
 const grid=(...children)=>h('div',{className:'field-grid'},...children);
 const section=(name,...children)=>h('div',{className:'fields af-mini-fields','data-section':name,hidden:tab!==name},...children);
 if(tab==='cores')return section('cores',
  ...[['plateColor','Cor da base'],['reliefColor','Cor dos contornos']].map(([key,label])=>h('label',{className:'af-mini-swatch',key},
   h('input',{type:'color',value:s[key],'aria-label':label,onChange:e=>change(key)(e.target.value)}),label,h('code',null,s[key]))),
  hint('O STL não contém cores. No 3MF, confira os materiais no fatiador. Para uma troca de filamento em altura, use a espessura da base como referência.'));
 return section('medidas',
  h(Select,{label:'Formato',value:s.form,options:[['silhueta','Seguir o desenho'],['placa','Placa arredondada']],onChange:change('form')}),
  grid(b('size','Maior lado final',30,240,1),b('border','Margem externa',.3,8,.1)),
  grid(b('plate','Espessura da base',.8,4,.1),b('relief','Altura dos traços',.4,2,.1)),
  hint('Para imprimir e pintar: use uma arte com linhas fechadas. O modo Contornos de cores tenta converter desenhos coloridos automaticamente. Fotos complexas podem precisar de uma arte simplificada.'),
  hint('Imprima deitada, linhas para cima. Recomendamos conferir primeiro uma unidade; linhas muito finas podem desaparecer no fatiador.'));
}
export function coloringClient(){
 return 'const afColoring='+JSON.stringify(coloring)+',afColoringExample='+coloringExample.toString()+',afColoringFields='+coloringFields.toString()+',afColorTrace='+coloringTrace.toString()+',afColorMode='+coloringMode.toString()+';\n';
}

// Pequena extensão pós-termomoldagem: não altera abas dos demais produtos.
export function coloringStudio(src){
 const p='o.id==="placa-colorir"';
 const patches=[
  // O valor inicial de 0,045 mm precisa ser aceito pela validação nativa do formulário.
  ['b("smoothing","Simplificação",0,.5,.01)', 'b("smoothing","Simplificação",0,.5,'+p+'?.005:.01)'],
  ['w.createElement("button",{type:"button",className:S==="peca"', '!('+p+')&&w.createElement("button",{type:"button",className:S==="peca"'],
  ['label:(o.id==="termomoldagem"||o.id==="miniatura-relevo")?', 'label:('+p+'||o.id==="termomoldagem"||o.id==="miniatura-relevo")?'],
  ['help:(o.id==="termomoldagem"||o.id==="miniatura-relevo")?', 'help:('+p+'||o.id==="termomoldagem"||o.id==="miniatura-relevo")?'],
  ['"Contraste da arte ",w.createElement("output"', '('+p+'&&e.colorMode==="cores"?"Sensibilidade dos contornos ":"Contraste da arte "),w.createElement("output"'],
  ['w.createElement(mr,{label:"Inverter traço e fundo"', '!('+p+'&&e.colorMode==="cores")&&w.createElement(mr,{label:"Inverter traço e fundo"']
 ];
 for(const [key,value] of patches){
  const occurrences=src.split(key).length-1;
  if(occurrences!==1)throw Error('Versão incompatível com plaquinhas para colorir: '+key.slice(0,44));
  src=src.replaceAll(key,value);
 }
 return src;
}
