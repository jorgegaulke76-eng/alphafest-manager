import {glyphs as afGlyphs} from './fontes.mjs';

export const pencil={
 id:'etiqueta-lapis',title:'Etiqueta para lápis e caneta',
 description:'Personalize o nome em relevo e ajuste o furo para a peça deslizar pelo lápis ou pela caneta.',
 parts:[{id:'etiqueta',name:'Etiqueta'}],
 defaults:{text:'Sofia',font:'Fredoka',letterStyle:'straight',intensity:60,letterSpacing:0,style:'classic',border:1.8,profile:'round',diameter:7,clearance:.2,wall:1.6,
  size:8,relief:1,plateColor:'#1556b8',reliefColor:'#ffdf61'}
};

export const keychain={
 id:'chaveiro-nome',title:'Chaveiro com nome',
 description:'Crie um chaveiro com letras em relevo e furo reforçado para a argola.',
 parts:[{id:'chaveiro',name:'Chaveiro'}],
 defaults:{text:'Sofia',font:'Fredoka',letterStyle:'straight',intensity:60,letterSpacing:0,
  style:'outline',border:2,size:12,relief:1,plate:3,diameter:4,ringSide:'left',ringWall:2,
  plateColor:'#1556b8',reliefColor:'#ffdf61'}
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

// As letras são posicionadas antes da normalização do desenho. Cada caractere
// mantém seus vazados, acentos e pontos na mesma transformação rígida.
function afLetterLayout(glyphs,s){
 const style=s.letterStyle??'straight';
 const amount=Math.min(1,Math.max(.1,(s.intensity??60)/100));
 const visible=glyphs.filter(g=>g.drawable);
 const em=Math.max(...visible.map(g=>g.top))-Math.min(...visible.map(g=>g.bottom));
 if(!visible.length||!(em>0))throw Error('Nome sem letras visíveis.');
 const items=[];
 let x=0,last=-Infinity,i=0,left=Infinity,right=-Infinity,top=-Infinity,bottom=Infinity;
 for(const g of glyphs){
  if(!g.drawable){x+=g.advance;continue}
  const side=i%2===0?1:-1,phase=.45+i*Math.PI/2.6;
  let dy=0,angle=0;
  if(style==='alternate')dy=side*amount*em*.265;
  if(style==='wave')dy=amount*em*.335*Math.sin(phase);
  if(style==='dance'){angle=side*amount*Math.PI/11;dy=side*amount*em*.085}
  const c=Math.cos(angle),d=Math.sin(angle),cx=(g.x0+g.x1)/2,cy=(g.top+g.bottom)/2;
  const halfX=((g.x1-g.x0)*c+(g.top-g.bottom)*Math.abs(d))/2;
  const halfY=((g.top-g.bottom)*c+(g.x1-g.x0)*Math.abs(d))/2;
  // Mantém distância entre letras em fontes cursivas ou inclinadas.
  if(style!=='straight')x=Math.max(x,last+em*.042+halfX-cx);
  if(i>0)x+=em*(s.letterSpacing??0)/100;
  const tx=x+cx-c*cx+d*cy,ty=cy+dy-d*cx-c*cy;
  items.push({g,c,d,tx,ty});
  last=x+cx+halfX;
  left=Math.min(left,x+cx-halfX);right=Math.max(right,last);
  top=Math.max(top,cy+dy+halfY);bottom=Math.min(bottom,cy+dy-halfY);
  x+=g.advance;i++;
 }
 return {items,left,right,top,bottom};
}

function afStyledPaths(face,name,s){
 const glyphs=Array.from(name,ch=>{
  const g=afGlyph(face[ch]),points=g.paths.flat();
  if(!points.length)return {advance:g.advance,drawable:false};
  const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
  return {...g,drawable:true,x0:Math.min(...xs),x1:Math.max(...xs),bottom:Math.min(...ys),top:Math.max(...ys)};
 });
 const {items}=afLetterLayout(glyphs,s);
 return items.flatMap(({g,c,d,tx,ty})=>g.paths.map(line=>line.map(([u,v])=>[u*c-v*d+tx,u*d+v*c+ty])));
}

function afDrawLocalLetters(canvas,ctx,name,s,useFont){
 const chars=typeof Intl.Segmenter==='function'?
  Array.from(new Intl.Segmenter('pt-BR',{granularity:'grapheme'}).segment(name),x=>x.segment):Array.from(name);
 const glyphs=chars.map(ch=>{
  const m=ctx.measureText(ch);
  return {ch,advance:m.width,drawable:!!ch.trim(),x0:-m.actualBoundingBoxLeft,x1:m.actualBoundingBoxRight,
   bottom:-m.actualBoundingBoxDescent,top:m.actualBoundingBoxAscent};
 });
 const {items,left,right,top,bottom}=afLetterLayout(glyphs,s);
 const k=Math.min(1,3000/(right-left),640/(top-bottom));
 if(!Number.isFinite(k)||k<1/6)throw Error();
 canvas.width=Math.ceil((right-left)*k)+16;canvas.height=Math.ceil((top-bottom)*k)+16;
 useFont(240);
 for(const {g,c,d,tx,ty} of items){
  ctx.setTransform(k*c,-k*d,k*d,k*c,8+(tx-left)*k,8+(top-ty)*k);
  ctx.fillText(g.ch,0,0);
 }
 ctx.resetTransform();
}


// A fonte permanece no navegador. O projeto guarda somente os contornos do nome e a identificação da fonte.
function afLocalArt(name,key,s){
 const invalid=error=>({name:'Etiqueta',paths:[],example:false,error});
 const family=afLocalFaces.get(key);
 if(!family)return invalid('Selecione a fonte do computador novamente para editar o nome.');
 try{
  const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d',{willReadFrequently:true});
  const useFont=px=>{ctx.font=px+'px "'+family+'"';ctx.textBaseline='alphabetic';ctx.direction='ltr'};
  useFont(240);
  if(s.letterSpacing||(s.letterStyle&&s.letterStyle!=='straight')){
   afDrawLocalLetters(canvas,ctx,name,s,useFont);
  }else{
   const m=ctx.measureText(name);
   const px=Math.floor(240*Math.min(1,3000/Math.max(1,m.actualBoundingBoxLeft+m.actualBoundingBoxRight),
    640/Math.max(1,m.actualBoundingBoxAscent+m.actualBoundingBoxDescent)));
   if(px<40)throw Error();
   useFont(px);
   const box=ctx.measureText(name);
   const width=Math.ceil(box.actualBoundingBoxLeft+box.actualBoundingBoxRight)+16;
   const height=Math.ceil(box.actualBoundingBoxAscent+box.actualBoundingBoxDescent)+16;
   if(!(width>16&&width<=3200&&height>16&&height<=720))throw Error();
   canvas.width=width;canvas.height=height;useFont(px);
   ctx.fillText(name,8+box.actualBoundingBoxLeft,8+box.actualBoundingBoxAscent);
  }
  const {width,height}=canvas;
  const paths=ox(ctx.getImageData(0,0,width,height),127,false).map(line=>{
   // Remove degraus de um pixel e mantém o sentido dos vazados.
   const eps=1.25/Math.max(width-16,height-16),k=Math.floor(line.length/2);
   const loop=sx(line.slice(0,k+1),eps).slice(0,-1).concat(sx([...line.slice(k),line[0]],eps).slice(0,-1));
   return loop.map(pt=>pt.map(v=>Math.round(v*1e6)/1e6));
  }).filter(loop=>loop.length>2);
  if(!paths.length||paths.flat().length>12000)throw Error();
  return {name,paths,example:false};
 }catch{return invalid('Não foi possível traçar o nome. Tente outra fonte ou um texto mais curto.')}
}

function afFontPicker({value,change,Select}){
 const h=w.createElement;
 const [list,setList]=Qt.useState(null),[message,tell]=Qt.useState(''),[busy,wait]=Qt.useState(false);
 const [filter,search]=Qt.useState(''),active=Qt.useRef(true),file=Qt.useRef(null);
 Qt.useEffect(()=>{active.current=true;return ()=>{active.current=false}},[]);
 const options=Object.keys(afGlyphs).map(k=>[k,k]);
 for(const key of afLocalFaces.keys())options.push([key,key.slice(6)+' · local']);
 const missing=String(value).startsWith('local:')&&!afLocalFaces.has(value);
 if(missing)options.push([value,value.slice(6)+' · salva']);
 const canList=window.isSecureContext&&typeof window.queryLocalFonts==='function';
 async function ask(){
  tell('');wait(true);
  try{
   const entries=await window.queryLocalFonts();
   if(!active.current)return;
   setList(entries.sort((a,b)=>a.fullName.localeCompare(b.fullName,'pt-BR')));
   if(!entries.length)tell('Nenhuma fonte disponível. Escolha um arquivo TTF ou OTF.');
  }catch{tell('Sem acesso às fontes instaladas. Você pode escolher um arquivo TTF ou OTF.')}
  finally{if(active.current)wait(false)}
 }
 async function load(source,label){
  if(!source)return;
  wait(true);tell('');
  try{
   const blob=typeof source.blob==='function'?await source.blob():source;
   if(!blob.size||blob.size>16*1024*1024)throw Error();
   const data=await blob.arrayBuffer(),signature=new DataView(data).getUint32(0);
   if(![0x00010000,0x4f54544f,0x74727565].includes(signature))throw Error();
   const family='afLocal'+crypto.randomUUID().replaceAll('-','');
   const face=await new FontFace(family,data).load();
   if(!active.current)return;
   const base='local:'+label.trim().slice(0,75);
   let key=base,copy=1;
   while(afLocalFaces.has(key))key=base+' ('+(++copy)+')';
   document.fonts.add(face);afLocalFaces.set(key,family);
   change(key);tell('Fonte pronta. Confira o nome antes de gerar a etiqueta.');
  }catch{if(active.current)tell('Fonte incompatível. Tente outro arquivo TTF ou OTF de até 16 MB.')}
  finally{if(active.current)wait(false)}
 }
 const filtered=list?.filter(f=>f.fullName.toLowerCase().includes(filter.trim().toLowerCase()));
 return h('div',{className:'af-font-picker'},
  h(Select,{label:'Fonte',value,options,onChange:change}),
  missing&&h('p',{className:'field-hint'},'O desenho foi preservado. Para editar as letras, selecione a fonte novamente.'),
  h('details',{className:'af-font-local',open:missing||undefined},
   h('summary',null,'Fontes do computador'),
   h('p',{className:'field-hint'},'O arquivo fica neste dispositivo. Use fontes autorizadas para o seu projeto.'),
   canList&&!list?.length&&h('button',{type:'button',disabled:busy,onClick:ask},'Usar fontes instaladas'),
   !canList&&h('p',{className:'field-hint'},'Para listar fontes instaladas, use Chrome ou Edge no computador.'),
   !!list?.length&&h('div',{className:'af-font-list'},
    h('input',{type:'search',className:'af-pencil-text','aria-label':'Buscar fonte instalada',placeholder:'Buscar fonte instalada',
     value:filter,onChange:e=>search(e.target.value),onKeyDown:e=>{if(e.key==='Enter')e.preventDefault()}}),
    h('label',{className:'field'},h('span',null,'Fontes instaladas'),
     h('select',{'aria-label':'Fontes instaladas',disabled:busy,value:'',onChange:e=>{
      const font=filtered[Number(e.target.value)];if(font)load(font,font.fullName);
     }},h('option',{value:'',disabled:true},filtered.length?'Escolha uma fonte ('+filtered.length+')':'Nenhuma fonte encontrada'),
      filtered.map((font,i)=>h('option',{key:font.postscriptName,value:String(i)},font.fullName))))),
   h('input',{ref:file,type:'file',hidden:true,accept:'.ttf,.otf','aria-label':'Arquivo de fonte',
    onChange:e=>{const f=e.target.files?.[0];e.target.value='';if(f)load(f,f.name.replace(/\.(ttf|otf)$/i,''))}}),
   h('button',{type:'button',disabled:busy,onClick:()=>file.current?.click()},'Escolher arquivo TTF ou OTF'),
   h('span',{role:'status',className:'field-hint'},busy?'Lendo fontes…':message)));
}

function afLetterSpacing(h,s,change){
 const value=s.letterSpacing??0;
 const disabled=String(s.font).startsWith('local:')&&!afLocalFaces.has(s.font);
 const label='Espaçamento entre letras';
 return h('div',{className:'af-spacing'},
  h('label',{className:'range-field'},
   h('span',null,label,h('output',null,(value>0?'+':'')+value+'%')),
   h('input',{type:'range','aria-label':label,min:-10,max:50,step:1,value,disabled,
    onChange:event=>change('letterSpacing')(Number(event.target.value))})),
  h('button',{type:'button',disabled:disabled||value===0,onClick:()=>change('letterSpacing')(0)},'Restaurar espaçamento'));
}

function afLetterPicker(h,s,change){
 const style=s.letterStyle||'straight',amount=s.intensity??60;
 const missing=String(s.font).startsWith('local:')&&!afLocalFaces.has(s.font);
 const options=[['straight','Alinhadas'],['alternate','Intercaladas'],['wave','Onda'],['dance','Dançantes']];
 function tile([id,label]){
  if(!afLetterSamples.has(id)){
   const {paths}=afNameArt({font:'Fredoka',text:'Abcd',letterStyle:id,intensity:95});
   const shape=paths.map(line=>'M'+line.map(([x,y])=>Math.round(x*1000)+' '+Math.round(y*1000)).join('L')+'Z').join('');
   afLetterSamples.set(id,shape);
  }
  return h('button',{key:id,type:'button','aria-pressed':style===id,disabled:missing,
   onClick:()=>change('letterStyle')(id)},
   h('svg',{viewBox:'-10 200 1020 600',width:44,height:26,'aria-hidden':true},
    h('path',{d:afLetterSamples.get(id),fill:'currentColor'})),label);
 }
 return h('div',{className:'af-letter-picker'},
  h('div',{className:'af-shape-picker',role:'group','aria-label':'Estilo das letras'},
   h('strong',null,'Estilo das letras'),...options.map(tile)),
  style!=='straight'&&h('label',{className:'range-field'},
   h('span',null,'Intensidade ',h('output',null,amount+'%')),
   h('input',{type:'range',min:10,max:100,step:5,value:amount,disabled:missing,'aria-label':'Intensidade das letras',
    onChange:e=>change('intensity')(Number(e.target.value))})));
}


function afShapes(h,s,change,ring){
 const label=ring?'Formato do chaveiro':'Formato da etiqueta';
 const tile=(value,label,d)=>h('button',{type:'button','aria-pressed':s.style===value,onClick:()=>change('style')(value)},
  h('svg',{viewBox:'0 0 46 26',width:44,height:26,'aria-hidden':true},
   h('path',{d,stroke:'currentColor',strokeWidth:1.55,fill:'currentColor',fillOpacity:.09,strokeLinejoin:'round'}),
   h('text',{x:23,y:18,fontSize:14,fontWeight:800,textAnchor:'middle',fill:'currentColor'},'Ab')),label);
 return h('div',{className:'af-shape-picker',role:'group','aria-label':label},
  h('strong',null,label),
  tile('classic','Clássica','M5 3H41Q44 3 44 6V20Q44 23 41 23H5Q2 23 2 20V6Q2 3 5 3Z'),
  tile('outline','Contorno','M10 16 14 5Q16 1 21 4Q28 0 30 6L31 8Q39 9 36 18Q34 24 24 21Q21 24 17 21Q7 25 10 16Z'),
  tile('capsule','Cápsula','M12 3H34A10 10 0 0 1 34 23H12A10 10 0 0 1 12 3Z'),
  tile('cloud','Nuvem','M9 8Q10 1 18 5Q23 -1 28 5Q36 1 37 8Q48 12 38 19Q36 25 28 21Q22 27 17 21Q9 25 8 19Q-2 12 9 8Z'));
}


export function afNameArt(s){
 const face=Object.hasOwn(afGlyphs,s.font)?afGlyphs[s.font]:null;
 const name=String(s.text||'').normalize('NFC').replaceAll('’',"'").trim();
 const invalid=error=>({name:'Etiqueta',paths:[],example:false,error});
 if(name.length>24||!/[a-zÀ-ÿ0-9]/i.test(name))return invalid('Digite um nome com até 24 caracteres.');
 const style=s.letterStyle??'straight';
 if(!Number.isFinite(s.letterSpacing??0)||s.letterSpacing< -10||s.letterSpacing>50)
  return invalid('O espaçamento deve ficar entre −10% e 50%.');
 if(!['straight','alternate','wave','dance'].includes(style)||
   (style!=='straight'&&(!Number.isFinite(s.intensity??60)||s.intensity<10||s.intensity>100)))return invalid('Revise o estilo das letras.');
 if(!face){
  if(String(s.font).startsWith('local:')&&typeof document!=='undefined')return afLocalArt(name,s.font,s);
  return invalid('Escolha uma fonte disponível.');
 }
 if(Array.from(name).some(ch=>!Object.hasOwn(face,ch)))
  return invalid('Use letras, números, espaço, ponto, hífen, apóstrofo, + ou &.');
 let paths=[];
 if(style==='straight'&&!s.letterSpacing){
  // Preserva exatamente os contornos dos projetos anteriores, inclusive avulsos.
  let x=0;
  for(const ch of name){
   const glyph=afGlyph(face[ch]);
   for(const line of glyph.paths)paths.push(line.map(([u,v])=>[x+u,v]));
   x+=glyph.advance;
  }
 }else paths=afStyledPaths(face,name,s);
 let left=Infinity,right=-Infinity,top=-Infinity,bottom=Infinity;
 for(const line of paths)for(const [x,y] of line){
  left=Math.min(left,x);right=Math.max(right,x);top=Math.max(top,y);bottom=Math.min(bottom,y);
 }
 const span=Math.max(right-left,top-bottom),cx=(left+right)/2,cy=(top+bottom)/2;
 const center=n=>Math.round((.5+n/span)*1e6)/1e6;
 return {name,example:false,paths:paths.map(line=>line.map(([a,b])=>[center(a-cx),center(cy-b)]))};
}

export function buildPencil({CrossSection:C},{settings:s,paths},part,keychain=false){
 const owned=[],own=x=>{owned.push(x);return x};
 if(!s||!['classic','outline','capsule','cloud'].includes(s.style??'classic'))throw Error('Confira o formato da peça.');
 const style=s.style??'classic',product=keychain?'do chaveiro':'da etiqueta';
 if(keychain){
  if(!['left','right','top'].includes(s.ringSide))throw Error('Escolha a posição da argola.');
 }else if(!['round','hex'].includes(s.profile))throw Error('Escolha o formato do encaixe.');
 const limits=keychain?[['diameter',2,8],['plate',2,5],['ringWall',1.6,3.5],['size',4,20]]:
  [['diameter',4,22],['clearance',0,1],['wall',1.2,3],['size',4,14]];
 if(keychain||style!=='classic')limits.push(['border',.8,4]);
 for(const [key,min,max] of [...limits,['relief',.4,2]]){
  if(!Number.isFinite(s[key])||s[key]<min||s[key]>max)throw Error('Confira as medidas '+product+'.');
 }
 if(!paths?.length)throw Error('Confira o nome e a fonte '+product+'.');
 try{
  const letters=own(new C(paths.map(line=>line.map(([x,y])=>[x,1-y])),'NonZero'));
  if(letters.isEmpty())throw Error('Digite outro nome.');
  const {min,max}=letters.bounds();
  const scale=Math.min(110/(max[0]-min[0]),s.size/(max[1]-min[1]));
  const width=(max[0]-min[0])*scale,height=(max[1]-min[1])*scale;
  if(height<3)throw Error('Encurte o nome ou escolha uma fonte mais estreita.');
  const raised=own(own(letters.translate([-(max[0]+min[0])/2,-(max[1]+min[1])/2])).scale(scale));
  // A folga é diametral. No hexágono o diâmetro útil é a distância entre faces.
  const bore=keychain?s.diameter:s.diameter+s.clearance,n=!keychain&&s.profile==='hex'?6:96;
  const radius=bore/(2*Math.cos(Math.PI/n)),z=keychain?s.plate:bore+2*s.wall;
  // Uma única extrusão da silhueta, perfurada de ponta a ponta.
  const classic=style==='classic',edge=s.border,plateZ=z;
  const depth=keychain?height:2*(radius+s.wall);
  const length=Math.max(16,width+5);
  const across=(shape,len)=>own(own(own(shape.extrude(len)).rotate([0,90,0])).translate([-len/2,0,z/2]));
  const offset=(a,d)=>own(a.offset(d,'Round',2,48));
  const box=(w,h)=>own(C.square([w,h],true));
  const circle=(x,y,r)=>own(own(C.circle(r,48)).translate([x,y]));
  // Seção no plano (-Z,Y). A extrusão gira para o eixo X, aberta nas duas pontas.
  const hole=own(new C([Array.from({length:n},(_,i)=>{
   const angle=2*Math.PI*i/n;
   return [-radius*Math.sin(angle),radius*Math.cos(angle)];
  })],'NonZero'));
  const outer=a=>own(new C(a.toPolygons().filter(ring=>ring.reduce((sum,[x,y],i)=>{
   const [u,v]=ring[(i+1)%ring.length];
   return sum+x*v-y*u;
  },0)>0),'NonZero'));
  function outline(){
   const border=outer(offset(outer(raised),edge));
   if(keychain)return joinLetters(border);
   // Preserva o desenho em volta do texto e estende as curvas até além da parede do canal.
   const scaleY=Math.max(1,(depth+2*edge+height*.25)/(height+2*edge));
   const spread=own(border.scale([1,scaleY]));
   const span=Math.max(10,width+2*edge);
   const corner=Math.min(1.6,depth/5,span/6);
   const core=offset(box(span-2*corner,depth-2*corner),corner);
   const base=outer(own(own(core.add(border)).add(spread)));
   return joinLetters(base);
  }
  function joinLetters(base){
   // Acentos, pontos e nomes compostos ganham pontes nas bordas mais próximas.
   const loops=own(base.simplify(.04)).toPolygons();
   if(loops.length>90)throw Error('Use uma fonte com menos detalhes.');
   let profile=base;
   const links=[];
   for(let i=0;i<loops.length;i++)for(let j=0;j<i;j++){
    let best=Infinity,p,q;
    for(const a of loops[i])for(const b of loops[j]){
     const d=(a[0]-b[0])**2+(a[1]-b[1])**2;
     if(d<best){best=d;p=a;q=b}
    }
    links.push({i,j,p,q,best});
   }
   const group=loops.map((_,i)=>i);
   for(const {i,j,p,q} of links.sort((a,b)=>a.best-b.best)){
    if(group[i]===group[j])continue;
    const r=keychain?Math.max(1.25,Math.min(edge,2)):Math.min(1.4,edge);
    const bridge=own(own(circle(...p,r).add(circle(...q,r))).hull());
    profile=own(profile.add(bridge));
    const old=group[j];
    for(let k=0;k<group.length;k++)if(group[k]===old)group[k]=group[i];
   }
   return outer(offset(offset(profile,.34),-.34));
  }
  function footprint(){
   if(style==='outline')return outline();
   if(style==='capsule'){
    const r=Math.max(height,depth)/2+edge;
    // O trecho reto tem a largura da arte para não cortar as quinas das letras.
    return own(own(circle(-width/2,0,r).add(circle(width/2,0,r))).hull());
   }
   const d=Math.max(height,depth*1.16);
   const r=d*.31+edge,dy=d*.19;
   let cloud=box(width,d);
   const steps=Math.max(1,Math.ceil(width/(r*1.18)));
   for(let j=0;j<=steps;j++)for(const sign of [-1,1])
    cloud=own(cloud.add(circle(width*(j/steps-.5),sign*dy,r)));
   return offset(offset(cloud,.45),-.45);
  }
  function keychainBase(){
   const flat=classic?offset(box(width,height),edge):footprint();
   // A abertura fica fora da caixa das letras. A alça alcança a silhueta
   // pela borda mais próxima, inclusive em letras recuadas ou intercaladas.
   const profile=own(flat.simplify(.012)),{min,max}=profile.bounds();
   const over=radius+s.ringWall*.55;
   const center=s.ringSide==='top'?[0,max[1]+over]:
    [s.ringSide==='left'?min[0]-over:max[0]+over,0];
   let near,dist=Infinity;
   for(const loop of profile.toPolygons())for(let i=0;i<loop.length;i++){
    const [x,y]=loop[i],[u,v]=loop[(i+1)%loop.length],dx=u-x,dy=v-y;
    const f=Math.min(1,Math.max(0,((center[0]-x)*dx+(center[1]-y)*dy)/(dx*dx+dy*dy||1)));
    const p=[x+dx*f,y+dy*f],d=Math.hypot(center[0]-p[0],center[1]-p[1]);
    if(d<dist){near=p;dist=d}
   }
   if(!near)throw Error('Revise a fonte ou o contorno do chaveiro.');
   const eye=circle(...center,(radius+s.ringWall)/Math.cos(Math.PI/48));
   const foot=circle(...near,Math.min(3,s.ringWall+.65));
   const neck=own(own(eye.add(foot)).hull());
   const stock=outer(own(profile.add(neck)));
   const smooth=outer(own(offset(offset(stock,.45),-.45).simplify(.008)));
   const cut=own(smooth.subtract(own(hole.translate(center))));
   if(cut.toPolygons().length!==2)throw Error('Aumente a borda do chaveiro para unir as letras.');
   const bounds=cut.bounds();
   shift=bounds.min.map((v,i)=>-(v+bounds.max[i])/2);
   ring=center.map((v,i)=>v+shift[i]);
   return own(cut.extrude(z));
  }
  let body,shift,ring;
  if(keychain)body=keychainBase();
  else if(classic){
   const stock=offset(box(z-2,Math.max(depth,height+4)-2),1);
   body=across(own(stock.subtract(hole)),length);
  }else{
   const shape=own(footprint().simplify(.012));
   const {min,max}=shape.bounds();
   const drill=across(hole,2*Math.max(Math.abs(min[0]),Math.abs(max[0]))+4);
   body=own(own(shape.extrude(z)).subtract(drill));
  }
  const text=own(own(raised.extrude(s.relief+.04)).translate([0,0,plateZ-.04]));
  const solid=own(body.add(text));
  const centered=keychain?own(solid.translate([...shift,0])):solid;
  const mesh=part(own(centered.simplify(.0001)),keychain?'Chaveiro':'Etiqueta',keychain?'chaveiro':'etiqueta',own);
  mesh.plateZ=plateZ;
  mesh.layerZ=plateZ+s.relief;
  const warnings=[];
  if(height<s.size-.01)warnings.push('Altura do nome ajustada para '+height.toFixed(1).replace('.',',')+' mm para caber na peça.');
  return {parts:[mesh],info:{bore,height,length:mesh.width,depth:mesh.depth,z,ring},warnings};
 }finally{for(const item of owned.reverse())item.delete()}
}

function afNameProduct(id){return id===afPencil.id||id===afKeychain.id||id===afGlass.id}

function afPencilUpdate(model,update){
 const settings=update(model.settings);
 const novosText=['topo-bolo','cortador-letras','suporte-celular','placa-qr-pix'].includes(model.generator);
 if((!afNameProduct(model.generator)&&!novosText)||['text','age','font','letterStyle','intensity','letterSpacing'].every(k=>settings[k]===model.settings[k]))
  return {...model,settings};
 return {...model,settings,art:model.generator===afGlass.id?afGlassArt(settings,afNameArt):
  novosText?afNovosArt(settings,model.generator):afNameArt(settings)};
}

function afPencilBadge(h,s,art,ring){
 if(s.clipGap!==undefined)return afGlassBadge(h,s,art);
 const paths=art.paths.map(line=>'M'+line.map(([x,y])=>(x*1000).toFixed(2)+' '+(y*1000).toFixed(2)).join('L')+'Z').join('');
 const y=art.paths.reduce((min,line)=>line.reduce((n,p)=>Math.min(n,p[1]*1000),min),500)-5;
 const hex=s.profile==='hex';
 const bore=(Number(s.diameter)+(ring?0:Number(s.clearance))).toFixed(1).replace('.',',')+' mm';
 return h('section',{className:'af-pencil-badge'},
  art.error?h('p',{className:'form-error',role:'alert'},art.error):
   h('svg',{viewBox:'-15 '+y+' 1030 '+(1010-2*y),preserveAspectRatio:'xMidYMid meet',role:'img','aria-label':'Nome em relevo',style:{background:s.plateColor}},
    h('path',{d:paths,fill:s.reliefColor})),
  h('div',null,h('span',null,ring?{left:'Argola à esquerda',right:'Argola à direita',top:'Argola no topo'}[s.ringSide]:hex?'Sextavado · entre faces':'Redondo · diâmetro'),h('strong',null,'Furo final de '+bore)));
}

function afRingFields(h,tab,s,b,change){
 const position=(id,label)=>{
  const top=id==='top',x=top?32:id==='left'?9:55,y=top?6:17;
  return h('button',{type:'button','aria-pressed':s.ringSide===id,onClick:()=>change('ringSide')(id)},
   h('svg',{viewBox:'0 0 64 32',width:60,height:32,'aria-hidden':true},
    h('rect',{x:12,y:9,width:40,height:17,rx:6,stroke:'currentColor',strokeWidth:1.4,fill:'currentColor',fillOpacity:.08}),
    h('text',{x:32,y:22,fontSize:13,fontWeight:800,textAnchor:'middle',fill:'currentColor'},'Ab'),
    h('circle',{cx:x,cy:y,r:4.3,fill:'white',stroke:'currentColor',strokeWidth:2.6})),label);
 };
 return h('div',{className:'fields af-mini-fields','data-section':'peca',hidden:tab!=='peca'},
  h('div',{className:'af-shape-picker af-ring-side',role:'group','aria-label':'Posição da argola'},
   h('strong',null,'Posição da argola'),position('left','Esquerda'),position('top','Topo'),position('right','Direita')),
  h('div',{className:'field-grid'},b('diameter','Diâmetro do furo',2,8,.1),b('ringWall','Parede da alça',1.6,3.5,.1)),
  h('p',{className:'field-hint'},'Meça a espessura do arame que passa pelo furo. Deixe uma pequena folga para a argola girar.'),
  b('plate','Espessura da base',2,5,.1),
  h('p',{className:'field-hint'},'A alça tem a mesma espessura da base. Imprima com o nome para cima e teste o encaixe da argola antes de produzir em série.'));
}

function afPencilFields(h,tab,s,b,change,Select,Toggle,ring){
 if(s.clipGap!==undefined)return afGlassFields(h,tab,s,b,change,Select,Toggle);
 if(tab==='cores')return afMiniFields(h,tab,s,b,change,Select,Toggle);
 const grid=(...children)=>h('div',{className:'field-grid'},...children);
 const hint=text=>h('p',{className:'field-hint'},text);
 const choose=(key,label,options)=>h(Select,{label,value:s[key],options,onChange:change(key)});
 const hex=s.profile==='hex';
 const measure=(Number(s.diameter)+Number(s.clearance||0)).toFixed(1).replace('.',',');
 const side=hex?'M10 34L25 8H55L70 34L55 60H25Z':'M40 8a26 26 0 1 0 0 52a26 26 0 1 0 0-52';
 return h('div',null,
  h('div',{className:'fields af-mini-fields','data-section':'medidas',hidden:tab!=='medidas'},
   h('label',{className:'field'},h('span',null,ring?'Nome no chaveiro':'Nome na etiqueta'),
    h('input',{className:'af-pencil-text',type:'text',autoComplete:'off',maxLength:24,required:true,
     disabled:String(s.font).startsWith('local:')&&!afLocalFaces.has(s.font),value:s.text,placeholder:'Ex. João Pedro',onChange:e=>change('text')(e.target.value)})),
   h(afFontPicker,{value:s.font,change:change('font'),Select}),
   afLetterPicker(h,s,change),
   afLetterSpacing(h,s,change),
   afShapes(h,s,change,ring),
   (ring||s.style!=='classic')&&b('border','Borda do corpo',.8,4,.1),
   grid(b('size','Altura do nome',4,ring?20:14,.5),b('relief','Relevo',.4,2,.1)),
   hint(ring?'Na aba Argola, escolha a posição e o diâmetro do furo e a espessura da base.':s.style==='classic'?'Ajuste o furo na aba Encaixe.':'O formato vai do fundo até o relevo. O corpo se alarga onde o furo precisa de mais parede.'),
   !ring&&h('details',{className:'af-assembly'},h('summary',null,'Como imprimir e encaixar'),
    h('ol',null,h('li',null,'Meça o corpo do lápis ou da caneta com um paquímetro. Confira se a etiqueta passa pela ponta.'),
     h('li',null,'Imprima com as letras para cima. Confira a ponte sobre o furo no fatiador e evite suportes presos no canal.'),
     h('li',null,'Teste uma peça antes de imprimir em série. Se apertar, aumente a folga em 0,1 mm.'))),
   hint('No projeto avulso, defina nome, fonte, estilo, intensidade e espaçamento antes de comprar. Depois, você ainda pode ajustar as medidas e as cores.'),
   h('a',{href:'/estudio-3d/fontes-lapis.txt',target:'_blank',rel:'noopener',className:'field-hint'},'Créditos e licenças das fontes')),
  ring?afRingFields(h,tab,s,b,change):h('div',{className:'fields af-mini-fields','data-section':'peca',hidden:tab!=='peca'},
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
 if(model.info?.glass)return afGlassInfo(h,model);
 const p=model.parts[0];
 const mm=v=>v.toFixed(1).replace('.',',');
 const item=(label,value)=>h('div',null,h('small',null,label),h('strong',null,value));
 return h('div',{className:'af-si-info af-mini-info',role:'status'},
  h('div',{className:'af-si-summary'},
   item(model.info.ring?'Furo da argola':'Furo final',mm(model.info.bore)+' mm'),
   item('Comprimento × largura × altura',[p.width,p.depth,p.height].map(mm).join(' × ')+' mm'),
   item('Início do relevo',mm(p.plateZ)+' mm')));
}

export const pencilCSS=String.raw`
.af-products{max-width:100%}
.af-products button{padding:10px 8px;gap:6px;font-size:13px}
.af-shape-picker.af-ring-side{grid-template-columns:repeat(3,minmax(0,1fr))}
.af-ring-side button{font-size:12px}
.af-pencil-text{width:100%;box-sizing:border-box;min-height:42px;padding:8px 12px;border:1px solid #bbd8f2;border-radius:8px;background:white;color:#133c63;font:inherit;font-size:16px}
.af-pencil-text:focus{outline:2px solid #0877cc;outline-offset:2px}
.af-pencil-badge{padding:16px;display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:12px;border-bottom:1px solid #d4e6f6}
.af-pencil-badge svg{width:100%;height:68px;padding:7px 10px;box-sizing:border-box;border-radius:12px}
.af-pencil-badge span,.af-pencil-badge strong{display:block;color:#31556f;font-size:12px;line-height:1.6}
.af-pencil-badge strong{color:#005ca8;font-size:14px}
.af-bore-guide{display:flex;align-items:center;gap:12px}
.af-bore-guide svg{flex:none}
.af-spacing .range-field{margin:0;display:grid;gap:4px}
.af-spacing .range-field>span{display:flex;justify-content:space-between;gap:6px}
.af-spacing input{width:100%;margin:0;accent-color:#0671c7}
.af-spacing button{background:none;border:0;padding:5px 0 0;color:#0564ac;font:inherit;font-size:12px;cursor:pointer}
.af-spacing button:disabled{color:#6e7f98;cursor:default}
.af-shape-picker{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:5px;min-width:0}
.af-shape-picker strong{grid-column:1/-1;font-size:12px}
.af-shape-picker button,.af-font-local button{border-radius:9px;border:1px solid #cadff7;color:#185386;cursor:pointer;font-family:inherit;background:white}
.af-shape-picker button{padding:6px 0 7px;font-weight:650;font-size:11px;display:flex;flex-direction:column;align-items:center;gap:3px}
.af-shape-picker button[aria-pressed=true]{background:#e7f4ff;color:#005fbf;border-color:#0078e0;box-shadow:inset 0 0 0 1px #0078e0}
.af-shape-picker button:hover,.af-font-local button:hover{background:#eef8ff}
.af-font-local{margin-top:7px;line-height:1.5}
.af-font-local summary{font-size:12px;color:#005eae;cursor:pointer;font-weight:700}
.af-font-local[open]{background:#f3f9ff;padding:10px;border-radius:9px}
.af-font-local button,.af-font-local select{width:100%;display:block;font-size:13px;font-weight:600;padding:9px;margin-top:7px}
.af-font-local select{min-width:0;border:1px solid #bbd8f2;border-radius:8px;color:#153a62;background:white}
.af-font-local input[hidden]{display:none}
.af-font-local .field-hint:not(:empty){display:block;margin:7px 0}
.af-font-picker,.af-font-list,.af-font-picker .field,.af-font-picker .select-input{min-width:0;max-width:100%}
.af-font-list{display:grid;gap:8px}
.af-letter-picker{display:grid;gap:9px;min-width:0}
.af-letter-picker .range-field{gap:5px}
.af-letter-picker button{font-size:10.5px}
.af-letter-picker button:disabled,.af-pencil-text:disabled{opacity:.68;cursor:default}
.af-shape-picker button:focus-visible{outline:2px solid #036adc;outline-offset:1px}
@media(max-width:365px){.af-shape-picker{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(min-width:981px) and (max-width:1160px){.af-products{display:grid;width:100%;grid-template-columns:repeat(6,minmax(0,1fr))}.af-products button{flex-direction:column;font-size:12px;padding:8px 3px}}
@media(min-width:581px) and (max-width:980px){.af-products{grid-template-columns:repeat(3,minmax(0,1fr))}.af-products button{flex-direction:column;padding:8px 3px}}
@media(max-width:580px){.af-products button{padding:8px 6px}.af-products button:last-child{grid-column:auto}}
`;

export function pencilClient(){
 return 'import {glyphs as afGlyphs} from "/estudio-3d/fontes-lapis-v2.js";\nconst afLocalFaces=new Map(),afLetterSamples=new Map(),afPencil='+JSON.stringify(pencil)+
  ',afKeychain='+JSON.stringify(keychain)+',afNameProduct='+afNameProduct.toString()+',afRingFields='+afRingFields.toString()+
  ',afLetterSpacing=' +afLetterSpacing.toString()+',afLetterLayout='+afLetterLayout.toString()+',afStyledPaths='+afStyledPaths.toString()+
  ',afDrawLocalLetters='+afDrawLocalLetters.toString()+',afLetterPicker='+afLetterPicker.toString()+
  ',afLocalArt='+afLocalArt.toString()+',afFontPicker='+afFontPicker.toString()+',afShapes='+afShapes.toString()+
  ',afGlyph='+afGlyph.toString()+',afNameArt='+afNameArt.toString()+',afPencilUpdate='+afPencilUpdate.toString()+
  ',afPencilInfo='+afPencilInfo.toString()+',afPencilBadge='+afPencilBadge.toString()+',afPencilFields='+afPencilFields.toString()+';\n';
}
