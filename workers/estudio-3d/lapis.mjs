import {glyphs as afGlyphs} from './fontes.mjs';

export const pencil={
 id:'etiqueta-lapis',title:'Etiqueta para lápis e caneta',
 description:'Personalize o nome em relevo e ajuste o furo para a peça deslizar pelo lápis ou pela caneta.',
 parts:[{id:'etiqueta',name:'Etiqueta'}],
 defaults:{text:'Sofia',font:'Fredoka',profile:'round',diameter:7,clearance:.2,wall:1.6,
  size:8,relief:1,plateColor:'#1556b8',reliefColor:'#ffdf61'}
};

// Pontos TrueType. O ponto entre dois controles consecutivos é implícito.
function afGlyph(encoded){
 const bytes=atob(encoded),paths=[];
 let pos=0,x=0,y=0;
 function read(){
  let n=0,shift=0,b;
  do{b=bytes.charCodeAt(pos++);n|=(b&127)<<shift;shift+=7}while(b&128);
  return n;
 }
 const signed=n=>(n>>1)^-(n&1);
 const mid=(a,b)=>[(a[0]+b[0])/2,(a[1]+b[1])/2,true];
 const advance=read();
 while(pos<bytes.length){
  const raw=[],points=[],line=[];
  for(let n=read();n>0;n--){
   const value=read();
   x+=signed(value>>1);y+=signed(read());
   raw.push([x,y,value&1]);
  }
  raw.forEach((a,i)=>{
   const b=raw[(i+1)%raw.length];
   points.push(a);
   if(!a[2]&&!b[2])points.push(mid(a,b));
  });
  for(let i=0;i<points.length;i++){
   const b=points[i];
   if(b[2]){line.push(b.slice(0,2));continue}
   const a=points[(i+points.length-1)%points.length],c=points[(i+1)%points.length];
   const steps=Math.min(16,Math.ceil(Math.sqrt(Math.hypot(a[0]-2*b[0]+c[0],a[1]-2*b[1]+c[1])/4)));
   for(let j=1;j<steps;j++){
    const t=j/steps,u=1-t;
    line.push([0,1].map(k=>u*u*a[k]+2*u*t*b[k]+t*t*c[k]));
   }
  }
  if(line.length>=3)paths.push(line);
 }
 return {advance,paths};
}

export function afNameArt(s){
 const face=Object.hasOwn(afGlyphs,s.font)?afGlyphs[s.font]:null;
 const name=String(s.text||'').normalize('NFC').replaceAll('’',"'").trim();
 const paths=[],invalid=error=>({name:'Etiqueta',paths:[],example:false,error});
 if(!face||name.length>24||!/[a-zÀ-ÿ0-9]/i.test(name))return invalid('Digite um nome com até 24 caracteres.');
 let x=0,left=Infinity,right=-Infinity,top=-Infinity,bottom=Infinity;
 for(const ch of name){
  if(!Object.hasOwn(face,ch))return invalid('Use letras, números, espaço, ponto, hífen, apóstrofo, + ou &.');
  const glyph=afGlyph(face[ch]);
  for(const line of glyph.paths)paths.push(line.map(([u,v])=>{
   left=Math.min(left,x+u);right=Math.max(right,x+u);top=Math.max(top,v);bottom=Math.min(bottom,v);
   return [x+u,v];
  }));
  x+=glyph.advance;
 }
 const span=Math.max(right-left,top-bottom),cx=(left+right)/2,cy=(top+bottom)/2;
 const center=n=>Math.round((.5+n/span)*1e6)/1e6;
 return {name,example:false,paths:paths.map(line=>line.map(([a,b])=>[center(a-cx),center(cy-b)]))};
}

export function buildPencil({CrossSection:C},{settings:s,paths},part){
 const owned=[],own=x=>{owned.push(x);return x};
 if(!s||!['round','hex'].includes(s.profile))throw Error('Escolha o formato do encaixe.');
 for(const [key,min,max] of [['diameter',4,22],['clearance',0,1],['wall',1.2,3],['size',4,14],['relief',.4,2]]){
  if(!Number.isFinite(s[key])||s[key]<min||s[key]>max)throw Error('Confira as medidas da etiqueta.');
 }
 if(!paths?.length)throw Error('Confira o nome e a fonte da etiqueta.');
 try{
  const letters=own(new C(paths.map(line=>line.map(([x,y])=>[x,1-y])),'NonZero'));
  if(letters.isEmpty())throw Error('Digite outro nome.');
  const {min,max}=letters.bounds();
  const scale=Math.min(110/(max[0]-min[0]),s.size/(max[1]-min[1]));
  const width=(max[0]-min[0])*scale,height=(max[1]-min[1])*scale;
  if(height<3)throw Error('Encurte o nome ou escolha uma fonte mais estreita.');
  const raised=own(own(letters.translate([-(max[0]+min[0])/2,-(max[1]+min[1])/2])).scale(scale));
  // A folga é diametral. No hexágono o diâmetro útil é a distância entre faces.
  const bore=s.diameter+s.clearance,n=s.profile==='hex'?6:96;
  const radius=bore/(2*Math.cos(Math.PI/n)),z=bore+2*s.wall;
  const length=Math.max(16,width+5),depth=Math.max(2*(radius+s.wall),height+4);
  const bevel=1;
  // Seção no plano (-Z,Y). A extrusão gira para o eixo X, aberta nas duas pontas.
  const hole=own(new C([Array.from({length:n},(_,i)=>{
   const angle=2*Math.PI*i/n;
   return [-radius*Math.sin(angle),radius*Math.cos(angle)];
  })],'NonZero'));
  const stock=own(own(C.square([z-2*bevel,depth-2*bevel],true)).offset(bevel,'Round',2,48));
  const tube=own(own(stock.subtract(hole)).extrude(length));
  const body=own(own(tube.rotate([0,90,0])).translate([-length/2,0,z/2]));
  const text=own(own(raised.extrude(s.relief+.04)).translate([0,0,z-.04]));
  const mesh=part(own(own(body.add(text)).simplify(.0001)),'Etiqueta','etiqueta',own);
  mesh.plateZ=z;
  mesh.layerZ=z+s.relief;
  return {parts:[mesh],info:{bore,height,length,depth,z},warnings:height<s.size-.01?
   ['Altura do nome ajustada para '+height.toFixed(1).replace('.',',')+' mm para caber na etiqueta.']:[]};
 }finally{for(const item of owned.reverse())item.delete()}
}

function afPencilUpdate(model,update){
 const settings=update(model.settings);
 if(model.generator!==afPencil.id||settings.text===model.settings.text&&settings.font===model.settings.font)
  return {...model,settings};
 return {...model,settings,art:afNameArt(settings)};
}

function afPencilBadge(h,s,art){
 const paths=art.paths.map(line=>'M'+line.map(([x,y])=>(x*1000).toFixed(2)+' '+(y*1000).toFixed(2)).join('L')+'Z').join('');
 const y=art.paths.reduce((min,line)=>line.reduce((n,p)=>Math.min(n,p[1]*1000),min),500)-5;
 const hex=s.profile==='hex';
 const bore=(s.diameter+s.clearance).toFixed(1).replace('.',',')+' mm';
 return h('section',{className:'af-pencil-badge'},
  art.error?h('p',{className:'form-error',role:'alert'},art.error):
   h('svg',{viewBox:'-15 '+y+' 1030 '+(1010-2*y),preserveAspectRatio:'xMidYMid meet',role:'img','aria-label':'Nome em relevo',style:{background:s.plateColor}},
    h('path',{d:paths,fill:s.reliefColor})),
  h('div',null,h('span',null,hex?'Sextavado · entre faces':'Redondo · diâmetro'),h('strong',null,'Furo final de '+bore)));
}

function afPencilFields(h,tab,s,b,change,Select,Toggle){
 if(tab==='cores')return afMiniFields(h,tab,s,b,change,Select,Toggle);
 const grid=(...children)=>h('div',{className:'field-grid'},...children);
 const hint=text=>h('p',{className:'field-hint'},text);
 const choose=(key,label,options)=>h(Select,{label,value:s[key],options,onChange:change(key)});
 const hex=s.profile==='hex';
 const measure=(s.diameter+s.clearance).toFixed(1).replace('.',',');
 const side=hex?'M10 34L25 8H55L70 34L55 60H25Z':'M40 8a26 26 0 1 0 0 52a26 26 0 1 0 0-52';
 return h('div',null,
  h('div',{className:'fields af-mini-fields','data-section':'medidas',hidden:tab!=='medidas'},
   h('label',{className:'field'},h('span',null,'Nome na etiqueta'),
    h('input',{className:'af-pencil-text',type:'text',autoComplete:'off',maxLength:24,required:true,
     value:s.text,placeholder:'Ex. João Pedro',onChange:e=>change('text')(e.target.value)})),
   choose('font','Fonte',Object.keys(afGlyphs).map(key=>[key,key])),
   grid(b('size','Altura do nome',4,14,.5),b('relief','Relevo',.4,2,.1)),
   hint('A etiqueta acompanha o nome até 115 mm de comprimento. Confira o furo na aba Encaixe.'),
   h('details',{className:'af-assembly'},h('summary',null,'Como imprimir e encaixar'),
    h('ol',null,h('li',null,'Meça o corpo do lápis ou da caneta com um paquímetro. Confira se a etiqueta passa pela ponta.'),
     h('li',null,'Imprima com as letras para cima. Confira a ponte sobre o furo no fatiador e evite suportes presos no canal.'),
     h('li',null,'Teste uma peça antes de imprimir em série. Se apertar, aumente a folga em 0,1 mm.'))),
   hint('No projeto avulso, finalize o nome e a fonte antes da compra. Depois, você ainda pode ajustar o encaixe e as cores.'),
   h('a',{href:'/estudio-3d/fontes-lapis.txt',target:'_blank',rel:'noopener',className:'field-hint'},'Créditos e licenças das fontes')),
  h('div',{className:'fields af-mini-fields','data-section':'peca',hidden:tab!=='peca'},
   choose('profile','Formato do furo',[['round','Redondo'],['hex','Sextavado']]),
   h('div',{className:'af-bore-guide'},
    h('svg',{viewBox:'0 0 80 68',width:74,'aria-hidden':true},
     h('path',{d:side,fill:'#daf0ff',stroke:'#1261aa',strokeWidth:2}),
     h('path',{d:'M40 9V59M35 15L40 9L45 15M35 53L40 59L45 53',stroke:'#005098',strokeWidth:2,fill:'none'})),
    hint(hex?'Meça de uma face plana à face oposta, sem incluir as pontas.':'Meça o diâmetro externo no trecho onde a etiqueta vai ficar.')),
   grid(b('diameter',hex?'Entre faces':'Diâmetro do furo',4,22,.1),b('clearance','Folga total',0,1,.1)),
   h('strong',{'aria-live':'polite'},'Furo com folga • '+measure+' mm'),
   hint('A folga é somada uma vez à medida. Para definir o furo exato, use folga zero.'),
   b('wall','Parede mínima',1.2,3,.1)));
}

function afPencilInfo(h,model){
 const p=model.parts[0];
 const mm=v=>v.toFixed(1).replace('.',',');
 const item=(label,value)=>h('div',null,h('small',null,label),h('strong',null,value));
 return h('div',{className:'af-si-info af-mini-info',role:'status'},
  h('div',{className:'af-si-summary'},
   item('Furo final',mm(model.info.bore)+' mm'),
   item('Comprimento × largura × altura',[p.width,p.depth,p.height].map(mm).join(' × ')+' mm'),
   item('Início do relevo',mm(p.plateZ)+' mm')));
}

export const pencilCSS=String.raw`
.af-products{max-width:100%}
.af-products button{padding:10px 12px}
.af-pencil-text{width:100%;box-sizing:border-box;min-height:42px;padding:8px 12px;border:1px solid #bbd8f2;border-radius:8px;background:white;color:#133c63;font:inherit;font-size:16px}
.af-pencil-text:focus{outline:2px solid #0877cc;outline-offset:2px}
.af-pencil-badge{padding:16px;display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:12px;border-bottom:1px solid #d4e6f6}
.af-pencil-badge svg{width:100%;height:68px;padding:7px 10px;box-sizing:border-box;border-radius:12px}
.af-pencil-badge span,.af-pencil-badge strong{display:block;color:#31556f;font-size:12px;line-height:1.6}
.af-pencil-badge strong{color:#005ca8;font-size:14px}
.af-bore-guide{display:flex;align-items:center;gap:12px}
.af-bore-guide svg{flex:none}
@media(min-width:981px) and (max-width:1130px){.af-products button{font-size:13px;padding:10px 6px}}
@media(min-width:581px) and (max-width:980px){.af-products{grid-template-columns:repeat(5,minmax(0,1fr))}.af-products button{flex-direction:column;padding:8px 3px}}
@media(max-width:580px){.af-products button{padding:8px 6px}.af-products button:last-child{grid-column:1/-1;justify-content:center}}
`;

export function pencilClient(){
 return 'import {glyphs as afGlyphs} from "/estudio-3d/fontes-lapis-v1.js";\nconst afPencil='+JSON.stringify(pencil)+
  ',afGlyph='+afGlyph.toString()+',afNameArt='+afNameArt.toString()+',afPencilUpdate='+afPencilUpdate.toString()+
  ',afPencilInfo='+afPencilInfo.toString()+',afPencilBadge='+afPencilBadge.toString()+',afPencilFields='+afPencilFields.toString()+';\n';
}
