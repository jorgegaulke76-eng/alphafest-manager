// Unidade de trabalho em mm. A altura da arte é medida antes do contorno.
export const miniature={
 id:'miniatura-relevo',title:'Miniatura em relevo',
 description:'Transforme a sua arte em uma miniatura com contorno e pedestal de encaixe opcional.',
 parts:[{id:'miniatura',name:'Miniatura'},{id:'pedestal',name:'Base'}],
 defaults:{size:65,form:'silhueta',border:2.2,plate:3,relief:1.6,stand:true,
  foot:'oval',autoFoot:true,footWidth:55,footDepth:28,footHeight:7,clearance:.15,
  mirror:false,stroke:0,smoothing:.04,plateColor:'#c4e6fd',reliefColor:'#0c63c1',baseColor:'#ff9a24'}
};

// Exemplo vetorial original. Os vazados revelam a camada inferior.
export function rocket(){
 const draw=(start,...ops)=>{
  const pts=[start];
  for(const op of ops){
   if(op.length===2){pts.push(op);continue}
   const p=pts.at(-1);
   for(let i=1;i<=16;i++){
    const t=i/16,u=1-t;
    pts.push([0,1].map(k=>u**3*p[k]+3*u*u*t*op[k]+3*u*t*t*op[k+2]+t**3*op[k+4]));
   }
  }
  return pts;
 };
 const circle=(x,y,r)=>Array.from({length:64},(_,i)=>[x+r*Math.cos(i*Math.PI/32),y+r*Math.sin(i*Math.PI/32)]);
 const paths=[
  draw([50,3],[64,12,71,30,69,51],[80,57,84,69,81,82],[68,73],[61,73],[60,78],[40,78],
   [39,73],[32,73],[19,82],[16,69,20,57,31,51],[29,30,36,12,50,3]).slice(0,-1),
  draw([36,24],[42,21,58,21,64,24],[65,27],[57,24,43,24,35,27]),
  circle(50,43,12),circle(50,43,8.5),circle(47.5,40,2.5),
  draw([32,55],[33,62,35,65,37,70],[34,70],[29,62,29,59,29,57]),
  draw([68,55],[67,62,65,65,63,70],[66,70],[71,62,71,59,71,57]),
  [[38,63],[62,63],[60.6,66.5],[39.4,66.5]],
  [[43,70],[57,70],[56.5,73],[43.5,73]],
  draw([42,81],[58,81],[58,89,53,94,50,97],[47,94,42,89,42,81]).slice(0,-1)
 ];
 return {name:'Foguete',example:true,paths:paths.map(r=>r.map(p=>p.map(x=>Math.round(x*1000)/100000)))};
}

// Este código roda no Worker de geometria. A montagem é apenas uma transformação
// de visualização. A lista parts continua na orientação plana para impressão.
export function buildMiniature({CrossSection:C,Manifold:M},{settings:s,paths},part,area){
 const memory=[];
 const own=value=>{memory.push(value);return value};
 const fail=message=>{throw Error(message)};
 const check=(name,lo,hi)=>{
  if(!Number.isFinite(s[name])||s[name]<lo||s[name]>hi)fail('Revise as medidas da miniatura e gere as peças novamente.');
 };
 if(!s||!['silhueta','envolvente','placa'].includes(s.form)||typeof s.stand!=='boolean'||typeof s.mirror!=='boolean')
  fail('Restaure os ajustes da miniatura.');
 check('size',20,160);check('border',.8,12);check('plate',1.6,6);check('relief',.4,5);
 check('stroke',-1.5,2);check('smoothing',0,.5);
 if(s.stand){
  if(!['oval','retangular'].includes(s.foot)||typeof s.autoFoot!=='boolean')fail('Confira o formato da base.');
  check('footHeight',5,14);check('clearance',.05,.5);
  if(!s.autoFoot){check('footWidth',24,220);check('footDepth',16,120)}
 }
 if(!Array.isArray(paths)||!paths.length)fail('Escolha uma arte com áreas preenchidas.');
 const bounds=a=>{
  const {min,max}=a.bounds();
  return {w:max[0]-min[0],h:max[1]-min[1],x:(max[0]+min[0])/2,y:(max[1]+min[1])/2};
 };
 const normalize=a=>{
  if(a.isEmpty())fail('A arte desapareceu. Ajuste o contraste ou a espessura do traço.');
  const {w,h,x,y}=bounds(a);
  if(!(h>0&&w>0)||!Number.isFinite(w+h))fail('Escolha um desenho com largura e altura.');
  if(w/h*s.size>260)fail('A arte passa de 260 mm de largura. Reduza a altura ou use uma imagem mais estreita.');
  return own(own(a.translate([-x,-y])).scale(s.size/h));
 };
 const offset=(a,n)=>own(a.offset(n,'Round',2,48));
 const rect=(w,d)=>own(C.square([w,d],true));
 const round=(w,d,r)=>offset(rect(w-2*r,d-2*r),r);
 const outer=a=>own(new C(a.toPolygons().filter(loop=>area(loop)>0),'NonZero'));
 const solid=(a,h,z=0)=>{
  const body=own(a.extrude(h));
  return z?own(body.translate([0,0,z])):body;
 };
 const mesh=(body,label,id)=>{
  const data=part(own(body.simplify(.0005)),label,id,own);
  const {positions:v,indices:t}=data;
  for(let i=0;i<t.length;i+=3){
   const a=t[i]*3,b=t[i+1]*3,c=t[i+2]*3;
   const x=v[b]-v[a],y=v[b+1]-v[a+1],z=v[b+2]-v[a+2];
   const X=v[c]-v[a],Y=v[c+1]-v[a+1],Z=v[c+2]-v[a+2];
   if(!(Math.hypot(y*Z-z*Y,z*X-x*Z,x*Y-y*X)>0))
    fail('Alguns detalhes ficaram pequenos demais. Aumente a simplificação da imagem ou a altura da arte.');
  }
  return data;
 };
 try{
  const loops=paths.map(ring=>ring.map(([x,y])=>[x-.5,.5-y]));
  let artwork=normalize(own(new C(loops,'EvenOdd')));
  if(s.mirror)artwork=own(artwork.mirror([1,0]));
  if(s.stroke)artwork=offset(artwork,s.stroke);
  const art=normalize(own(artwork.simplify(Math.max(.006,s.smoothing))));
  if(art.area()<.1)fail('A arte está muito fina. Aumente a espessura do traço.');
  const warnings=[];
  const drawn=bounds(art);
  let outline;
  if(s.form==='placa'){
   outline=offset(rect(drawn.w,drawn.h),s.border);
  }else if(s.form==='envolvente'){
   outline=offset(own(art.hull()),s.border);
  }else{
   outline=outer(offset(outer(art),s.border));
   if(outline.toPolygons().length>1){
    outline=offset(own(art.hull()),s.border);
    warnings.push('O contorno foi unido para manter os detalhes separados na mesma peça.');
   }
  }
  outline=own(outline.simplify(.006));
  const body=bounds(outline);
  const floor=outline.bounds().min[1];
  const seat=floor-.8;
  let profile=outline,foot=null,tab=0,insertion=0;
  if(s.stand){
   const width=s.autoFoot?Math.ceil(Math.max(30,s.size*.78,body.w*.78)):s.footWidth;
   const depth=s.autoFoot?Math.ceil(Math.max(18,s.size*.42,Math.min(64,body.w*.28))):s.footDepth;
   const height=s.footHeight;
   if(depth<s.size*.3||width<Math.min(body.w*.55,s.size*.55))
    warnings.push('A base pode ficar pequena para esta arte. Teste a estabilidade ou use o tamanho automático.');
   tab=Math.round(Math.min(34,width*.56,Math.max(8,body.w*.35))*10)/10;
   insertion=height-2;
   // O ombro repousa no topo. A lingueta fica 0,4 mm acima do piso do rasgo.
   // Estenda o ombro até o apoio mais próximo em silhuetas assimétricas.
   const low=outline.toPolygons().flat().filter(p=>p[1]<=floor+.35);
   const contact=low.reduce((a,b)=>Math.abs(a[0])<=Math.abs(b[0])?a:b)[0];
   const left=Math.min(-tab/2-2,contact-1.5),right=Math.max(tab/2+2,contact+1.5);
   const shoulder=own(round(right-left,2.6,.65).translate([(left+right)/2,seat+1.3]));
   const tongue=own(rect(tab,insertion+.3).translate([0,seat-insertion/2+.15]));
   profile=own(own(outline.add(shoulder)).add(tongue));
   const shape=(w,d)=>s.foot==='oval'?own(own(C.circle(1,112)).scale([w/2,d/2])):
    round(w,d,Math.min(5,d/4));
   const lower=solid(shape(width,depth),1.6);
   const upper=solid(shape(width-2.4,depth-2.4),height-1.58,1.58);
   const socket=solid(rect(tab+2*s.clearance,s.plate+2*s.clearance),height-1.55,1.6);
   foot=mesh(own(own(lower.add(upper)).subtract(socket)),'Base','pedestal');
  }
  const panel=solid(profile,s.plate);
  const raised=solid(art,s.relief+.02,s.plate-.02);
  const origin=bounds(profile);
  const plaque=mesh(own(own(panel.add(raised)).translate([-origin.x,-origin.y,0])),'Miniatura','miniatura');
  plaque.layerZ=s.plate+s.relief;
  plaque.plateZ=s.plate;
  const parts=foot?[plaque,foot]:[plaque];
  if(parts.reduce((n,p)=>n+p.indices.length,0)>360000)
   fail('Reduza os detalhes na aba Imagem para exportar a miniatura.');
  const info={artHeight:s.size,width:body.w,height:body.h,tab,insertion};
  if(!foot)return {parts,info,warnings};
  // Rotação rígida de 90° no eixo X. A frente fica voltada para -Y.
  const v=plaque.positions,standing=new Float32Array(v.length);
  for(let i=0;i<v.length;i+=3){
   standing[i]=v[i]+origin.x;
   standing[i+1]=s.plate/2-v[i+2];
   standing[i+2]=s.footHeight+v[i+1]+origin.y-seat;
  }
  const total=body.h+.8+s.footHeight;
  const mounted=[{...plaque,positions:standing,depth:plaque.height,height:total,
   frontY:-s.plate/2-s.relief,jointY:-s.plate/2,aim:total/2},foot];
  return {parts,mounted,info:{...info,total},warnings};
 }finally{for(let i=memory.length-1;i>=0;i--)memory[i].delete()}
}

function miniatureFields(h,tab,s,b,change,Select,Toggle){
 if(tab==='imagem')return null;
 const grid=(...children)=>h('div',{className:'field-grid'},...children);
 const section=(name,...children)=>h('div',{className:'fields af-mini-fields','data-section':name,hidden:tab!==name},...children);
 const hint=text=>h('p',{className:'field-hint'},text);
 const choose=(key,label,options)=>h(Select,{label,value:s[key],options,onChange:change(key)});
 const toggle=(key,label)=>h(Toggle,{label,enabled:s[key],onChange:change(key)});
 const stand=()=>toggle('stand','Incluir base de encaixe');
 const swatch=(key,title,aria)=>{
  const color=afMiniHex(s,key);
  return h('label',{className:'af-mini-swatch'},
   h('input',{type:'color',value:color,'aria-label':aria,onChange:e=>change(key)(e.target.value)}),
   h('span',null,title),h('code',null,color.toUpperCase()));
 };
 const keys=s.stand?afColorKeys:afColorKeys.slice(0,2);
 const preset=(name,colors)=>h('button',{type:'button',title:name,'aria-label':'Paleta '+name,
  'aria-pressed':keys.every((k,i)=>afMiniHex(s,k)===colors[i]),
  onClick:()=>keys.forEach((k,i)=>change(k)(colors[i]))},
  h('span',null,...colors.slice(0,keys.length).map(c=>h('i',{key:c,style:{backgroundColor:c}}))),name);
 if(tab==='cores')return section('cores',
  h('strong',null,'Escolha as cores'),
  swatch('plateColor','Placa','Cor da placa'),swatch('reliefColor','Relevo','Cor do relevo'),
  s.stand&&swatch('baseColor','Base','Cor da base'),
  h('div',{className:'af-mini-presets'},
   preset('Azul',afColorKeys.map(k=>afMiniature.defaults[k])),
   preset('Rosa',['#ffbddf','#ea117c','#8b28cb']),preset('Verde',['#bbffd9','#03865c','#006987'])),
  hint('Clique na amostra para trocar a cor. Salve o projeto para guardar suas escolhas.'),
  hint('O 3MF inclui as cores de referência. Confira os filamentos no fatiador. Os arquivos STL não guardam cores.'));
 return h('div',null,
  section('medidas',
   choose('form','Formato do contorno',[['silhueta','Seguir a arte'],['envolvente','Unir em volta da arte'],['placa','Placa arredondada']]),
   grid(b('size','Altura da arte',20,160,.5),b('border','Largura do contorno',.8,12,.1)),
   grid(b('plate','Espessura da placa',1.6,6,.1),b('relief','Altura do relevo',.4,5,.1)),
   stand(),
   hint(s.stand?'A base é uma peça separada. Ajuste o formato e o encaixe na aba Base.':'A miniatura sai com o verso plano, sem lingueta.'),
   h('details',{className:'af-assembly'},h('summary',null,'Como imprimir a miniatura'),
    h('ol',null,
     h('li',null,'Use uma imagem com contraste e fundo limpo. Para acertar os detalhes, ajuste o traço na aba Imagem.'),
     h('li',null,'Gere os modelos e confira as medidas. A altura da arte não inclui o contorno nem a base.'),
     h('li',null,'Imprima a placa deitada com o relevo para cima.'+(s.stand?' Imprima a base com o rasgo para cima e encaixe a lingueta sem forçar.':''))),
    hint('Escolha as cores na aba Cores. Confira os filamentos no fatiador antes de imprimir.'))),
  section('peca',!s.stand?stand():h('div',{className:'af-mini-grid'},
   choose('foot','Formato da base',[['oval','Oval'],['retangular','Retangular com cantos arredondados']]),
   toggle('autoFoot','Dimensionar automaticamente'),
   !s.autoFoot&&grid(b('footWidth','Largura da base',24,220,.5),b('footDepth','Profundidade',16,120,.5)),
   grid(b('footHeight','Altura da base',5,14,.5),b('clearance','Folga por lado',.05,.5,.05)),
   hint('O rasgo acompanha a espessura da placa. Se o encaixe ficar apertado, aumente a folga por lado. Se ficar solto, reduza a folga.'),
   hint('Imprima uma unidade para conferir o encaixe e a estabilidade antes de produzir em quantidade.'))));
}

function miniatureInfo(h,result,view){
 const {info,parts}=result;
 const fmt=n=>n.toLocaleString('pt-BR',{maximumFractionDigits:2});
 const size=p=>[p.width,p.depth,p.height].map(fmt).join(' × ')+' mm';
 const item=(title,value)=>h('div',null,h('small',null,title),h('strong',null,value));
 const base=parts[1];
 return h('div',{className:'af-si-info af-mini-info',role:'status'},
  h('div',{className:'af-si-summary'},
   item(base?'Altura montada':'Altura final',fmt(info.total??info.height)+' mm'),
   item('Placa para imprimir',size(parts[0])),
   base&&item('Base',size(base))),
  base&&h('p',null,view==='montada'?'O arquivo para impressão contém as duas peças separadas.':
   'A lingueta mede '+fmt(info.tab)+' mm de largura e entra '+fmt(info.insertion)+' mm na base.'));
}

// A cor segue a altura da placa em toda a superfície, inclusive nas laterais do relevo.
function miniatureFace(mesh,k){
 const p=mesh.positions,t=mesh.indices;
 for(let j=k;j<k+3;j++){
  const i=3*t[j],delta=mesh.jointY==null?p[i+2]-mesh.plateZ:mesh.jointY-p[i+1];
  if(delta>.001)return true;
 }
 return false;
}

function miniHex(s,key){
 return typeof s[key]==='string'&&/^#[0-9a-f]{6}$/i.test(s[key])?s[key].toLowerCase():afMiniature.defaults[key];
}

function colorMiniature(result,s){
 if(!['miniatura','etiqueta','chaveiro','marcador','topo','letras','placa-qr','litofania','chaveiro-logo','suporte'].includes(result?.parts?.[0]?.id))return result;
 const [plate,relief,base]=afColorKeys.map(k=>afMiniHex(s,k));
 const bytes=c=>[1,3,5].map(i=>parseInt(c.slice(i,i+2),16));
 const linear=c=>bytes(c).map(n=>n<=10?n/3294.6:((n/255+.055)/1.055)**2.4);
 const colorize=parts=>parts.map(p=>p.id==='pedestal'?
  {...p,tint:parseInt(base.slice(1),16)}:
  {...p,tint:parseInt(plate.slice(1),16),plateRGB:linear(plate),reliefRGB:linear(relief),accent:bytes(relief),
   inks:{plate,relief,base:parts.length===2?base:undefined,split:p.plateZ}});
 return {...result,parts:colorize(result.parts),mounted:result.mounted&&colorize(result.mounted)};
}

const css=`
.af-mini-grid{display:grid;gap:12px}
.settings-tabs:has(.af-color-tab){justify-content:space-between;gap:3px;padding-inline:10px}
.af-mini-swatch{display:flex;gap:10px;align-items:center;border:1px solid #c8e2fa;border-radius:10px;padding:6px 10px;cursor:pointer;background:#fff;color:#15385a;font-weight:700;font-size:14px}
.af-mini-swatch input[type=color]{padding:0;width:44px;height:37px;border:none;background:none;cursor:pointer}
.af-mini-swatch input::-webkit-color-swatch{border-radius:6px;border:1px solid #173b612a}
.af-mini-swatch code{margin-left:auto;font-size:12px;color:#355975}
.af-mini-presets{display:flex;gap:6px}
.af-mini-presets button{flex:1;padding:8px 2px;border:1px solid #c8e2fa;background:#fff;border-radius:9px;color:#134272;cursor:pointer;font-size:12px;font-weight:650}
.af-mini-presets button[aria-pressed=true]{border-color:#0074cf;background:#ebf6ff}
.af-mini-presets span{display:flex;justify-content:center;margin-bottom:3px}
.af-mini-presets i{width:19px;height:19px;border:1px solid #fff;border-radius:50%;margin-inline:-2px}
.af-mini-fields .field-hint{line-height:1.55;color:#355975}
.af-mini-info .af-si-summary strong{font-size:14px}
.af-mini-info .af-si-summary>div:first-child strong{font-size:17px}
@media(max-width:980px){
 .af-products{width:100%;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:4px}
 .af-products button{padding:9px 5px;line-height:1.28;font-size:13px}
}
@media(max-width:580px){
 .af-products{grid-template-columns:repeat(2,minmax(0,1fr));gap:5px}
 .af-products button{flex-direction:row;justify-content:flex-start;padding:8px 9px;gap:7px;text-align:left;font-size:12px}
 .af-products span{max-width:none}
 .af-products svg{width:18px}
 .af-mini-info .af-si-summary>div{flex:1 0 100%;display:flex;gap:8px;align-items:center;justify-content:space-between}
 .af-mini-info .af-si-summary strong{font-size:12px;margin:0}
 .preview-panel:has(.af-mini-info) .model-stage{min-height:320px}
 .preview-panel:has(.af-mini-info) .model-stage-content{inset:22px 0 50px}
 .preview-panel:has(.af-mini-info) .stage-controls{bottom:7px;right:auto;left:50%;transform:translateX(-50%);gap:7px}
}
@media(max-width:380px){
 .af-mini-info~.preview-footer{flex-direction:column;align-items:stretch}
 .af-mini-info~.preview-footer .preview-info{justify-content:center}
 .af-mini-info .af-si-summary>div:first-child strong{font-size:15px}
}
`;
export const miniatureCSS=css;

export function miniatureClient(){
 return 'const afMiniature='+JSON.stringify(miniature)+',afRocket='+rocket.toString()+
  ',afMiniFields='+miniatureFields.toString()+',afMiniInfo='+miniatureInfo.toString()+
  ',afColorKeys=["plateColor","reliefColor","baseColor"],afMiniHex='+miniHex.toString()+
  ',afColorMini='+colorMiniature.toString()+',afMiniFace='+miniatureFace.toString()+',afPaintMini='+paintMiniature.toString()+';\n';
}

// O WebGL recebe valores lineares. O canvas e o 3MF usam sRGB.
function paintMiniature(buffer,mesh,k){
 const rgb=afMiniFace(mesh,k)?mesh.reliefRGB:mesh.plateRGB;
 for(let i=0;i<3;i++)buffer.set(rgb,3*(k+i));
}

// Integra a montagem ao mesmo visor de WebGL e à alternativa em canvas.
export function miniatureCamera(){
 return [
  ['color:IC[d.id],x:h','color:d.tint??IC[d.id],x:h'],
  ['function BC(o,e){if(!o)return[];','function BC(o,e){if(!o)return[];if(e==="montada")return o.map(d=>({...d,color:d.tint??IC[d.id],x:0}));'],
  ['Math.max(_,g*1.6,45),E=new Nm','Math.max(_,g*1.6,45,(h[0].aim||0)*2.8),afAim=h[0].aim||0,E=new Nm'],
  ['E.position.set(x*.44,-x*.76,x*.75)','afAim?E.position.set(x*.32,-x,afAim+x*.31):E.position.set(x*.44,-x*.76,x*.75)'],
  ['A.target.set(0,0,3),A.enableDamping','A.target.set(0,0,afAim||3),A.enableDamping'],
  ['A.target.set(0,0,3),A.update()','A.target.set(0,0,afAim||3),A.update()'],
  ['et=Math.max(x*.46,x*.61/at)','et=afAim?Math.max((afAim*2+g*.32)*.62,(_+g*.32)*.59/at):Math.max(x*.46,x*.61/at)'],
  ['d=r?-1.18:.74,h=r?Math.PI:-1.09','afAim=e[0]?.aim||0,d=afAim ? .3 : r?-1.18:.74,h=afAim ? .31 : r?Math.PI:-1.09'],
  ['const x=Math.max(60,...e.map','const x=Math.max(60,afAim*3.8,...e.map'],
  ['K=(et,st,G)=>{const $=st*O-et*C;','K=(et,st,G)=>{G-=afAim;const $=st*O-et*C;']
 ];
}
