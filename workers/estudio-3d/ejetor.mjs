import {buildColoring,coloringClient} from './colorir.mjs';
import {buildGlass,glassClient} from './tacas.mjs';
import {buildThermo,buildDouble} from './termo.mjs';
import {buildPencil,pencilClient,pencilCSS} from './lapis.mjs';
import {miniatureCamera,buildMiniature,miniatureCSS,miniatureClient} from './miniatura.mjs';
import {buildSilicone,siliconeCSS,siliconeClient} from './silicone.mjs';
import {novosClient,novosCSS,novosModelCode} from './novos.mjs';

// Valores em milímetros. A descrição também alimenta a galeria de projetos salvos.
export const ejector={
 id:'ejetor-brigadeiro',title:'Ejetor de brigadeiro',
 description:'Corte o aplique de pasta americana, marque a arte e solte o recorte com o êmbolo.',
 parts:[{id:'cortador',name:'Cortador'},{id:'carimbo',name:'Êmbolo'},{id:'haste',name:'Haste'}],
 defaults:{form:'silhueta',size:30,wallHeight:13,wall:1.2,tip:.5,chamfer:2,grip:4,
  clearance:.35,inset:1.25,relief:.8,fit:.05,mirror:true,smoothing:.04,stroke:0}
};

// Executada no mesmo Worker de geometria do editor. Mantém a convenção de eixo Z,
// de polígonos da arte e de malha do gerador original.
export function buildEjector({CrossSection:C,Manifold:M},{settings:s,paths,example},part,area){
 const allocated=[];
 const own=x=>{allocated.push(x);return x};
 const section=(rings,rule='NonZero')=>own(new C(rings,rule));
 const difference=(a,b)=>own(a.subtract(b));
 const offset=(a,by)=>own(a.offset(by,'Round',2,48));
 const outer=a=>section(a.toPolygons().filter(ring=>area(ring)>0));
 const clean=a=>own(a.simplify(.008));
 const move=(a,by)=>own(a.translate(by));
 const lift=(a,z,h)=>move(own(a.extrude(h)),[0,0,z]);
 const scale=(a,f)=>own(a.scale(f));
 const union=list=>own(M.union(list));
 const circle=r=>own(C.circle(r,72));
 const square=side=>own(C.square([side,side],true));
 const width=a=>{
  const {min,max}=a.bounds();
  return Math.max(max[0]-min[0],max[1]-min[1]);
 };
 const center=a=>{
  const {min,max}=a.bounds();
  return [0,1].map(i=>(min[i]+max[i])/2);
 };
 const one=a=>a.toPolygons().filter(poly=>area(poly)>0).length===1;
 const error=message=>{throw Error(message)};
 for(const [name,min,max] of [
  ['size',16,65],['wallHeight',10,20],['wall',.9,2],['tip',.4,.8],['chamfer',1,3],
  ['grip',2,7],['clearance',.2,.65],['inset',.8,3],['relief',.4,1.6],
  ['fit',-.1,.2],['smoothing',0,.5],['stroke',-1.5,2]
 ]){
  if(!Number.isFinite(s[name])||s[name]<min||s[name]>max)error('Revise os ajustes do ejetor e gere as peças novamente.');
 }
 if(s.inset<s.clearance+.3)error('Deixe a margem da arte pelo menos 0,30 mm maior que a folga lateral.');
 try{
  const rings=paths.map(path=>{
   const ring=path.map(([x,y])=>[x-.5,.5-y]);
   return example&&area(ring)<0?ring.reverse():ring;
  });
  let art=section(rings,example?'NonZero':'EvenOdd');
  if(art.isEmpty()||width(art)<=0)error('A arte precisa ter um contorno fechado.');
  if(s.mirror)art=own(art.mirror([1,0]));
  art=move(art,center(art).map(x=>-x));
  art=own(scale(art,(s.size-2*s.inset)/width(art)).simplify(Math.max(.006,s.smoothing)));
  if(art.isEmpty())error('Reduza a simplificação ou aumente o tamanho do aplique.');

  // Preserva as reentrâncias. Une traços próximos sem substituir a silhueta por um círculo.
  const original=outer(art);
  let cavity=outer(offset(original,s.inset)),joined=false;
  if(!one(cavity)||!one(offset(cavity,-s.clearance))){
   for(const blend of [.6,1.2,2.4,4,6]){
    const closed=outer(offset(outer(offset(original,s.inset+blend)),-blend));
    if(one(closed)&&one(offset(closed,-s.clearance))){cavity=closed;joined=true;break}
   }
  }
  if(!one(cavity))error('A arte tem ilhas muito distantes. Aproxime as partes ou aumente a margem.');
  const factor=s.size/width(cavity),shift=center(cavity).map(x=>-x);
  cavity=clean(scale(move(cavity,shift),factor));
  art=scale(move(art,shift),factor);
  const face=clean(offset(cavity,-s.clearance));
  if(face.isEmpty()||!one(face))error('O êmbolo ficaria dividido. Engrosse as ligações da arte ou aumente a margem.');
  const stamp=clean(own((s.stroke?offset(art,s.stroke):art).intersect(offset(face,-.18))));
  if(stamp.isEmpty()||stamp.area()<.1)error('A marca desapareceu. Aumente a espessura do traço ou o tamanho do aplique.');

  // Centro da haste dentro de uma região com material suficiente, inclusive em artes assimétricas.
  const radius=4,guide=3.2,plate=5,extra=.6,plug=4.8,depth=3.2;
  const seat=offset(cavity,-(radius+s.clearance+1));
  if(seat.isEmpty())error('A arte ficou estreita para a haste. Aumente o tamanho do aplique ou use uma silhueta mais larga.');
  const origin=[0,0],inside=own(seat.intersect(circle(.05)));
  let axis=origin;
  if(inside.area()<.0077){
   const points=seat.toPolygons().flat();
   axis=points.reduce((a,b)=>Math.hypot(...a)<Math.hypot(...b)?a:b);
  }
  const H=guide+s.wallHeight;
  const rim=t=>difference(offset(cavity,t),cavity);
  const flange=offset(cavity,s.wall+s.grip);
  const pieces=[lift(flange,0,guide),lift(rim(s.wall),guide-.02,s.wallHeight-s.chamfer+.02)];
  const steps=Math.ceil(s.chamfer/.2),step=s.chamfer/steps;
  for(let i=0;i<steps;i++){
   pieces.push(lift(rim(s.wall+(s.tip-s.wall)*(i+1)/steps),H-s.chamfer+i*step-.02,step+.02));
  }
  const bore=move(circle(radius+s.clearance),axis);
  const sleeve=difference(union(pieces),lift(bore,-.1,guide+.2));

  // A haste entra pelo verso. O pino quadrado termina dentro do êmbolo, sob a estampa.
  const socket=move(square(plug+2*s.fit),axis);
  const head=difference(union([lift(face,0,plate),lift(stamp,plate-.02,s.relief+.02)]),
    lift(socket,-.1,depth+.35));
  const button=4,shaft=H-plate+extra;
  const rod=union([
   lift(circle(Math.min(11,Math.max(8,s.size*.32))),0,button),
   lift(circle(radius),button-.02,shaft+.02),
   lift(square(plug),button+shaft-.02,depth+.02)
  ]);
  const parts=[part(sleeve,'Cortador','cortador',own),part(head,'Êmbolo','carimbo',own),part(rod,'Haste','haste',own)];
  const warnings=[];
  if(parts.reduce((n,p)=>n+p.indices.length/3,0)>120000)error('A arte é complexa demais para a exportação. Aumente a simplificação na aba Imagem.');
  if(joined)warnings.push('Traços próximos foram unidos para formar um único contorno de corte.');
  if(s.fit<0)warnings.push('Encaixe por pressão. Teste a tolerância antes de montar.');
  return {parts,warnings};
 }finally{
  for(let i=allocated.length-1;i>=0;i--)allocated[i].delete();
 }
}

export function studioModelWorker(code){
 const marker='An={"cortador-carimbo":Fn}';
 if(code.split(marker).length!==2||!code.includes('function wt(')||!code.includes('qr=W=>W.reduce('))return null;
 const result=code.replace(marker,()=>`An={"cortador-carimbo":Fn,"ejetor-brigadeiro":(lib,args)=>afBuildEjector(lib,args,wt,qr),"forma-silicone":(lib,args)=>afBuildSilicone(lib,args,wt,qr),"miniatura-relevo":(lib,args)=>afBuildMiniature(lib,args,wt,qr),"etiqueta-lapis":(lib,args)=>afBuildPencil(lib,args,wt),"chaveiro-nome":(lib,args)=>afBuildPencil(lib,args,wt,true),"marcador-taca":(lib,args)=>afBuildGlass(lib,args,wt),"placa-colorir":(lib,args)=>afBuildColoring(lib,args,wt,qr),"topo-bolo":(lib,args)=>afBuildCakeTopper(lib,args,afNovosPartMesh),"cortador-letras":(lib,args)=>afBuildLetterCutter(lib,args,afNovosPartMesh),"placa-qr-pix":(lib,args)=>afBuildPixPlate(lib,args,afNovosPartMesh),"litofania":(lib,args)=>afBuildLithophane(lib,args,afNovosPartMesh),"chaveiro-logo":(lib,args)=>afBuildLogoKeychain(lib,args,afNovosPartMesh),"suporte-celular":(lib,args)=>afBuildPhoneStand(lib,args,afNovosPartMesh)}`)
  +'\nconst afBuildEjector='+buildEjector.toString()+',afBuildSilicone='+buildSilicone.toString()+',afBuildMiniature='+buildMiniature.toString()+',afBuildPencil='+buildPencil.toString()+',afBuildGlass='+buildGlass.toString()+',afBuildColoring='+buildColoring.toString()+';\n';
 return result+'const buildDouble='+buildDouble.toString()+',afBuildThermo='+buildThermo.toString()+';An.termomoldagem=(lib,args)=>afBuildThermo(lib,args,wt);\n'+novosModelCode();
}

// Roseta com centro e pétalas separados. A haste se apoia no miolo.
export function flower(){
 const ellipse=(cx,rx,ry,phase)=>Array.from({length:48},(_,k)=>{
  const a=k*Math.PI/24,x=cx+rx*Math.cos(a),y=ry*Math.sin(a);
  return [.5+x*Math.cos(phase)-y*Math.sin(phase),.5+x*Math.sin(phase)+y*Math.cos(phase)]
   .map(n=>Math.round(n*100000)/100000);
 });
 return {name:'Flor de brigadeiro',example:true,paths:[ellipse(0,.145,.145,0),
  ...Array.from({length:8},(_,k)=>ellipse(.32,.132,.097,k*Math.PI/4))]};
}

// Componentes pequenos em React, montados com os campos nativos do Estúdio.
function productChooser(h,current,choose,busy){
 const icon=path=>h('svg',{width:22,height:22,viewBox:'0 0 24 24',fill:'none',stroke:'currentColor',strokeWidth:1.7,
  strokeLinejoin:'round',strokeLinecap:'round','aria-hidden':true},h('path',{d:path}));
 const option=(id,title,d)=>h('button',{type:'button',disabled:busy,'aria-pressed':current===id,onClick:()=>choose(id)},
  icon(d),h('span',null,title));
 return h('div',{className:'af-products',role:'group','aria-label':'Tipo de produto'},
  option('cortador-carimbo','Cortador + Carimbo','M12 3 2 8l10 5 10-5-10-5ZM2 12l10 5 10-5M2 16l10 5 10-5'),
  option('ejetor-brigadeiro','Ejetor de brigadeiro','M7 3h10v3H7zM10 6v5m4-5v5M3 11h18v3H3zM5 14v7m14-7v7M8 14v4h8v-4'),
  option('forma-silicone','Forma para silicone','M3 7l9-4 9 4v10l-9 4-9-4V7Zm0 0 9 4 9-4m-9 4v10M8 6l8 3m-8 0 8-3'),
  option('placa-colorir','Plaquinhas para colorir','M4 4h16v16H4zM8 15l6-6 2 2-6 6H8zM14 9l2-2 2 2-2 2'),
  option('miniatura-relevo','Miniaturas','M3 18h18v3H3zM9 18v-4.5L6 15V9l2-1c.4-2.7 2-4.6 4-6 2 1.4 3.6 3.3 4 6l2 1v6l-3-1.5V18M10.5 9a1.5 1.5 0 1 0 3 0 1.5 1.5 0 0 0-3 0Z'),
  option('etiqueta-lapis','Etiqueta para lápis','M4 16 16 4a2.8 2.8 0 0 1 4 4L8 20l-5 1 1-5Zm0 0 4 4M14 6l4 4M12 21h9'),
  option('marcador-taca','Marcador de taça','M6 3h12l-1 6q-.5 4-5 4t-5-4L6 3Zm6 10v6m-4 2h8M18 5h3v4h-3'),
  option('chaveiro-nome','Chaveiro com nome','M9.5 3H4a1 1 0 0 0-1 1v5.5a2 2 0 0 0 .6 1.4l9.4 9.4a2.4 2.4 0 0 0 3.4 0l3.9-3.9a2.4 2.4 0 0 0 0-3.4l-9.4-9.4A2 2 0 0 0 9.5 3ZM9 7.5a1.5 1.5 0 1 1-3 0 1.5 1.5 0 0 1 3 0Z'),
  option('topo-bolo','Topo de bolo','M4 21h16M6 21v-6h12v6M12 15V9m0 0a2 2 0 1 0 0-4 2 2 0 0 0 0 4ZM8 21v-3m8 3v-3'),
  option('cortador-letras','Cortador de letras','M5 20 12 4l7 16M7.5 14h9M3 20h18'),
  option('placa-qr-pix','Placa QR Code Pix','M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h3v3h-3zM18 16h2v4h-4v-2'),
  option('litofania','Foto em relevo','M4 5h16v14H4zM4 15l5-5 4 4 3-3 4 4M9 9a1.6 1.6 0 1 0 0-.01'),
  option('chaveiro-logo','Chaveiro com logo','M14 5a5 5 0 1 0 5 5M14 5l7-2-2 7M9 14l-5 7M7 17l3 3'),
  option('suporte-celular','Suporte de celular','M8 3h8v13H8zM5 21h14M8 16l-2 5m12-5 2 5'));
}

function ejectorFields(h,tab,b){
 const group=(...children)=>h('div',{className:'field-grid'},...children);
 const hint=text=>h('p',{className:'field-hint'},text);
 const fields=(name,...children)=>h('div',{className:'fields af-eject-fields','data-section':name,hidden:tab!==name},...children);
 if(tab==='imagem')return null;
 return h('div',{className:'af-eject-settings'},
  fields('medidas',
   group(b('size','Tamanho do aplique',16,65,1),b('relief','Altura da marca',.4,1.6,.1)),
   hint('O tamanho corresponde ao maior lado do recorte. A haste e a aba ficam fora dessa medida.'),
   group(b('inset','Margem da arte',.8,3,.05),b('clearance','Folga por lado',.2,.65,.05)),
   hint('A margem separa o desenho do corte. Se o êmbolo prender, aumente a folga lateral.'),
   h('details',{className:'af-assembly'},h('summary',null,'Montagem e uso'),
    h('ol',null,
     h('li',null,'Imprima as três peças na orientação da prévia. Deixe a lâmina e o relevo virados para cima.'),
     h('li',null,'Passe a haste pela guia externa. Alinhe o pino quadrado com o encaixe no verso do êmbolo e pressione.'),
     h('li',null,'Puxe a haste, corte a pasta americana e pressione o botão para marcar e soltar o aplique.')),
    hint('Faça um teste de encaixe. Para contato com alimentos, use material e processo adequados, com higienização segura.'))),
  fields('peca',
   group(b('wallHeight','Altura interna',10,20,.5),b('grip','Aba de apoio',2,7,.5)),
   group(b('wall','Parede',.9,2,.05),b('tip','Ponta de corte',.4,.8,.05)),
   group(b('chamfer','Chanfro',1,3,.2),b('fit','Folga do pino',-.1,.2,.05)),
   hint('A folga do pino regula o encaixe da haste no êmbolo. Reduza para firmar ou aumente se ficar apertado. Teste o ajuste sem forçar.')));
}

const css=`
.af-products{display:flex;align-items:stretch;gap:7px;margin:16px 0 4px;width:fit-content;padding:5px;background:#eaf4ff;border:1px solid #cce3fa;border-radius:15px}
.af-products button{cursor:pointer;display:flex;align-items:center;justify-content:center;gap:9px;font-family:inherit;font-size:14px;font-weight:700;line-height:1.3;padding:10px 19px;border:0;border-radius:11px;color:#10538a;background:none}
.af-products button[aria-pressed=true]{color:#fff;background:#016bca;box-shadow:0 2px 5px #0060ab22}
.af-products button:hover:not([aria-pressed=true]){background:#dceeff}
.af-products svg{flex:none}
.af-products button:focus-visible,.af-assembly summary:focus-visible{outline:3px solid #ffaf08;outline-offset:2px}
.af-assembly{border:1px solid #cce4fc;border-radius:10px;background:#f4faff;color:#164369;padding:11px 13px;font-size:13px;line-height:1.55}
.af-assembly summary{cursor:pointer;color:#005fae;font-weight:750}
.af-assembly ol{padding-left:19px;margin:10px 0}
.af-assembly li{margin:6px 0}
.af-eject-fields .field-hint,.af-assembly .field-hint{color:#405e79;line-height:1.5}
@media(max-width:780px){.af-products{width:100%;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:3px}.af-products button{flex-direction:column;padding:8px 2px;font-size:12px;gap:4px}.af-products svg{width:20px}.af-products span{max-width:14ch;text-wrap:balance}}
@media(max-width:360px){.af-products button{font-size:11px}}
`;

export function studioProducts(src){
 const essential='w.createElement("div",{className:"fields","data-section":"medidas"';
 const image='w.createElement("div",{className:"fields","data-section":"imagem"';
 const title='w.createElement("div",{className:"workspace-title"}';
 const label='V===3?"Cortador, carimbo e puxador":"Cortador e carimbo"';
 const product='o.id==="ejetor-brigadeiro"';
 const mini='o.id==="miniatura-relevo"';
 const pencil='afNameProduct(o.id)';
 const color='o.id==="placa-colorir"';
 const paint='('+mini+'||'+pencil+'||'+color+'||afNovosProduct(o.id))';
 const mold='o.id==="forma-silicone"';
 const select=`function afChoose(id){
  if(id===i.generator||d)return;
  afDrafts.current[i.generator]=i;
  const next=afDrafts.current[id]||{generator:id,art:i.art.example||afNameProduct(id)||afNameProduct(i.generator)||afNovosProduct(id)||afNovosProduct(i.generator)||id==="placa-colorir"||i.generator==="placa-colorir"?afSample(id):{...i.art},settings:{...Yu[id].defaults},project:null};
  r(next);u(null);wt(next);
 }`;
 const replace=[
  ['ax=Yu["cortador-carimbo"];','ax=Yu["cortador-carimbo"];Yu["ejetor-brigadeiro"]='+JSON.stringify(ejector)+';Yu["forma-silicone"]=afSilicone;Yu["miniatura-relevo"]=afMiniature;Yu["etiqueta-lapis"]=afPencil;Yu["chaveiro-nome"]=afKeychain;Yu["marcador-taca"]=afGlass;Yu["placa-colorir"]=afColoring;Object.assign(Yu,afNovosDefs);function afSample(id){return afNovosProduct(id)?afNovosArt(Yu[id].defaults,id):id==="placa-colorir"?afColoringExample():id==="marcador-taca"?afGlassArt(afGlass.defaults,afNameArt):afNameProduct(id)?afNameArt(Yu[id].defaults):id==="miniatura-relevo"?afRocket(): id==="ejetor-brigadeiro"?afFlower():id==="forma-silicone"?afHeart():Ly}'],
  ['"/assets/estudio-3d/model-worker-WywWKGfq.js"','"/estudio-3d/modelos-estudio-v21.js"'],
  ['vy=()=>({generator:ax.id,settings:{...ax.defaults},art:Ly,project:null})',
   'vy=()=>{const product=new URLSearchParams(location.search).get("produto"),id=["lapis","caneta","etiqueta"].includes(product)?"etiqueta-lapis":["taca","tacas","marcador-taca"].includes(product)?"marcador-taca":["colorir","placa-colorir"].includes(product)?"placa-colorir":product==="chaveiro"?"chaveiro-nome":product==="ejetor"?"ejetor-brigadeiro":product==="silicone"?"forma-silicone":["miniatura","miniaturas"].includes(product)?"miniatura-relevo":afNovosProduct(product)?product:ax.id;return {generator:id,art:afSample(id),settings:{...Yu[id].defaults},project:null}}'],
  ['const IC={cortador:', 'const IC={topo:0x1556b8,letras:0x1556b8,"placa-qr":0xffffff,litofania:0xf5f0e6,moldura:0x8a5a33,"chaveiro-logo":0x1556b8,suporte:0x1556b8,"suporte-nome":0xffdf61,marcador:0x1556b8,chaveiro:0x1556b8,etiqueta:0x1556b8,miniatura:0xc4e6fd,pedestal:0xff9a24,forma:0x2686ca,matriz:0x168eb0,silicone:0xff9f25,haste:16750613,cortador:'],
  ...miniatureCamera(),
  ['const et=!!(l&&I.engravingDepth);','const et=!!(I.layerZ||l&&I.engravingDepth);'],
  ['xt.fill(hE(I,wt),wt*3,wt*3+9)','(I.id==="miniatura"||I.id==="etiqueta"||I.id==="chaveiro"||I.id==="marcador"||afNovosPart(I.id))?afPaintMini(xt,I,wt):xt.fill(I.layerZ?afShade(I,wt):hE(I,wt),wt*3,wt*3+9)'],
  ['new DT({color:I.color,','new DT({color:(I.id==="miniatura"||I.id==="etiqueta"||I.id==="chaveiro"||I.id==="marcador"||afNovosPart(I.id))?0xffffff:I.color,'],
  ['r&&et.engravingDepth?hE(et,G):1','(et.id==="miniatura"||et.id==="etiqueta"||et.id==="chaveiro"||et.id==="marcador"||afNovosPart(et.id))?1:et.layerZ?Math.sqrt(afShade(et,G)):r&&et.engravingDepth?hE(et,G):1'],
  ['H=[et.color>>16&255,et.color>>8&255,et.color&255]', 'H=(et.id==="miniatura"||et.id==="etiqueta"||et.id==="chaveiro"||et.id==="marcador"||afNovosPart(et.id))&&afMiniFace(et,G)?et.accent:[et.color>>16&255,et.color>>8&255,et.color&255]'],
  ['zt=ox(ct.pixels,145,!1)', 'afMode=o.id==="placa-colorir"?afColorMode(ct.pixels):null,zt=afMode?afColorTrace(ct.pixels,145,false,afMode,ox):ox(ct.pixels,145,!1)'],
  ['i({...ct,paths:zt})','i({...ct,paths:zt,...(afMode?{colorMode:afMode}:{})})'],
  ['function Be(j,gt){','function Be(j,gt,afMode=e.colorMode||"linhas"){'],
  ['const ct=ox(e.pixels,j,gt);i({...e,paths:ct})','const ct=o.id==="placa-colorir"?afColorTrace(e.pixels,j,gt,afMode,ox):ox(e.pixels,j,gt);i({...e,paths:ct,...(o.id==="placa-colorir"?{colorMode:afMode}:{})})'],
  ['e.pixels&&w.createElement(w.Fragment,null,w.createElement("label",{className:"range-field"}','e.pixels&&w.createElement(w.Fragment,null,o.id==="placa-colorir"&&w.createElement(VC,{label:"Traçado da imagem",value:e.colorMode||"linhas",options:[["linhas","Preservar linhas pretas"],["cores","Contornos de cores"]],onChange:mode=>Be(N,k,mode)}),w.createElement("label",{className:"range-field"}'],
  ['i(Ly),I("")' ,'i(afSample(o.id)),I("")'],
  ['function WC({generator:o,','function WC({generator:o,choose:afChoose,'],
  ['setSettings:l,result:u,pending:d','setSettings:l,result:afRaw,pending:d'],
  ['const[S,y]=Qt.useState("medidas")','const u=Qt.useMemo(()=>afNovosColor(afColorMini(afRaw,r),r),[afRaw,r.plateColor,r.reliefColor,r.baseColor]);const[S,y]=Qt.useState("medidas")'],
  ['xy=o=>JSON.stringify([o.generator,o.settings,o.art.paths', 'xy=o=>JSON.stringify([o.generator,(["miniatura-relevo","etiqueta-lapis","chaveiro-nome","marcador-taca","placa-colorir"].includes(o.generator)||afNovosProduct(o.generator))?{...o.settings,plateColor:void 0,reliefColor:void 0,baseColor:void 0}:o.settings,o.art.paths'],
  ['"Imagem")),w.createElement("div",{className:"settings-content"}','"Imagem"),'+paint+'&&w.createElement("button",{type:"button",className:"af-color-tab"+(S==="cores"?" selected":""),onClick:()=>y("cores")},"Cores")),w.createElement("div",{className:"settings-content"}'],
  ['G=Qt.useRef(i);G.current=i;', 'G=Qt.useRef(i),afDrafts=Qt.useRef({});G.current=i;'+select],
  ['function Jt(){const F=vy();','function Jt(){afDrafts.current={};const F=vy();'],
  ['function ce(F){const Z=F.content,','function ce(F){afDrafts.current={};const Z=F.content,'],
  ['w.createElement(WC,{generator:Yu[i.generator]', 'w.createElement(WC,{key:i.generator,choose:afChoose,generator:Yu[i.generator]'],
  [title,'w.createElement("style",null,'+JSON.stringify(css+siliconeCSS+miniatureCSS+pencilCSS+novosCSS+'@media(min-width:581px) and (max-width:980px){.af-products button:nth-child(n){grid-column:span 6}}@media(max-width:580px){.af-products button:last-child{grid-column:auto}}.af-products{flex-wrap:wrap}.af-products button{flex:1 1 auto}')+'),afProducts(w.createElement,o.id,afChoose,d||O),'+title],
  ['setSettings:F=>r(Z=>({...Z,settings:F(Z.settings)}))','setSettings:F=>r(Z=>afPencilUpdate(Z,F))'],
  ['w.createElement("section",{className:"art-section"}','afNovosProduct(o.id)?afNovosBadge(w.createElement,r,e,o.id):'+pencil+'?afPencilBadge(w.createElement,r,e,o.id==="chaveiro-nome"):w.createElement("section",{className:"art-section"}'],
  ['w.createElement("button",{type:"button",className:S==="imagem"', '!('+pencil+'||afNovosNoImage(o.id))&&w.createElement("button",{type:"button",className:S==="imagem"'],
  ['"Essencial"),w.createElement("button",{type:"button",className:S==="peca"','afNovosProduct(o.id)?afNovosTabLabel(o.id,"medidas"):'+pencil+'?"Nome":"Essencial"),w.createElement("button",{type:"button",className:S==="peca"'],
  ['onClick:()=>y("peca")},"Peças"','onClick:()=>y("peca")},afNovosProduct(o.id)?afNovosTabLabel(o.id,"peca"):'+pencil+'?(o.id==="chaveiro-nome"?"Argola":"Encaixe"):"Peças"'],
  ['className:"button outline save-button",type:"button",onClick:_','className:"button outline save-button",type:"button",disabled:!!e.error,onClick:_'],
  [essential,'afNovosProduct(o.id)?afNovosFields(w.createElement,S,r,b,F,VC,mr,o.id):'+pencil+'?afPencilFields(w.createElement,S,r,b,F,VC,mr,o.id==="chaveiro-nome"):'+color+'?afColoringFields(w.createElement,S,r,b,F,VC):'+mini+'?afMiniFields(w.createElement,S,r,b,F,VC,mr):'+mold+'?afSiliconeFields(w.createElement,S,r,b,F,VC,mr):'+product+'?afFields(w.createElement,S,b):w.createElement(w.Fragment,null,'+essential],
  [image,'),!('+pencil+'||afNovosNoImage(o.id))&&'+image],
  ['"Peças"',mini+'?"Base":'+mold+'?"Estrutura":"Peças"'],
  ['"Mantém o texto legível na marca."',mini+'?"Inverte o desenho na horizontal.":'+mold+'?"Inverte a arte na peça impressa. Confira as letras antes de imprimir.":"Mantém o texto legível na marca."'],
  ['"Espelhar o carimbo"',mini+'?"Espelhar a arte":'+mold+'?"Espelhar a arte":'+product+'?"Espelhar o conjunto":"Espelhar o carimbo"'],
  ['[z,P]=Qt.useState("kit")','[z,P]=Qt.useState('+mini+'?"montada":"kit")'],
  ['Tt=_t?z:"kit"','Tt=z==="montada"&&u?.mounted?"montada":z==="silicone"&&u?.cured?"silicone":_t?z:"kit"'],
  ['be=[["kit","Conjunto"]','be=('+pencil+'||afNovosProduct(o.id))?[]:'+color+'?[]:'+mini+'?(u?.mounted?[["montada","Montada"],["kit","Impressão 3D"]]:[]):'+mold+'?(u?.cured?[["kit","Impressão 3D"],["silicone","Silicone"]]:[]):[["kit","Conjunto"]'],
  ['w.createElement("div",{className:"preview-tabs"', 'be.length>0&&w.createElement("div",{className:"preview-tabs"'],
  ['Zt?u.parts:null','Zt?(Tt==="montada"?u.mounted:Tt==="silicone"?u.cured:u.parts):null'],
  ['w.createElement("div",{className:"preview-footer"}','te&&afNovosProduct(o.id)&&afNovosInfo(w.createElement,u),te&&'+pencil+'&&afPencilInfo(w.createElement,u),te&&('+mini+'||'+color+')&&afMiniInfo(w.createElement,u,Tt),te&&'+mold+'&&afSiliconeInfo(w.createElement,u,Tt==="silicone"),w.createElement("div",{className:"preview-footer"}'],
  ['_t?_t.label:`${V} peças prontas`','o.id==="marcador-taca"&&u?.info?.glass?(u.info.count===1?"1 marcador pronto":u.info.count+" marcadores prontos"):_t?_t.label:V===1?"1 peça pronta":`${V} peças prontas`'],
  ['V===2?"Ambos os STLs em ZIP"', 'V===1?"STL em ZIP":V===2?"Ambos os STLs em ZIP"'],
  ['`Os ${V} STLs estão no ZIP.`','V===1?"STL preparado no ZIP.":`Os ${V} STLs estão no ZIP.`'],
  [label,'('+pencil+'||afNovosProduct(o.id))?o.title:'+color+'?o.title:'+mini+'?(Tt==="montada"?"Miniatura montada":V===2?"Miniatura e base":"Miniatura"):'+mold+'?(Tt==="silicone"?"Molde desenformado":u?.parts?.[0]?.label||"Forma para silicone"):'+product+'?"Cortador, êmbolo e haste":'+label],
  ['St=_t?!!_t.engravingDepth:', 'St='+product+'||(_t?!!_t.engravingDepth:'],
  ['some(j=>j.engravingDepth),Pt=', 'some(j=>j.engravingDepth)),Pt=']
 ];
 if(!replace.every(([key])=>src.split(key).length===2)){
  console.error('studio-products-version-mismatch',replace.filter(([key])=>src.split(key).length!==2).map(([key])=>[key,src.split(key).length-1]));
  return src;
 }
 for(const [key,value] of replace)src=src.replace(key,()=>value);
 return coloringClient()+glassClient()+pencilClient()+miniatureClient()+siliconeClient()+novosClient()+'const afFlower='+flower.toString()+',afProducts='+productChooser.toString()+',afFields='+ejectorFields.toString()+';\n'+src;
}
