// A largura informada é o comprimento desenvolvido da linha neutra. Dobra cilíndrica de um eixo.
export const thermo={
 id:'termomoldagem',title:'Enfeite termomoldado',
 description:'Personalize a placa, veja a curvatura e prepare o par de moldes para impressão.',
 parts:[{id:'placa',name:'Placa plana'},{id:'convexo',name:'Molde convexo'},{id:'concavo',name:'Molde côncavo'}],
 defaults:{source:'name',font:'Pacifico',text:'Laura',form:'rounded',width:70,height:42,thickness:1.4,cut:.5,
  angle:80,hanging:true,hole:4,molds:true,gap:.3,base:4,mirror:false,stroke:0,smoothing:.04}
};

export function buildThermo({CrossSection:C},{settings:s,paths},part){
 const all=[],own=x=>{all.push(x);return x};
 const fail=msg=>{throw Error(msg)};
 if(!s||!['name','image'].includes(s.source)||!['rounded','oval','disc'].includes(s.form)||
    ['molds','hanging','mirror'].some(k=>typeof s[k]!=='boolean'))fail('Restaure os ajustes do enfeite.');
 const measures=[['width',40,140],['height',30,120],['angle',20,100],['cut',.2,1],['thickness',.8,2.4],
  ['hole',2,6],['gap',.1,1],['base',3,8],['stroke',-1.5,2],['smoothing',0,.5]];
 for(const [k,lo,hi] of measures)if(!Number.isFinite(s[k])||s[k]<lo||s[k]>hi)fail('Confira as medidas do enfeite.');
 if(s.thickness-s.cut<.59999)fail('Deixe pelo menos 0,6 mm de fundo sob a gravação. Reduza a profundidade ou aumente a espessura.');
 if(!paths?.length)fail('Confira o nome ou envie uma imagem com áreas preenchidas.');
 const w=s.width,h=s.form==='disc'?w:s.height,t=s.thickness,a=s.angle*Math.PI/360,r=w/(2*a);
 const inner=r-(t+s.gap)/2,outer=r+(t+s.gap)/2;
 const half=outer*Math.sin(a)+1.5;
 if(half>=inner*.98)fail('Diminua a curvatura ou aumente a largura para acomodar os moldes.');
 const offset=(region,d)=>own(region.offset(d,'Round',2,48));
 const rect=(x,y)=>own(C.square([x,y],true));
 const disk=r=>own(C.circle(r,112));
 const extrude=(region,z)=>own(region.extrude(z));
 const mesh=(solid,label,id,tint)=>{
  const m=part(own(solid.simplify(.0001)),label,id,own);
  m.tint=tint;
  return m;
 };
 try{
  const corner=Math.min(10,w*.2,h*.22);
  let blank=s.form==='rounded'?offset(rect(w-2*corner,h-2*corner),corner):own(disk(1).scale([w/2,h/2]));
  const gapTop=s.hanging?s.hole+4:0;
  if(s.hanging){
   const hole=own(disk(s.hole/2).translate([0,h/2-s.hole/2-2.5]));
   blank=own(blank.subtract(hole));
  }
  let logo=own(new C(paths.map(line=>line.map(([x,y])=>[x-.5,.5-y])),s.source==='name'?'NonZero':'EvenOdd'));
  if(logo.isEmpty())fail('A arte não contém áreas preenchidas.');
  if(s.source==='image'&&s.mirror)logo=own(logo.mirror([1,0]));
  const fit=shape=>{
   if(shape.isEmpty())fail('A imagem desapareceu. Reduza a simplificação.');
   const {min,max}=shape.bounds(),dx=max[0]-min[0],dy=max[1]-min[1];
   let scale=Math.min((w-8)/dx,(h-gapTop-7)/dy);
   if(s.form!=='rounded'){
    // Todo o retângulo do desenho deve caber na elipse, inclusive os cantos.
    for(let i=0;i<80&&Math.hypot(dx*scale/(w-6),(dy*scale+gapTop)/(h-6))>1;i++)scale*=.975;
   }
   if(!Number.isFinite(scale)||Math.min(dx,dy)*scale<1)fail('Use uma arte menos estreita ou amplie a placa.');
   return own(own(own(shape.translate([-(min[0]+max[0])/2,-(min[1]+max[1])/2])).scale(scale)).translate([0,-gapTop/2]));
  };
  logo=fit(logo);
  if(s.source==='image'&&s.stroke)logo=offset(logo,s.stroke);
  logo=fit(own(logo.simplify(s.source==='name' ? .008 : Math.max(.008,s.smoothing))));
  if(!own(logo.subtract(offset(blank,-.65))).isEmpty())fail('Falta margem para a gravação. Use uma placa maior.');
  const engraving=own(extrude(logo,s.cut+.1).translate([0,0,t-s.cut]));
  const plate=mesh(own(extrude(blank,t).subtract(engraving)),'Placa plana','placa',0x16aac6);
  const parts=[plate],steps=96;
  // Ambos os perfis ficam apoiados na mesa. Para usar, vire o côncavo sobre o convexo.
  function mold(male){
   const R=male?inner:outer,side=Math.sqrt(R*R-half*half),points=[[-half,0],[half,0]];
   for(let j=0;j<=steps;j++){
    const x=half*(1-2*j/steps),y=Math.sqrt(R*R-x*x);
    points.push([x,s.base+(male?y-side:R-y)]);
   }
   const block=extrude(own(new C([points],'NonZero')),h+6);
   const centered=own(own(block.rotate([90,0,0])).translate([0,(h+6)/2,0]));
   return mesh(centered,male?'Molde convexo':'Molde côncavo',male?'convexo':'concavo',male?0x3386de:0xf69638);
  }
  if(s.molds)parts.push(mold(true),mold(false));
  if(parts.reduce((n,p)=>n+p.indices.length,0)>360000)fail('Simplifique os detalhes da arte para exportar.');
  // Apenas a prévia recebe a dobra. Recortamos os triângulos em faixas para que
  // diagonais longas e a gravação acompanhem exatamente o mesmo arco.
  const v=plate.positions,idx=plate.indices,vertices=[],shades=[],flat=[];
  const point=i=>[v[i*3],v[i*3+1],v[i*3+2]];
  const bend=([x,y,z])=>[(r+z-t/2)*Math.sin(x/r),y,(r+z-t/2)*Math.cos(x/r)-(r-t/2)*Math.cos(a)];
  const strips=Math.ceil(s.angle/2.5);
  function split(poly,x){
   const left=[],right=[];
   for(let j=0;j<poly.length;j++){
    const p=poly[j],q=poly[(j+1)%poly.length];
    if(p[0]<=x)left.push(p);
    if(p[0]>=x)right.push(p);
    if((p[0]-x)*(q[0]-x)<0){
     const f=(x-p[0])/(q[0]-p[0]);
     const m=[x,p[1]+(q[1]-p[1])*f,p[2]+(q[2]-p[2])*f];
     left.push(m);right.push(m);
    }
   }
   return [left,right];
  }
  function emit(poly,dark){
   for(let k=2;k<poly.length;k++){
    vertices.push(...bend(poly[0]),...bend(poly[k-1]),...bend(poly[k]));shades.push(dark);
   }
   if(vertices.length>2700000)fail('Simplifique a imagem ou reduza a curvatura.');
  }
  for(let i=0;i<idx.length;i+=3){
   let poly=[point(idx[i]),point(idx[i+1]),point(idx[i+2])];
   const dark=poly.every(p=>Math.abs(p[2]-t+s.cut)<.001)?1:0;
   flat.push(dark);
   const xs=poly.map(p=>p[0]),lo=Math.min(...xs),hi=Math.max(...xs);
   for(let k=1;k<strips;k++){
    const x=w*(k/strips-.5);
    if(x<=lo||x>=hi)continue;
    const [left,right]=split(poly,x);emit(left,dark);poly=right;
   }
   emit(poly,dark);
  }
  plate.thermal=Uint8Array.from(flat);plate.layerZ=t;
  const span=2*(r+t/2)*Math.sin(a),rise=r+t/2-(r-t/2)*Math.cos(a);
  const curved={id:'curvo',label:'Enfeite curvo',width:span,depth:h,height:rise,
   positions:Float32Array.from(vertices),indices:Uint32Array.from({length:vertices.length/3},(_,i)=>i),
   thermal:Uint8Array.from(shades),layerZ:t,tint:plate.tint};
  return {parts,mounted:[curved],warnings:[],info:{w,h,span,rise,r,inner,outer,half,gap:s.gap,t}};
 }finally{for(const item of all.reverse())item.delete()}
}

function afThermoUpdate(model,update){
 if(model.generator!=='termomoldagem')return afPencilUpdate(model,update);
 const settings=update(model.settings),old=model.settings;
 if(settings.source==='image')return {...model,settings,art:old.source==='image'?model.art:model.lastImage||afRocket()};
 const changed=old.source!=='name'||settings.text!==old.text||settings.font!==old.font;
 return {...model,settings,art:changed?afNameArt(settings):model.art,
  lastImage:old.source==='image'?model.art:model.lastImage};
}

function afThermoHead(h,s,change,tab,busy){
 const opt=(source,label)=>h('button',{type:'button',disabled:busy,'aria-pressed':s.source===source,
  onClick:()=>{change('source')(source);tab('medidas')}},label);
 return h('div',{className:'af-thermo-header'},
  h('div',{className:'af-si-options',role:'group','aria-label':'Arte do enfeite'},opt('name','Nome'),opt('image','Imagem ou SVG')));
}

function afThermoFields(h,tab,s,b,change,Select,Toggle,art){
 if(tab==='imagem')return null;
 const section=(name,...content)=>h('div',{className:'fields af-si-fields','data-section':name,hidden:tab!==name},...content);
 const grid=(...items)=>h('div',{className:'field-grid'},...items);
 const hint=text=>h('p',{className:'field-hint'},text);
 const toggle=(label,key)=>h(Toggle,{label,enabled:s[key],onChange:change(key)});
 return h('div',null,
  section('medidas',
   s.source==='name'&&h('label',{className:'field'},h('span',null,'Nome no enfeite'),
    h('input',{type:'text',className:'af-pencil-text',maxLength:24,autoComplete:'off',required:true,value:s.text,
     disabled:String(s.font).startsWith('local:')&&!afLocalFaces.has(s.font),onChange:e=>change('text')(e.target.value)})),
   s.source==='name'&&h(afFontPicker,{value:s.font,change:change('font'),Select}),
   art.error&&h('p',{role:'alert',className:'form-error'},art.error),
   h(Select,{value:s.form,label:'Formato do enfeite',options:[['rounded','Retangular arredondado'],['oval','Oval'],['disc','Redondo']],onChange:change('form')}),
   s.form==='disc'?b('width','Diâmetro plano',40,140,1):grid(b('width','Largura plana',40,140,1),b('height','Altura',30,120,1)),
   h('label',{className:'range-field'},h('span',null,'Curvatura ',h('output',null,s.angle+'°')),
    h('input',{type:'range','aria-label':'Curvatura',value:s.angle,min:20,max:100,step:1,onChange:e=>change('angle')(+e.target.value)})),
   hint('Quanto maior o ângulo, mais fechada fica a curva. Regule a gravação e a folga na aba Moldes.'),
   toggle('Furo para pendurar','hanging'),s.hanging&&b('hole','Diâmetro do furo',2,6,.1)),
  section('peca',
   grid(b('thickness','Espessura',.8,2.4,.1),b('cut','Gravação',.2,1,.1)),
   hint('A gravação é em baixo-relevo. Deixe pelo menos 0,6 mm no fundo da placa.'),
   toggle('Gerar o par de moldes','molds'),
   s.molds&&grid(b('gap','Folga total',.1,1,.1),b('base','Base dos moldes',3,8,.5)),
   s.molds&&hint('A distância entre as faces dos moldes inclui a espessura da placa e a folga total.'),
   h('details',{className:'af-assembly',open:true},h('summary',null,'Como montar e testar'),
    h('ol',null,h('li',null,'Imprima a placa plana com a gravação para cima. Imprima os moldes com as bases planas apoiadas na mesa.'),
     h('li',null,'Use moldes que resistam à temperatura de conformação da placa. Faça uma prova pequena e siga as instruções do filamento.'),
     h('li',null,'Com proteção térmica e ventilação, aqueça apenas a placa. Centralize sobre o convexo, com a gravação para fora.'),
     h('li',null,'Vire o côncavo por cima e alinhe os moldes. Pressione aos poucos, sem forçar. Espere esfriar antes de soltar.')))));
}

function afThermoInfo(h,result,view){
 const {w,h:height,span,rise,t,gap}=result.info;
 const fmt=n=>n.toFixed(1).replace('.',',');
 const dims=(...ns)=>ns.map(fmt).join(' × ')+' mm';
 const stats=(a,b)=>h('div',null,h('small',null,a),h('strong',null,b));
 const pair=result.parts.length===3;
 const bedWidth=result.parts.reduce((sum,p)=>sum+p.width,0)+(pair?24:0);
 const bedDepth=Math.max(...result.parts.map(p=>p.depth));
 return h('div',{className:'af-si-info af-mini-info',role:'status'},
  h('div',{className:'af-si-summary'},stats('Placa plana',dims(w,height,t)),
   stats('Largura após a dobra',dims(span)),stats('Profundidade',dims(rise)),pair&&stats('Vão entre moldes',dims(t+gap))),
  h('p',null,view==='montada'?'Curva simulada. O resultado depende do material e do resfriamento. ':
   'Confira a orientação e a área de impressão no fatiador. ',pair?'Placa e moldes no 3MF. Área ocupada de '+dims(bedWidth,bedDepth)+'. Reorganize as peças no fatiador se necessário.':'Arquivo somente com a placa plana.'));
}

const thermoCSS=String.raw`
.af-thermo-header{padding:13px 14px;background:#fff;border-bottom:1px solid #dce9f8}
.af-thermo-header .af-si-options{grid-template-columns:1fr 1fr}
.af-products button{padding:10px 8px;font-size:13px}
.af-products button:last-child{grid-column:auto}
@media(min-width:581px) and (max-width:1050px){.af-products{width:100%;display:grid;grid-template-columns:repeat(3,minmax(0,1fr))}.af-products button{flex-direction:row;gap:5px}}
@media(max-width:580px){.af-products button,.af-products button:last-child{font-size:12px;padding:8px 5px;justify-content:flex-start}.preview-panel:has(.af-mini-info) .preview-tabs{flex-wrap:wrap}}
`;

// Só o módulo entregue ao administrador usa essas extensões. O cliente regular permanece intacto.
export function thermoStudio(src){
 const is='o.id==="termomoldagem"',isName='('+is+'&&r.source==="name")';
 const patches=[
  ['"/estudio-3d/modelos-estudio-v7.js"','"/estudio-3d/modelos-termo-v1.js"'],
  ['function afSample(id){return ', 'Yu.termomoldagem=afThermo;function afSample(id){return id==="termomoldagem"?afNameArt(afThermo.defaults):'],
  ['id=["lapis","caneta","etiqueta"].includes(product)', 'id=product==="termomoldagem"?"termomoldagem":["lapis","caneta","etiqueta"].includes(product)'],
  ['art:i.art.example||id==="etiqueta-lapis"','art:i.art.example||id==="termomoldagem"||i.generator==="termomoldagem"||id==="etiqueta-lapis"'],
  ["option('etiqueta-lapis','Etiqueta para lápis'", "option('termomoldagem','Termomoldagem','M3 6Q12 0 21 6V18Q12 12 3 18ZM3 21Q12 15 21 21'),option('etiqueta-lapis','Etiqueta para lápis'"],
  ['afPencilUpdate(Z,F)','afThermoUpdate(Z,F)'],
  ['i(afSample(o.id)),I("")','i('+is+'?afRocket():afSample(o.id)),I("")'],
  ['o.id==="etiqueta-lapis"?afPencilBadge(',is+'&&afThermoHead(w.createElement,r,F,y,O),'+isName+'?null:o.id==="etiqueta-lapis"?afPencilBadge('],
  ['o.id==="etiqueta-lapis"?afPencilFields(',is+'?afThermoFields(w.createElement,S,r,b,F,VC,mr,e):o.id==="etiqueta-lapis"?afPencilFields('],
  ['o.id==="etiqueta-lapis"?"Encaixe"',is+'?"Moldes":o.id==="etiqueta-lapis"?"Encaixe"'],
  ['!(o.id==="etiqueta-lapis")&&w.createElement("button",{type:"button",className:S==="imagem"','!'+isName+'&&!(o.id==="etiqueta-lapis")&&w.createElement("button",{type:"button",className:S==="imagem"'],
  ['!(o.id==="etiqueta-lapis")&&w.createElement("div",{className:"fields","data-section":"imagem"','!'+isName+'&&!(o.id==="etiqueta-lapis")&&w.createElement("div",{className:"fields","data-section":"imagem"'],
  ['label:o.id==="miniatura-relevo"?"Espelhar a arte"', 'label:('+is+'||o.id==="miniatura-relevo")?"Espelhar a arte"'],
  ['help:o.id==="miniatura-relevo"?"Inverte o desenho na horizontal."', 'help:('+is+'||o.id==="miniatura-relevo")?"Inverte o desenho na horizontal."'],
  ['[z,P]=Qt.useState(o.id==="miniatura-relevo"','[z,P]=Qt.useState(('+is+'||o.id==="miniatura-relevo")'],
  ['_t?z:"kit",Mt=', '_t?z:o.id==="termomoldagem"&&u?.parts?.length===1?"placa":"kit",Mt='],
  ['be=o.id==="etiqueta-lapis"?[]:', 'be='+is+'?[["montada","Curva"],["placa","Plana"],...(u?.parts.length===3?[["convexo","Convexo"],["concavo","Côncavo"],["kit","Conjunto"]]:[])]:o.id==="etiqueta-lapis"?[]:'],
  ['o.id==="etiqueta-lapis"?"Etiqueta para lápis e caneta"',is+'?(Tt==="montada"?"Enfeite curvado":"Peças para impressão"):o.id==="etiqueta-lapis"?"Etiqueta para lápis e caneta"'],
  ['te&&o.id==="etiqueta-lapis"&&afPencilInfo','te&&'+is+'&&afThermoInfo(w.createElement,u,Tt),te&&o.id==="etiqueta-lapis"&&afPencilInfo'],
  ['afProducts(w.createElement,o.id,afChoose,d||O)', 'w.createElement("style",null,'+JSON.stringify(thermoCSS)+'),afProducts(w.createElement,o.id,afChoose,d||O)'],
  ['afShade=function shade(mesh,k){','afShade=function shade(mesh,k){if(mesh.thermal)return mesh.thermal[k/3] ? .12 : 1;']
 ];
 for(const [key,value] of patches){
  if(src.split(key).length!==2)throw Error('Versão incompatível com termomoldagem • '+key.slice(0,46));
  src=src.replace(key,()=>value);
 }
 return 'const afThermo='+JSON.stringify(thermo)+',afThermoUpdate='+afThermoUpdate.toString()+
  ',afThermoFields='+afThermoFields.toString()+',afThermoInfo='+afThermoInfo.toString()+
  ',afThermoHead='+afThermoHead.toString()+';\n'+src;
}
