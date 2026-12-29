// Novos geradores do Estúdio 3D AlphaFest: topo de bolo, cortador de letras,
// placa QR Code Pix, litofania, chaveiro com logo e suporte de celular.
// Seguem o padrão dos geradores existentes: definição do produto, geometria
// gerada no navegador (Manifold/CrossSection ou malha manual), campos do
// editor reutilizando fontes/cores e exportação pelas permissões do plano.
// A imagem da litofania e da logo nunca sai do dispositivo do cliente.

const cores={plateColor:'#1556b8',reliefColor:'#ffdf61',baseColor:'#ff9a24'};

export const cakeTopper={
 id:'topo-bolo',title:'Topo de bolo',
 description:'Nome e idade em relevo sobre placa, com palitos de encaixe para espetar no bolo.',
 parts:[{id:'topo',name:'Topo de bolo'}],
 defaults:{text:'Sofia',age:'5 anos',font:'Fredoka',letterStyle:'straight',intensity:60,letterSpacing:0,
  width:120,border:4,plate:3,relief:1.2,stick:55,...cores}
};

export const letterCutter={
 id:'cortador-letras',title:'Cortador de letras',
 description:'Cortadores de letras e números para confeitaria, com parede e aba de apoio.',
 parts:[{id:'letras',name:'Cortadores'}],
 defaults:{text:'ABC',font:'Fredoka',letterStyle:'straight',intensity:60,letterSpacing:0,
  size:45,wall:1.8,height:16,...cores}
};

export const pixPlate={
 id:'placa-qr-pix',title:'Placa QR Code Pix',
 description:'Placa vertical com logo e nome da empresa no topo, QR Code Pix em relevo no meio e símbolo do Pix com texto embaixo, gerada no navegador a partir da sua chave.',
 parts:[{id:'placa-qr',name:'Placa QR Code Pix'}],
 defaults:{text:'Pague com Pix',company:'',logoPaths:'',logoName:'',logoSize:20,pixSymbol:true,
  font:'Fredoka',letterStyle:'straight',intensity:60,letterSpacing:0,
  pixKey:'',receiver:'',city:'',amount:'',size:90,plate:3,relief:1,
  plateColor:'#000000',reliefColor:'#ffffff',baseColor:'#ff9a24'}
};

export const lithophane={
 id:'litofania',title:'Foto em relevo (litofania)',
 description:'Transforme uma foto em placa translúcida que revela a imagem contra a luz, com moldura e apoio.',
 parts:[{id:'litofania',name:'Foto em relevo'},{id:'moldura',name:'Moldura e apoio'}],
 defaults:{grid:'',photoName:'',width:110,base:1,depth:2.6,contrast:1.1,invert:false,frame:true,frameWidth:6,
  plateColor:'#f5f0e6',reliefColor:'#ffffff',baseColor:'#8a5a33'}
};

export const logoKeychain={
 id:'chaveiro-logo',title:'Chaveiro com logo',
 description:'Chaveiro com a sua logo em relevo a partir de uma imagem, com furo reforçado para a argola.',
 parts:[{id:'chaveiro-logo',name:'Chaveiro com logo'}],
 defaults:{style:'plaque',size:55,border:3,plate:3,relief:1.2,diameter:4.5,ringSide:'left',ringWall:2.2,...cores}
};

export const phoneStand={
 id:'suporte-celular',title:'Suporte de celular',
 description:'Suporte de mesa com nome em relevo, encaixe para o aparelho e passagem para o cabo.',
 parts:[{id:'suporte',name:'Suporte'},{id:'suporte-nome',name:'Nome em relevo'}],
 defaults:{text:'Sofia',font:'Fredoka',letterStyle:'straight',intensity:60,letterSpacing:0,
  width:85,depth:105,slot:17,angle:72,backHeight:105,thickness:5,lip:16,relief:1,...cores}
};

export const novosProducts=[cakeTopper,letterCutter,pixPlate,lithophane,logoKeychain,phoneStand];

// ---------- Pix (BR Code / EMV) ----------
function pixNormalize(value,max){
 return String(value??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'')
  .replace(/[^A-Za-z0-9 ]/g,' ').replace(/\s+/g,' ').trim().toUpperCase().slice(0,max);
}
function emv(id,value){return id+String(value.length).padStart(2,'0')+value}
export function pixPayload(s){
 const key=String(s?.pixKey??'').trim();
 if(key.startsWith('000201'))return key.replace(/\s+/g,'');
 if(!key)throw Error('Informe a chave Pix ou cole o código Pix copia e cola.');
 if(key.length>77)throw Error('A chave Pix ficou longa demais. Confira o valor informado.');
 const receiver=pixNormalize(s.receiver,25),city=pixNormalize(s.city,15);
 if(!receiver||!city)throw Error('Informe o nome do recebedor e a cidade para gerar o QR Code Pix.');
 const amountText=String(s.amount??'').trim().replace(/\./g,'').replace(',','.');
 const amount=amountText?Number(amountText):0;
 if(amountText&&(!Number.isFinite(amount)||amount<=0||amount>999999.99))
  throw Error('Confira o valor do Pix ou deixe o campo vazio para valor livre.');
 let payload=emv('00','01')+emv('26',emv('00','br.gov.bcb.pix')+emv('01',key))
  +emv('52','0000')+emv('53','986')+(amount?emv('54',amount.toFixed(2)):'')
  +emv('58','BR')+emv('59',receiver)+emv('60',city)+emv('62',emv('05','***'))+'6304';
 let crc=0xffff;
 for(let i=0;i<payload.length;i++){
  crc^=payload.charCodeAt(i)<<8;
  for(let j=0;j<8;j++)crc=(crc&0x8000)?((crc<<1)^0x1021)&0xffff:(crc<<1)&0xffff;
 }
 return payload+crc.toString(16).toUpperCase().padStart(4,'0');
}

// ---------- QR Code (byte mode, correção M, versões 1 a 12, máscara 0) ----------
const QR_BLOCKS_M=[null,
 [10,[[1,16]]],[16,[[1,28]]],[26,[[1,44]]],[18,[[2,32]]],[24,[[2,43]]],[16,[[4,27]]],
 [18,[[4,31]]],[22,[[2,38],[2,39]]],[22,[[3,36],[2,37]]],[26,[[4,43],[1,44]]],
 [30,[[1,50],[4,51]]],[22,[[6,36],[2,37]]]];
const QR_ALIGN=[null,[],[6,18],[6,22],[6,26],[6,30],[6,34],[6,22,38],[6,24,42],
 [6,26,46],[6,28,50],[6,30,54],[6,32,58]];
const QR_REMAINDER=[0,0,7,7,7,7,7,0,0,0,0,0,0];
const GF_EXP=new Uint8Array(512),GF_LOG=new Uint8Array(256);
for(let i=0,x=1;i<255;i++){GF_EXP[i]=x;GF_LOG[x]=i;x<<=1;if(x&0x100)x^=0x11d}
for(let i=255;i<512;i++)GF_EXP[i]=GF_EXP[i-255];
function gfMul(a,b){return a&&b?GF_EXP[GF_LOG[a]+GF_LOG[b]]:0}
function rsDivisor(degree){
 const result=new Uint8Array(degree);result[degree-1]=1;
 let root=1;
 for(let i=0;i<degree;i++){
  for(let j=0;j<result.length;j++){
   result[j]=gfMul(result[j],root);
   if(j+1<result.length)result[j]^=result[j+1];
  }
  root=gfMul(root,2);
 }
 return result;
}
function rsRemainder(data,divisor){
 const result=new Array(divisor.length).fill(0);
 for(const b of data){
  const factor=b^result.shift();
  result.push(0);
  for(let i=0;i<divisor.length;i++)result[i]^=gfMul(divisor[i],factor);
 }
 return result;
}
export function qrMatrix(text){
 const bytes=new TextEncoder().encode(String(text));
 let version=0,dataBits=[];
 for(let v=1;v<=12;v++){
  const capacity=QR_BLOCKS_M[v][1].reduce((n,[count,size])=>n+count*size,0);
  const lengthBits=v<10?8:16;
  if(4+lengthBits+bytes.length*8<=capacity*8){version=v;break}
 }
 if(!version)throw Error('O código Pix ficou longo demais para a placa. Use uma chave mais curta.');
 const capacity=QR_BLOCKS_M[version][1].reduce((n,[count,size])=>n+count*size,0);
 const push=(value,length)=>{for(let i=length-1;i>=0;i--)dataBits.push((value>>>i)&1)};
 push(0b0100,4);push(bytes.length,version<10?8:16);
 for(const b of bytes)push(b,8);
 push(0,Math.min(4,capacity*8-dataBits.length));
 while(dataBits.length%8)dataBits.push(0);
 for(let pad=0xec;dataBits.length<capacity*8;pad^=0xec^0x11)push(pad,8);
 const data=[];
 for(let i=0;i<dataBits.length;i+=8)data.push(dataBits.slice(i,i+8).reduce((n,b)=>n*2+b,0));
 const [ecLength,groups]=QR_BLOCKS_M[version],divisor=rsDivisor(ecLength),blocks=[];
 let offset=0;
 for(const [count,size] of groups)for(let i=0;i<count;i++){
  const block=data.slice(offset,offset+size);offset+=size;
  blocks.push({data:block,ec:Array.from(rsRemainder(block,divisor))});
 }
 const codewords=[];
 for(let i=0;i<Math.max(...blocks.map(b=>b.data.length));i++)
  for(const b of blocks)if(i<b.data.length)codewords.push(b.data[i]);
 for(let i=0;i<ecLength;i++)for(const b of blocks)codewords.push(b.ec[i]);
 const bits=[];
 for(const cw of codewords)for(let i=7;i>=0;i--)bits.push((cw>>>i)&1);
 for(let i=0;i<QR_REMAINDER[version];i++)bits.push(0);

 const size=version*4+17,modules=new Int8Array(size*size).fill(-1);
 const set=(x,y,value)=>{if(x>=0&&x<size&&y>=0&&y<size)modules[y*size+x]=value};
 const finder=(x,y)=>{
  for(let dy=-1;dy<=7;dy++)for(let dx=-1;dx<=7;dx++){
   const xx=x+dx,yy=y+dy;
   if(xx<0||xx>=size||yy<0||yy>=size)continue;
   set(xx,yy,(dx>=0&&dx<=6&&(dy===0||dy===6))||(dy>=0&&dy<=6&&(dx===0||dx===6))||(dx>=2&&dx<=4&&dy>=2&&dy<=4)?1:0);
  }
 };
 finder(0,0);finder(size-7,0);finder(0,size-7);
 for(let i=8;i<size-8;i++){set(i,6,i%2===0?1:0);set(6,i,i%2===0?1:0)}
 for(const cy of QR_ALIGN[version])for(const cx of QR_ALIGN[version]){
  if((cx===6&&cy===6)||(cx===6&&cy===size-7)||(cx===size-7&&cy===6))continue;
  for(let dy=-2;dy<=2;dy++)for(let dx=-2;dx<=2;dx++)
   set(cx+dx,cy+dy,Math.max(Math.abs(dx),Math.abs(dy))!==1?1:0);
 }
 set(8,size-8,1);
 // Reserva das informações de formato e de versão.
 for(let i=0;i<9;i++){if(modules[8*size+i]<0)set(i,8,0);if(modules[i*size+8]<0)set(8,i,0)}
 for(let i=0;i<8;i++){set(size-1-i,8,0);set(8,size-1-i,0)}
 if(version>=7)for(let i=0;i<18;i++){set(size-11+i%3,Math.floor(i/3),0);set(Math.floor(i/3),size-11+i%3,0)}
 // Dados em zigue-zague, com a máscara 0 aplicada.
 let bit=0;
 for(let right=size-1;right>=1;right-=2){
  if(right===6)right=5;
  for(let vertical=0;vertical<size;vertical++)for(let j=0;j<2;j++){
   const x=right-j,y=((right+1)&2)===0?size-1-vertical:vertical;
   if(modules[y*size+x]<0){
    let value=bit<bits.length?bits[bit++]:0;
    if((x+y)%2===0)value^=1;
    set(x,y,value);
   }
  }
 }
 // Formato: correção M (00) + máscara 0, com BCH e máscara fixa do padrão.
 let formatData=0,formatRem=formatData;
 for(let i=0;i<10;i++)formatRem=(formatRem<<1)^(((formatRem>>>9)&1)*0x537);
 const format=((formatData<<10)|(formatRem&0x3ff))^0x5412;
 const formatBit=i=>(format>>>i)&1;
 for(let i=0;i<=5;i++)set(8,i,formatBit(i));
 set(8,7,formatBit(6));set(8,8,formatBit(7));set(7,8,formatBit(8));
 for(let i=9;i<15;i++)set(14-i,8,formatBit(i));
 for(let i=0;i<8;i++)set(size-1-i,8,formatBit(i));
 for(let i=8;i<15;i++)set(8,size-15+i,formatBit(i));
 set(8,size-8,1);
 if(version>=7){
  let rem=version;
  for(let i=0;i<12;i++)rem=(rem<<1)^(((rem>>>11)&1)*0x1f25);
  const versionBits=(version<<12)|(rem&0xfff);
  for(let i=0;i<18;i++){
   const value=(versionBits>>>i)&1;
   set(size-11+i%3,Math.floor(i/3),value);set(Math.floor(i/3),size-11+i%3,value);
  }
 }
 return {version,size,modules:Uint8Array.from(modules)};
}

// ---------- Placa Pix: layout, símbolo e logo (referência do modelo do Jorge) ----------
// Placa vertical arredondada com moldura em relevo: logo/nome da empresa no
// topo, QR Code no meio (com margem e zona de silêncio livres) e símbolo do
// Pix ao lado do texto embaixo. Cores padrão do modelo: placa preta e relevo
// branco; o cliente pode trocar na aba Cores.
export function pixPlateLayout(s){
 const width=s.size,qrSize=width-14;
 const logo=!!String(s.logoPaths??'').trim(),company=!!String(s.company??'').trim();
 const label=!!String(s.text??'').trim(),symbol=s.pixSymbol!==false;
 const logoSize=Number.isFinite(s.logoSize)?Math.min(34,Math.max(12,s.logoSize)):20;
 const header=(logo?logoSize+8:0)+(company?(logo?12:16):0);
 const footer=(label||symbol)?19:0;
 const totalH=header+qrSize+footer,top=totalH/2;
 return {width,qrSize,header,footer,totalH,logoSize,
  radius:Math.min(9,width*.09),borderInset:2.4,borderWidth:1.3,
  qr:{size:qrSize,top:top-header,bottom:top-header-qrSize},
  logo:logo?{cy:top-4-logoSize/2,h:logoSize,maxW:width-20}:null,
  company:company?{cy:top-(logo?logoSize+8:0)-(logo?6:8),h:logo?8:10,maxW:width-20}:null,
  label:label?{cy:-top+9.5,h:10,cx:symbol?8:0,maxW:width*.86-(symbol?16:0)}:null,
  symbol:symbol?{cy:-top+9.5,size:14}:null};
}
// Símbolo do Pix desenhado por código: quatro pétalas (losangos de cantos
// arredondados) separadas por uma cruz, no contorno de losango do símbolo
// oficial. Coordenadas normalizadas em -0,5..0,5, sem imagem externa.
export function pixSymbolPaths(){
 const petal=(cx,cy)=>{
  const r=.22,round=.09,verts=[[0,-r],[r,0],[0,r],[-r,0]],points=[];
  for(let i=0;i<4;i++){
   const [vx,vy]=verts[i],[px,py]=verts[(i+3)%4],[nx,ny]=verts[(i+1)%4];
   const a=[vx+(px-vx)*round/r,vy+(py-vy)*round/r],b=[vx+(nx-vx)*round/r,vy+(ny-vy)*round/r];
   for(let j=0;j<=4;j++){
    const t=j/4,u=1-t;
    points.push([cx+u*u*a[0]+2*u*t*vx+t*t*b[0],cy+u*u*a[1]+2*u*t*vy+t*t*b[1]]);
   }
  }
  return points;
 };
 return [petal(0,-.28),petal(.28,0),petal(0,.28),petal(-.28,0)];
}
// Logo salva nos ajustes como JSON de contornos normalizados (traçado local).
export function parseLogoPaths(text){
 if(!String(text??'').trim())return null;
 let paths;
 try{paths=JSON.parse(text)}catch{throw Error('A logo salva ficou incompleta. Envie a imagem novamente.')}
 const valid=Array.isArray(paths)&&paths.length>=1&&paths.length<=80&&
  paths.every(line=>Array.isArray(line)&&line.length>=3&&line.length<=1200&&
   line.every(point=>Array.isArray(point)&&point.length===2&&point.every(Number.isFinite)));
 if(!valid)throw Error('A logo salva ficou incompleta. Envie a imagem novamente.');
 return paths;
}
// Traçado local da logo no navegador (mesma ideia da aba Imagem do chaveiro
// com logo): limiar por transparência ou luminância, contornos das bordas e
// simplificação. A imagem nunca sai do dispositivo; só os contornos ficam
// salvos nos ajustes. Coordenadas normalizadas pelo maior lado (0..1).
export function traceLogo(data,width,height){
 const total=width*height,fg=new Uint8Array(total);
 const corners=[0,width-1,(height-1)*width,total-1];
 const alphaBg=corners.some(i=>data[i*4+3]<35);
 const lum=i=>.23*data[i*4]+.62*data[i*4+1]+.15*data[i*4+2];
 const darkBg=corners.filter(i=>lum(i)<145).length>=3;
 let count=0;
 for(let i=0;i<total;i++){
  const alpha=data[i*4+3];
  fg[i]=alphaBg?(alpha>128?1:0):(alpha>=35&&(lum(i)<145)!==darkBg?1:0);
  count+=fg[i];
 }
 if(!count||count>total*.92)
  throw Error('Não encontrei o desenho da logo. Use uma imagem com fundo limpo e bom contraste.');
 const edges=new Map();
 const addEdge=(x1,y1,x2,y2)=>{
  const key=x1+','+y1;
  if(!edges.has(key))edges.set(key,[]);
  edges.get(key).push([x2,y2]);
 };
 for(let y=0;y<height;y++)for(let x=0;x<width;x++){
  if(!fg[y*width+x])continue;
  if(y===0||!fg[(y-1)*width+x])addEdge(x,y,x+1,y);
  if(x===width-1||!fg[y*width+x+1])addEdge(x+1,y,x+1,y+1);
  if(y===height-1||!fg[(y+1)*width+x])addEdge(x+1,y+1,x,y+1);
  if(x===0||!fg[y*width+x-1])addEdge(x,y+1,x,y);
 }
 const loops=[];
 for(const [start,ends] of edges){
  while(ends.length){
   const first=start.split(',').map(Number),loop=[first];
   let current=ends.pop();
   while(current&&(current[0]!==first[0]||current[1]!==first[1])){
    loop.push(current);
    const next=edges.get(current[0]+','+current[1]);
    current=next&&next.length?next.pop():null;
   }
   if(loop.length>=4)loops.push(loop);
  }
 }
 const area=loop=>Math.abs(loop.reduce((n,[x,y],i)=>{
  const [u,v]=loop[(i+1)%loop.length];return n+x*v-y*u},0))/2;
 const simplify=(loop,epsilon)=>{
  const clean=loop.filter((point,i)=>{
   const prev=loop[(i+loop.length-1)%loop.length],next=loop[(i+1)%loop.length];
   return (point[0]-prev[0])*(next[1]-point[1])!==(point[1]-prev[1])*(next[0]-point[0]);
  });
  if(clean.length<4)return clean;
  const keep=new Uint8Array(clean.length);keep[0]=1;
  const stack=[[0,clean.length-1]];
  keep[clean.length-1]=1;
  while(stack.length){
   const [a,b]=stack.pop(),[ax,ay]=clean[a],[bx,by]=clean[b];
   const length=Math.hypot(bx-ax,by-ay)||1;
   let best=epsilon,index=-1;
   for(let i=a+1;i<b;i++){
    const distance=Math.abs((clean[i][0]-ax)*(by-ay)-(clean[i][1]-ay)*(bx-ax))/length;
    if(distance>best){best=distance;index=i}
   }
   if(index>0){keep[index]=1;stack.push([a,index],[index,b])}
  }
  return clean.filter((_,i)=>keep[i]);
 };
 let paths=loops.filter(loop=>area(loop)>=4)
  .sort((a,b)=>area(b)-area(a)).slice(0,80);
 if(!paths.length)throw Error('A logo ficou pequena demais. Envie uma imagem maior.');
 for(let epsilon=1;epsilon<=8;epsilon*=1.7){
  const simplified=paths.map(loop=>simplify(loop,epsilon)).filter(loop=>loop.length>=3);
  if(simplified.reduce((n,loop)=>n+loop.length,0)<=700||epsilon>4){paths=simplified;break}
 }
 const scale=Math.max(width,height),round=n=>Math.round(n/scale*100000)/100000;
 return paths.map(loop=>loop.map(([x,y])=>[round(x),round(y)]));
}

// ---------- Litofania: grade de cinza e malha manual ----------
export function encodeGrid(width,height,values){
 let binary='';
 for(let i=0;i<values.length;i+=8192)
  binary+=String.fromCharCode(...values.subarray(i,i+8192));
 return width+','+height+','+btoa(binary);
}
export function parseGrid(text){
 const match=/^(\d+),(\d+),([A-Za-z0-9+/=]+)$/.exec(String(text??''));
 if(!match)throw Error('Envie uma foto para gerar a litofania.');
 const width=Number(match[1]),height=Number(match[2]);
 if(width<8||height<8||width>128||height>128)throw Error('A foto ficou grande demais. Envie novamente para reduzir.');
 const binary=atob(match[3]);
 if(binary.length!==width*height)throw Error('A foto salva ficou incompleta. Envie a imagem novamente.');
 const values=new Uint8Array(width*height);
 for(let i=0;i<values.length;i++)values[i]=binary.charCodeAt(i);
 return {width,height,values};
}
export function sampleGrid(){
 const width=56,height=56,values=new Uint8Array(width*height);
 for(let y=0;y<height;y++)for(let x=0;x<width;x++){
  const dx=(x-width/2)/(width/2),dy=(y-height/2)/(height/2),d=Math.hypot(dx,dy);
  const heart=Math.pow(dx*dx+dy*dy-0.55,3)-dx*dx*Math.pow(-dy,3);
  values[y*width+x]=heart<0?40:Math.round(235-70*Math.max(0,1-d));
 }
 return encodeGrid(width,height,values);
}
function boxInto(positions,indices,x,y,z,w,d,h){
 const base=positions.length/3;
 const corners=[[x,y,z],[x+w,y,z],[x+w,y+d,z],[x,y+d,z],
  [x,y,z+h],[x+w,y,z+h],[x+w,y+d,z+h],[x,y+d,z+h]];
 for(const c of corners)positions.push(...c);
 const faces=[[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],
  [1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]];
 for(const f of faces)indices.push(base+f[0],base+f[1],base+f[2]);
}
function manualMesh(id,label,positions,indices,plateZ){
 let min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity];
 for(let i=0;i<positions.length;i+=3)for(let k=0;k<3;k++){
  min[k]=Math.min(min[k],positions[i+k]);max[k]=Math.max(max[k],positions[i+k]);
 }
 return {id,label,positions:Float32Array.from(positions),indices:Uint32Array.from(indices),
  width:max[0]-min[0],depth:max[1]-min[1],height:max[2]-min[2],plateZ,layerZ:max[2]};
}
export function lithophaneMesh(s){
 const {width:gw,height:gh,values}=parseGrid(s.grid||sampleGrid());
 const width=s.width,height=width*gh/gw,base=s.base,depth=s.depth;
 const contrast=s.contrast??1.1,invert=!!s.invert,frame=!!s.frame,fw=frame?s.frameWidth:0;
 const lift=frame?3:0,positions=[],indices=[];
 const zAt=(x,y)=>{
  let v=values[y*gw+x]/255;
  v=Math.min(1,Math.max(0,(v-.5)*contrast+.5));
  if(invert)v=1-v;
  return lift+base+depth*(1-v);
 };
 const px=x=>-width/2+width*x/(gw-1),py=y=>height/2-height*y/(gh-1);
 for(let y=0;y<gh;y++)for(let x=0;x<gw;x++)positions.push(px(x),py(y),zAt(x,y));
 const bottom=positions.length/3;
 positions.push(-width/2,-height/2,lift,width/2,-height/2,lift,width/2,height/2,lift,-width/2,height/2,lift);
 for(let y=0;y<gh-1;y++)for(let x=0;x<gw-1;x++){
  const a=y*gw+x,b=a+1,c=a+gw,d=c+1;
  indices.push(a,c,b,b,c,d);
 }
 indices.push(bottom,bottom+1,bottom+2,bottom,bottom+2,bottom+3);
 const edge=(points,cornerA,cornerB)=>{
  for(let i=0;i<points.length-1;i++){
   const a=points[i],b=points[i+1];
   indices.push(a,bottom+cornerA,b,b,bottom+cornerA,bottom+cornerB);
  }
 };
 // Laterais ligando a borda da superfície ao fundo plano.
 const top=Array.from({length:gw},(_,x)=>x),bottomRow=Array.from({length:gw},(_,x)=>(gh-1)*gw+x);
 const left=Array.from({length:gh},(_,y)=>y*gw),right=Array.from({length:gh},(_,y)=>y*gw+gw-1);
 const side=(points,flip)=>{
  for(let i=0;i<points.length-1;i++){
   const a=points[i],b=points[i+1];
   const pa=positions.slice(a*3,a*3+3),pb=positions.slice(b*3,b*3+3);
   const start=positions.length/3;
   positions.push(...pa,...pb,pa[0],pa[1],lift,pb[0],pb[1],lift);
   if(flip)indices.push(start,start+2,start+1,start+1,start+2,start+3);
   else indices.push(start,start+1,start+2,start+1,start+3,start+2);
  }
 };
 side(top,true);side(bottomRow,false);side(left,false);side(right,true);
 const photo=manualMesh('litofania','Foto em relevo',positions,indices,lift+base);
 if(!frame)return {parts:[photo],info:{grid:[gw,gh],width,height}};
 const fp=[],fi=[],frameH=lift+base+depth+.8,totalW=width+2*fw,totalH=height+2*fw;
 boxInto(fp,fi,-totalW/2,height/2,0,totalW,fw,frameH);
 boxInto(fp,fi,-totalW/2,-height/2-fw,0,totalW,fw,frameH);
 boxInto(fp,fi,-width/2-fw,-height/2,0,fw,height,frameH);
 boxInto(fp,fi,width/2,-height/2,0,fw,height,frameH);
 // Pés de apoio para a placa ficar em pé contra a luz.
 for(const x of[-width/3,width/3])boxInto(fp,fi,x-7,-height/2-fw-9,0,14,totalH+18,3);
 const frameMesh=manualMesh('moldura','Moldura e apoio',fp,fi,frameH+1);
 return {parts:[photo,frameMesh],info:{grid:[gw,gh],width:totalW,height:totalH}};
}

// ---------- Geometria (executada no Worker de modelos do editor) ----------
function afGeo({CrossSection:C,Manifold:M}){
 const owned=[],own=x=>{owned.push(x);return x};
 const section=(rings,rule='NonZero')=>own(new C(rings,rule));
 const offset=(a,d)=>own(a.offset(d,'Round',2,40));
 const move=(a,x,y)=>own(a.translate([x,y]));
 const box=(w,h,x=0,y=0)=>move(own(C.square([w,h],true)),x,y);
 const disk=(x,y,r)=>move(own(C.circle(r,56)),x,y);
 const roundRect=(w,h,r,x=0,y=0)=>offset(box(Math.max(.1,w-2*r),Math.max(.1,h-2*r),x,y),r);
 const capsule=(p,q,r)=>own(own(disk(p[0],p[1],r).add(disk(q[0],q[1],r))).hull());
 const signedArea=ring=>ring.reduce((n,[x,y],i)=>{const [u,v]=ring[(i+1)%ring.length];return n+x*v-y*u},0);
 const outer=a=>section(a.toPolygons().filter(ring=>signedArea(ring)>0));
 const bounds=a=>{const b=a.bounds();return {min:b.min,max:b.max,w:b.max[0]-b.min[0],h:b.max[1]-b.min[1],
  cx:(b.min[0]+b.max[0])/2,cy:(b.min[1]+b.max[1])/2}};
 // Arte normalizada do editor (0..1, y para baixo) vira seção centrada.
 const artSection=paths=>{
  if(!paths?.length)throw Error('Confira a arte e gere novamente.');
  const rings=paths.map(line=>line.map(([x,y])=>[x,1-y]));
  const inside=(point,ring)=>{
   let hit=false;
   for(let i=0,j=ring.length-1;i<ring.length;j=i++){
    const [xi,yi]=ring[i],[xj,yj]=ring[j];
    if((yi>point[1])!==(yj>point[1])&&point[0]<(xj-xi)*(point[1]-yi)/(yj-yi)+xi)hit=!hit;
   }
   return hit;
  };
  // Contorno externo positivo e vazado negativo, independente da origem da arte.
  const oriented=rings.map((ring,i)=>{
   const depth=rings.filter((other,j)=>j!==i&&inside(ring[0],other)).length;
   const wantPositive=depth%2===0;
   return (signedArea(ring)>0)===wantPositive?ring:[...ring].reverse();
  });
  const sec=section(oriented);
  if(sec.isEmpty())throw Error('A arte ficou vazia. Confira o desenho.');
  return sec;
 };
 const fit=(sec,maxW,maxH)=>{
  const b=bounds(sec),scale=Math.min(maxW/b.w,maxH/b.h);
  return {sec:own(move(sec,-b.cx,-b.cy).scale(scale)),w:b.w*scale,h:b.h*scale,scale};
 };
 const extrude=(sec,z,h)=>own(own(sec.extrude(h)).translate([0,0,z]));
 const union=list=>own(M.union(list));
 const subtract=(a,b)=>own(a.subtract(b));
 const range=(s,limits,label)=>{
  for(const [key,min,max] of limits)
   if(!Number.isFinite(s?.[key])||s[key]<min||s[key]>max)
    throw Error('Confira as medidas '+label+'.');
 };
 // Pontes entre ilhas para a peça sair em um corpo só.
 const joinIslands=(sec,radius)=>{
  let profile=sec;
  const loops=own(sec.simplify(.03)).toPolygons().filter(ring=>signedArea(ring)>0);
  if(loops.length>70)throw Error('Use uma arte com menos detalhes.');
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
   profile=own(profile.add(capsule(p,q,radius)));
   const old=group[j];
   for(let k=0;k<group.length;k++)if(group[k]===old)group[k]=group[i];
  }
  return profile;
 };
 const finish=(manifold,label,id,part,plateZ)=>{
  const mesh=part(own(manifold.simplify(.0001)),label,id,own);
  mesh.plateZ=plateZ;mesh.layerZ=mesh.height;
  return mesh;
 };
 const dispose=()=>{for(let i=owned.length-1;i>=0;i--)owned[i].delete()};
 return {C,M,own,section,offset,move,box,disk,roundRect,capsule,signedArea,outer,bounds,
  artSection,fit,extrude,union,subtract,range,joinIslands,finish,dispose};
}

function buildCakeTopper(lib,{settings:s,paths},part){
 const g=afGeo(lib);
 try{
  g.range(s,[['width',60,190],['border',1.5,8],['plate',2,5],['relief',.6,2.4],['stick',25,100]],'do topo de bolo');
  const namePaths=paths.filter(line=>line[0][1]<.53),agePaths=paths.filter(line=>line[0][1]>=.53);
  if(!namePaths.length)throw Error('Digite o nome do topo de bolo.');
  const name=g.fit(g.artSection(namePaths),s.width,s.width*.5);
  const age=agePaths.length?g.fit(g.artSection(agePaths),s.width*.8,s.width*.34):null;
  const gap=age?4:0,totalH=name.h+gap+(age?age.h:0);
  const nameY=totalH/2-name.h/2,ageY=age?-totalH/2+age.h/2:0;
  const plaqueW=Math.max(name.w,age?age.w:0)+2*s.border,plaqueH=totalH+2*s.border;
  let profile=g.roundRect(plaqueW,plaqueH,Math.min(8,plaqueH/3),0,0);
  const stickX=Math.min(plaqueW/4,42);
  for(const x of[-stickX,stickX])
   profile=g.own(profile.add(g.capsule([x,-plaqueH/2+4],[x,-plaqueH/2-s.stick+3.5],3.5)));
  const body=g.extrude(profile,0,s.plate);
  const reliefs=[g.extrude(g.move(name.sec,0,nameY),s.plate-.02,s.relief+.02)];
  if(age)reliefs.push(g.extrude(g.move(age.sec,0,ageY),s.plate-.02,s.relief+.02));
  const mesh=g.finish(g.union([body,...reliefs]),'Topo de bolo','topo',part,s.plate);
  return {parts:[mesh],warnings:['Imprima deitado, com o nome para cima. Espete os palitos no bolo só na hora de montar.'],
   info:{novos:true}};
 }finally{g.dispose()}
}

function buildLetterCutter(lib,{settings:s,paths},part){
 const g=afGeo(lib);
 try{
  g.range(s,[['size',20,85],['wall',1.2,3.2],['height',12,26]],'do cortador de letras');
  const art=g.artSection(paths),b=g.bounds(art);
  const scale=s.size/b.h;
  const scaled=g.own(g.move(art,-b.cx,-b.cy).scale(scale));
  // Agrupa os contornos por sobreposição horizontal: cada grupo é uma letra.
  const rings=scaled.toPolygons().filter(ring=>g.signedArea(ring)>0);
  if(!rings.length||rings.length>90)throw Error('Use um texto mais curto ou uma fonte com menos detalhes.');
  const items=rings.map(ring=>{
   const xs=ring.map(p=>p[0]);
   return {ring,min:Math.min(...xs),max:Math.max(...xs)};
  }).sort((a,b2)=>a.min-b2.min);
  const clusters=[];
  for(const item of items){
   const last=clusters[clusters.length-1];
   if(last&&item.min<=last.max+.5){last.rings.push(item.ring);last.max=Math.max(last.max,item.max)}
   else clusters.push({rings:[item.ring],min:item.min,max:item.max});
  }
  if(clusters.length>16)throw Error('Use até 16 letras ou números por projeto.');
  const cutters=clusters.map(cluster=>{
   const filled=g.section(cluster.rings);
   const cb=g.bounds(filled);
   const centered=g.move(filled,-cb.cx,-cb.cy);
   const pieces=[];
   // Ponta de corte afunilada, parede e aba de apoio no topo.
   const tip=Math.min(2.2,s.height*.25);
   for(let i=0;i<3;i++){
    const t=.45+.55*(i+1)/3;
    const ring=g.own(g.offset(centered,s.wall*t).subtract(centered));
    pieces.push(g.extrude(ring,tip*i/3,tip/3+.02));
   }
   pieces.push(g.extrude(g.own(g.offset(centered,s.wall).subtract(centered)),tip,s.height-tip-3+.02));
   const flange=g.own(g.offset(centered,s.wall+3).subtract(centered));
   pieces.push(g.extrude(flange,s.height-3,3));
   return {solid:g.union(pieces),w:cb.w+2*(s.wall+3),h:cb.h+2*(s.wall+3)};
  });
  const spacing=6,limit=230,placed=[];let x=0,y=0,rowH=0,maxX=0;
  for(const cutter of cutters){
   if(cutter.w>limit)throw Error('Uma letra ficou larga demais para a mesa. Reduza o tamanho.');
   if(x>0&&x+cutter.w>limit){x=0;y+=rowH+spacing;rowH=0}
   if(y+cutter.h>limit)throw Error('As letras não cabem em uma mesa de 230 × 230 mm. Divida em dois projetos.');
   placed.push(g.own(cutter.solid.translate([x+cutter.w/2,y+cutter.h/2,0])));
   x+=cutter.w+spacing;maxX=Math.max(maxX,x-spacing);rowH=Math.max(rowH,cutter.h);
  }
  const all=g.own(g.union(placed).translate([-maxX/2,-(y+rowH)/2,0]));
  const mesh=g.finish(all,'Cortadores de letras','letras',part,s.height-3);
  return {parts:[mesh],warnings:['Imprima com a aba de apoio para baixo e a ponta de corte para cima. Confira o encaixe na massa antes de produzir em série.'],
   info:{novos:true,count:clusters.length}};
 }finally{g.dispose()}
}

function buildPixPlate(lib,{settings:s,paths},part){
 const g=afGeo(lib);
 try{
  g.range(s,[['size',55,150],['plate',2,5],['relief',.6,1.8]],'da placa QR Code Pix');
  const payload=pixPayload(s),qr=qrMatrix(payload);
  const layout=pixPlateLayout(s),logoPaths=parseLogoPaths(s.logoPaths);
  const company=String(s.company??'').trim(),label=String(s.text??'').trim();
  // Arte de texto: empresa na metade de cima, texto do rodapé na de baixo
  // (afNovosArt compõe as duas faixas); com um texto só, todos os contornos
  // são dele, como nas placas salvas antes desta melhoria.
  const companyPaths=company?(label?paths.filter(line=>line[0][1]<.5):paths):[];
  const labelPaths=label?(company?paths.filter(line=>line[0][1]>=.5):paths):[];
  // QR Code na faixa do meio: margem lateral e zona de silêncio de 4 módulos
  // livres de logo, textos, símbolo e moldura.
  const positions=[],indices=[];
  const module=layout.qrSize/(qr.size+8),origin=-layout.qrSize/2+4*module;
  const topY=layout.qr.top-4*module;
  for(let row=0;row<qr.size;row++){
   let runStart=-1;
   for(let col=0;col<=qr.size;col++){
    const dark=col<qr.size&&qr.modules[row*qr.size+col];
    if(dark&&runStart<0)runStart=col;
    if(!dark&&runStart>=0){
     boxInto(positions,indices,origin+runStart*module,topY-(row+1)*module,s.plate,
      (col-runStart)*module,module,s.relief);
     runStart=-1;
    }
   }
  }
  const qrMesh=manualMesh('placa-qr','Placa QR Code Pix',positions,indices,s.plate);
  // Placa arredondada, moldura e relevos em um sólido só (vários corpos de
  // relevo sobre a placa), como no modelo de referência.
  const solids=[g.extrude(g.roundRect(layout.width,layout.totalH,layout.radius),0,s.plate)];
  const inset=layout.borderInset,ring=layout.borderWidth;
  const frame=g.own(g.roundRect(layout.width-2*inset,layout.totalH-2*inset,
   Math.max(2,layout.radius-inset)).subtract(
   g.roundRect(layout.width-2*(inset+ring),layout.totalH-2*(inset+ring),
    Math.max(1.5,layout.radius-inset-ring))));
  solids.push(g.extrude(frame,s.plate-.02,s.relief+.02));
  const relief=(sec,cx,cy)=>solids.push(g.extrude(g.move(sec,cx,cy),s.plate-.02,s.relief+.02));
  if(logoPaths&&layout.logo){
   const logo=g.fit(g.artSection(logoPaths),layout.logo.maxW,layout.logo.h);
   relief(logo.sec,0,layout.logo.cy);
  }
  if(companyPaths.length&&layout.company){
   const text=g.fit(g.artSection(companyPaths),layout.company.maxW,layout.company.h);
   relief(text.sec,0,layout.company.cy);
  }
  let labelWidth=0;
  if(labelPaths.length&&layout.label){
   const text=g.fit(g.artSection(labelPaths),layout.label.maxW,layout.label.h);
   labelWidth=text.w;
   relief(text.sec,layout.label.cx,layout.label.cy);
  }
  if(layout.symbol){
   const size=layout.symbol.size;
   const cx=label?layout.label.cx-labelWidth/2-size/2-3:0;
   const rings=pixSymbolPaths().map(line=>line.map(([x,y])=>[x*size+cx,y*size+layout.symbol.cy]));
   relief(g.section(rings),0,0);
  }
  const plateMesh=g.finish(g.union(solids),'Placa QR Code Pix','placa-qr',part,s.plate);
  return {parts:[plateMesh,qrMesh],
   warnings:['Confira a leitura do QR Code com o aplicativo do banco antes de imprimir em quantidade. Mantenha contraste forte entre a placa e os módulos; se o aplicativo não ler módulos claros sobre placa escura, troque as cores na aba Cores.'],
   info:{novos:true,version:qr.version}};
 }finally{g.dispose()}
}

function buildLithophane(lib,{settings:s},part){
 const g=afGeo(lib);
 try{
  g.range(s,[['width',60,190],['base',.7,2.2],['depth',1,3.6],['contrast',.6,1.8],['frameWidth',3,12]],'da litofania');
  const result=lithophaneMesh(s);
  return {...result,warnings:['Imprima com a foto para cima, em filamento branco ou claro, e confira contra a luz. Camadas finas mostram mais detalhes.'],
   info:{...result.info,novos:true}};
 }finally{g.dispose()}
}

function buildLogoKeychain(lib,{settings:s,paths},part){
 const g=afGeo(lib);
 try{
  g.range(s,[['size',28,95],['border',1.5,6],['plate',2,5],['relief',.6,2.2],['diameter',3,8],['ringWall',1.6,3.5]],'do chaveiro com logo');
  if(!['plaque','contour'].includes(s.style)||!['left','right','top'].includes(s.ringSide))
   throw Error('Escolha o formato e a posição da argola.');
  const art=g.fit(g.artSection(paths),s.size,s.size);
  let profile;
  if(s.style==='plaque'){
   profile=g.roundRect(art.w+2*s.border,art.h+2*s.border,Math.min(7,(art.h+2*s.border)/3),0,0);
  }else{
   profile=g.joinIslands(g.offset(g.outer(art.sec),s.border),Math.max(1.2,s.border*.6));
  }
  const b=g.bounds(profile),radius=s.diameter/2,over=radius+s.ringWall*.55;
  const center=s.ringSide==='top'?[0,b.max[1]+over]:
   [s.ringSide==='left'?b.min[0]-over:b.max[0]+over,0];
  let near,dist=Infinity;
  for(const loop of profile.toPolygons())for(let i=0;i<loop.length;i++){
   const [x,y]=loop[i],[u,v]=loop[(i+1)%loop.length],dx=u-x,dy=v-y;
   const f=Math.min(1,Math.max(0,((center[0]-x)*dx+(center[1]-y)*dy)/(dx*dx+dy*dy||1)));
   const p=[x+dx*f,y+dy*f],d=Math.hypot(center[0]-p[0],center[1]-p[1]);
   if(d<dist){near=p;dist=d}
  }
  const eye=g.disk(center[0],center[1],radius+s.ringWall);
  const neck=g.capsule(center,near,Math.min(3,s.ringWall+.65));
  const stock=g.outer(g.own(g.own(profile.add(eye)).add(neck)));
  const cut=g.own(stock.subtract(g.disk(center[0],center[1],radius)));
  const body=g.extrude(cut,0,s.plate);
  const relief=g.extrude(art.sec,s.plate-.02,s.relief+.02);
  const mesh=g.finish(g.union([body,relief]),'Chaveiro com logo','chaveiro-logo',part,s.plate);
  return {parts:[mesh],warnings:['Imprima com a logo para cima e teste o encaixe da argola antes de produzir em série.'],
   info:{novos:true}};
 }finally{g.dispose()}
}

function buildPhoneStand(lib,{settings:s,paths},part){
 const g=afGeo(lib);
 try{
  g.range(s,[['width',65,120],['depth',85,140],['slot',13,26],['angle',62,84],
   ['backHeight',80,150],['thickness',4,9],['lip',10,28],['relief',.6,2]],'do suporte de celular');
  const t=s.thickness,D=s.depth,lean=s.backHeight/Math.tan(s.angle*Math.PI/180);
  const backFoot=D-t-s.slot;
  if(backFoot-t-lean<8)throw Error('Aumente a profundidade ou reduza o ângulo para o encosto caber na base.');
  const profile=g.section([[[0,0],[D,0],[D,t+s.lip],[D-t,t+s.lip],[D-t,t],
   [backFoot,t],[backFoot-lean,s.backHeight],[backFoot-lean-t,s.backHeight],
   [backFoot-t,t],[0,t]]]);
  const stand=g.own(g.own(profile.extrude(s.width)).rotate([90,0,0]));
  const centered=g.own(stand.translate([-D/2,s.width/2,0]));
  const slotCut=g.own(g.own(g.box(t+1,s.lip+t+2,D-t/2,(t+s.lip)/2).extrude(16)).rotate([90,0,0]));
  const slotPlaced=g.own(slotCut.translate([-D/2,8,0]));
  const body=g.subtract(centered,slotPlaced);
  const mesh=g.finish(body,'Suporte de celular','suporte',part,s.backHeight+1);
  const parts=[mesh];
  if(paths?.length){
   const text=g.fit(g.artSection(paths),s.width*.74,Math.max(5,s.slot-3));
   const raised=g.own(g.own(text.sec.extrude(s.relief+.02)).rotate([0,0,90]));
   const placed=g.own(raised.translate([backFoot+s.slot/2-D/2,0,t-.02]));
   parts.push(g.finish(placed,'Nome em relevo','suporte-nome',part,-1));
  }
  return {parts,warnings:['Imprima deitado sobre a base, sem suportes. Confira o encaixe do aparelho com a capa antes de produzir em série.'],
   info:{novos:true}};
 }finally{g.dispose()}
}

// Extração de malha das ferramentas novas. Diferente do wt() do editor, aceita
// vários sólidos na mesma parte (cada letra do cortador, letras do nome em
// relevo e do texto da placa Pix são corpos separados de propósito).
function afNovosPartMesh(manifold,label,id,own){
 if(manifold.isEmpty()||manifold.status()!=='NoError')
  throw Error('A geometria de '+label.toLowerCase()+' não pôde ser fechada.');
 const mesh=manifold.getMesh();
 const positions=new Float32Array(mesh.vertProperties.length/mesh.numProp*3);
 for(let i=0;i<positions.length/3;i++)
  positions.set(mesh.vertProperties.subarray(i*mesh.numProp,i*mesh.numProp+3),i*3);
 const {min,max}=manifold.boundingBox();
 return {id,label,positions,indices:new Uint32Array(mesh.triVerts),
  width:max[0]-min[0],depth:max[1]-min[1],height:max[2]-min[2]};
}

export function novosModelCode(){
 // Nomes com prefixo af para não colidir com identificadores do bundle do editor.
 const rename=fn=>fn.toString()
  .replace(/\bpixNormalize\b/g,'afPixNormalize').replace(/\bemv\b/g,'afEmv')
  .replace(/\bpixPayload\b/g,'afPixPayload').replace(/\bqrMatrix\b/g,'afQrMatrix')
  .replace(/\bQR_BLOCKS_M\b/g,'afQrBlocks').replace(/\bQR_ALIGN\b/g,'afQrAlign')
  .replace(/\bQR_REMAINDER\b/g,'afQrRemainder').replace(/\bGF_EXP\b/g,'afGfExp')
  .replace(/\bGF_LOG\b/g,'afGfLog').replace(/\bgfMul\b/g,'afGfMul')
  .replace(/\brsDivisor\b/g,'afRsDivisor').replace(/\brsRemainder\b/g,'afRsRemainder')
  .replace(/\bparseGrid\b/g,'afParseGrid').replace(/\bsampleGrid\b/g,'afSampleGrid')
  .replace(/\bencodeGrid\b/g,'afEncodeGrid').replace(/\bboxInto\b/g,'afBoxInto')
  .replace(/\bpixPlateLayout\b/g,'afPixLayout').replace(/\bpixSymbolPaths\b/g,'afPixSymbol')
  .replace(/\bparseLogoPaths\b/g,'afLogoPaths')
  .replace(/\bmanualMesh\b/g,'afManualMesh').replace(/\blithophaneMesh\b/g,'afLithophaneMesh');
 return 'const afGeo='+afGeo.toString()+',afPixNormalize='+rename(pixNormalize)+
  ',afEmv='+rename(emv)+',afPixPayload='+rename(pixPayload)+
  ',afQrBlocks='+JSON.stringify(QR_BLOCKS_M)+',afQrAlign='+JSON.stringify(QR_ALIGN)+
  ',afQrRemainder='+JSON.stringify(QR_REMAINDER)+
  ',afGfPair=(()=>{const e=new Uint8Array(512),l=new Uint8Array(256);'+
  'for(let i=0,x=1;i<255;i++){e[i]=x;l[x]=i;x<<=1;if(x&0x100)x^=0x11d}'+
  'for(let i=255;i<512;i++)e[i]=e[i-255];return [e,l]})(),afGfExp=afGfPair[0],afGfLog=afGfPair[1]'+
  ',afGfMul='+rename(gfMul)+',afRsDivisor='+rename(rsDivisor)+
  ',afRsRemainder='+rename(rsRemainder)+',afQrMatrix='+rename(qrMatrix)+
  ',afParseGrid='+rename(parseGrid)+',afSampleGrid='+rename(sampleGrid)+
  ',afEncodeGrid='+rename(encodeGrid)+
  ',afBoxInto='+rename(boxInto)+',afManualMesh='+rename(manualMesh)+
  ',afPixLayout='+rename(pixPlateLayout)+',afPixSymbol='+rename(pixSymbolPaths)+
  ',afLogoPaths='+rename(parseLogoPaths)+
  ',afLithophaneMesh='+rename(lithophaneMesh)+
  ',afBuildCakeTopper='+rename(buildCakeTopper)+',afBuildLetterCutter='+rename(buildLetterCutter)+
  ',afBuildPixPlate='+rename(buildPixPlate)+',afBuildLithophane='+rename(buildLithophane)+
  ',afBuildLogoKeychain='+rename(buildLogoKeychain)+',afBuildPhoneStand='+rename(buildPhoneStand)+
  ',afNovosPartMesh='+afNovosPartMesh.toString()+';\n';
}

// ---------- Editor (campos, arte inicial e informações) ----------
function afNovosProduct(id){
 return ['topo-bolo','cortador-letras','placa-qr-pix','litofania','chaveiro-logo','suporte-celular'].includes(id);
}
function afNovosNoImage(id){return afNovosProduct(id)&&id!=='chaveiro-logo'}
function afNovosPart(id){
 return ['topo','letras','placa-qr','litofania','moldura','chaveiro-logo','suporte','suporte-nome'].includes(id);
}
function afNovosTabLabel(id,tab){
 if(tab==='medidas')return ['topo-bolo','cortador-letras','suporte-celular'].includes(id)?'Nome':
  id==='litofania'?'Foto':id==='placa-qr-pix'?'Pix':'Essencial';
 return {'topo-bolo':'Palitos','cortador-letras':'Parede','placa-qr-pix':'Placa',
  'litofania':'Moldura','chaveiro-logo':'Argola','suporte-celular':'Ângulo'}[id]||'Peças';
}
function afFitPaths(paths,x,y,w,h){
 let minX=Infinity,maxX=-Infinity,minY=Infinity,maxY=-Infinity;
 for(const line of paths)for(const [px,py] of line){
  minX=Math.min(minX,px);maxX=Math.max(maxX,px);minY=Math.min(minY,py);maxY=Math.max(maxY,py);
 }
 const scale=Math.min(w/(maxX-minX),h/(maxY-minY));
 const ox=x+(w-(maxX-minX)*scale)/2,oy=y+(h-(maxY-minY)*scale)/2;
 return paths.map(line=>line.map(([px,py])=>[ox+(px-minX)*scale,oy+(py-minY)*scale]));
}
function afNovosExample(){
 const star=Array.from({length:10},(_,i)=>{
  const angle=-Math.PI/2+i*Math.PI/5,r=i%2?.21:.42;
  return [.5+r*Math.cos(angle),.5+r*Math.sin(angle)];
 });
 const circle=Array.from({length:40},(_,i)=>{
  const angle=i/40*2*Math.PI;return [.5+.13*Math.cos(angle),.5+.13*Math.sin(angle)];
 });
 return {name:'Logo de exemplo',example:true,paths:[star,circle]};
}
function afNovosArt(s,id){
 if(id==='chaveiro-logo')return afNovosExample();
 if(id==='litofania')
  return {name:'Exemplo',example:true,paths:[[[.1,.1],[.9,.1],[.9,.9],[.1,.9]]]};
 if(id==='placa-qr-pix'){
  const company=String(s.company??'').trim(),label=String(s.text??'').trim();
  if(!company&&!label)
   return {name:'Exemplo',example:true,paths:[[[.1,.1],[.9,.1],[.9,.9],[.1,.9]]]};
  if(!company)return afNameArt(s);
  const companyArt=afNameArt({...s,text:company});
  if(companyArt.error)return {...companyArt,name:'Placa QR Code Pix'};
  const composed=afFitPaths(companyArt.paths,.04,.04,.92,.42);
  if(label){
   const labelArt=afNameArt(s);
   if(labelArt.error)return labelArt;
   composed.push(...afFitPaths(labelArt.paths,.04,.54,.92,.42));
  }
  return {name:company,example:false,paths:composed};
 }
 if(id==='topo-bolo'){
  const name=afNameArt(s);
  if(name.error)return name;
  const ageText=String(s.age??'').trim();
  if(!ageText)return {name:name.name,example:false,paths:afFitPaths(name.paths,.04,.08,.92,.84)};
  const age=afNameArt({...s,text:ageText});
  if(age.error)return age;
  return {name:name.name+' · '+ageText,example:false,
   paths:[...afFitPaths(name.paths,.04,.04,.92,.44),...afFitPaths(age.paths,.14,.56,.72,.4)]};
 }
 return afNameArt(s);
}
function afNovosBadge(h,s,art,id){
 const titles={'topo-bolo':'Topo de bolo','cortador-letras':'Cortador de letras',
  'placa-qr-pix':'Placa QR Code Pix','litofania':'Foto em relevo (litofania)',
  'chaveiro-logo':'Chaveiro com logo','suporte-celular':'Suporte de celular'};
 return h('section',{className:'af-pencil-badge'},
  art.error?h('p',{className:'form-error',role:'alert'},art.error):
   h('div',null,h('span',null,'Ferramenta'),h('strong',null,titles[id]||'Estúdio 3D')));
}
function afNovosInfo(h,model){
 const p=model.parts[0],mm=v=>v.toFixed(1).replace('.',',');
 const item=(label,value)=>h('div',null,h('small',null,label),h('strong',null,value));
 return h('div',{className:'af-si-info af-mini-info',role:'status'},
  h('div',{className:'af-si-summary'},
   item('Peças',String(model.parts.length)),
   item('Largura × profundidade × altura',[p.width,p.depth,p.height].map(mm).join(' × ')+' mm'),
   model.info?.version&&item('QR Code','Versão '+model.info.version),
   model.info?.count&&item('Letras',String(model.info.count))));
}
function afNovosFields(h,tab,s,b,change,Select,Toggle,id){
 if(tab==='cores')return afMiniFields(h,tab,s,b,change,Select,Toggle);
 const grid=(...children)=>h('div',{className:'field-grid'},...children);
 const hint=text=>h('p',{className:'field-hint'},text);
 const choose=(key,label,options)=>h(Select,{label,value:s[key],options,onChange:change(key)});
 const panel=(name,...children)=>h('div',{className:'fields af-mini-fields','data-section':name,hidden:tab!==name},...children);
 const textField=(key,label,maxLength,placeholder)=>h('label',{className:'field'},h('span',null,label),
  h('input',{className:'af-pencil-text',type:'text',autoComplete:'off',maxLength,value:s[key]??'',
   placeholder,onChange:e=>change(key)(e.target.value)}));
 const nameFields=(label,maxLength)=>[
  textField('text',label,maxLength,'Ex. Sofia'),
  h(afFontPicker,{value:s.font,change:change('font'),Select}),
  afLetterPicker(h,s,change),afLetterSpacing(h,s,change)];
 if(id==='topo-bolo')return h('div',null,
  panel('medidas',...nameFields('Nome no topo',24),
   textField('age','Idade (opcional)',12,'Ex. 5 anos'),
   grid(b('width','Largura do nome',60,190,1),b('relief','Relevo',.6,2.4,.1)),
   hint('A idade aparece abaixo do nome. Deixe vazia para usar só o nome.')),
  panel('peca',grid(b('plate','Espessura da placa',2,5,.1),b('border','Borda da placa',1.5,8,.5)),
   b('stick','Comprimento dos palitos',25,100,1),
   hint('Imprima deitado, com o nome para cima. Os palitos fazem parte da mesma peça e espetam direto no bolo.')));
 if(id==='cortador-letras')return h('div',null,
  panel('medidas',...nameFields('Letras e números',16),
   b('size','Altura das letras',20,85,1),
   hint('Cada letra vira um cortador separado na mesma mesa. Fontes mais grossas cortam melhor.')),
  panel('peca',grid(b('wall','Parede do cortador',1.2,3.2,.1),b('height','Altura do cortador',12,26,.5)),
   hint('A aba larga no topo serve de apoio para a mão. A ponta de corte fica para cima na impressão; vire para usar. Confira o contato com alimentos do material escolhido.')));
 if(id==='placa-qr-pix'){
  const onLogo=async event=>{
   const file=event.target.files?.[0];event.target.value='';
   if(!file)return;
   try{
    const bitmap=await createImageBitmap(file);
    const scale=Math.min(1,220/Math.max(bitmap.width,bitmap.height));
    const w=Math.max(8,Math.round(bitmap.width*scale)),hh=Math.max(8,Math.round(bitmap.height*scale));
    const canvas=document.createElement('canvas');canvas.width=w;canvas.height=hh;
    const ctx=canvas.getContext('2d',{willReadFrequently:true});
    ctx.drawImage(bitmap,0,0,w,hh);
    const paths=afTraceLogo(ctx.getImageData(0,0,w,hh).data,w,hh);
    change('logoPaths')(JSON.stringify(paths));
    change('logoName')(file.name.slice(0,60));
   }catch(error){window.alert(error?.message||'Não foi possível ler essa logo. Tente outra imagem.')}
  };
  return h('div',null,
  panel('medidas',
   h('button',{type:'button',className:'button outline',onClick:()=>{
     change('pixKey')('exemplo@exemplo.com.br');
     change('receiver')('AlphaFest Itatiba');
     change('city')('Itatiba');
     change('amount')('');
     change('company')('AlphaFest');
     change('logoPaths')(JSON.stringify(afNovosExample().paths));
     change('logoName')('Logo de exemplo');
     change('pixSymbol')(true);
     if(!String(s.text??'').trim())change('text')('Pague com Pix');
    }},'Usar exemplo'),
   hint('O exemplo preenche os campos para você ver a placa pronta, com logo, nome da empresa e símbolo do Pix. Troque pela sua chave, recebedor e cidade antes de imprimir. Depois clique em Gerar modelos para ver a prévia.'),
   textField('pixKey','Chave Pix ou código copia e cola',400,'E-mail, telefone, CPF/CNPJ, chave aleatória ou código completo'),
   grid(textField('receiver','Nome do recebedor',40,'Ex. AlphaFest Itatiba'),
    textField('city','Cidade',30,'Ex. Itatiba')),
   textField('amount','Valor (opcional)',12,'Ex. 49,90 — vazio para valor livre'),
   hint('O QR Code é gerado no seu navegador a partir desses dados. Nada é enviado para servidor. Se colar o código Pix copia e cola completo, os demais campos são ignorados.'),
   textField('company','Nome da empresa no topo (opcional)',24,'Ex. AlphaFest'),
   h('label',{className:'field'},h('span',null,'Logo da empresa no topo (opcional)'),
    h('input',{type:'file',accept:'image/*',className:'af-pencil-text',onChange:onLogo})),
   hint(s.logoPaths?'Logo atual: '+(s.logoName||'imagem enviada')+'. O traçado é feito no seu navegador e a imagem não sai do dispositivo.':
    'Envie a logo com fundo limpo e traços grossos. O traçado é feito no seu navegador e a imagem não sai do dispositivo. Sem logo, o topo fica só com o nome da empresa.'),
   !!s.logoPaths&&grid(b('logoSize','Altura da logo',12,34,1),
    h('button',{type:'button',className:'button outline',onClick:()=>{
     change('logoPaths')('');change('logoName')('');
    }},'Remover logo')),
   textField('text','Texto abaixo do QR Code',24,'Ex. Pague com Pix'),
   h(Toggle,{label:'Símbolo do Pix ao lado do texto',enabled:s.pixSymbol!==false,onChange:change('pixSymbol')}),
   h(afFontPicker,{value:s.font,change:change('font'),Select})),
  panel('peca',grid(b('size','Largura da placa',55,150,1),b('plate','Espessura',2,5,.1)),
   b('relief','Relevo dos módulos',.6,1.8,.1),
   hint('O padrão segue o modelo de placa preta com relevo branco e moldura. Mantenha contraste forte e teste a leitura com o aplicativo do banco antes de imprimir em quantidade; se ele não ler módulos claros sobre placa escura, troque as cores na aba Cores.')));
 }
 if(id==='litofania'){
  const onPhoto=async event=>{
   const file=event.target.files?.[0];event.target.value='';
   if(!file)return;
   try{
    const bitmap=await createImageBitmap(file);
    const scale=Math.min(1,110/Math.max(bitmap.width,bitmap.height));
    const w=Math.max(8,Math.round(bitmap.width*scale)),hh=Math.max(8,Math.round(bitmap.height*scale));
    const canvas=document.createElement('canvas');canvas.width=w;canvas.height=hh;
    const ctx=canvas.getContext('2d',{willReadFrequently:true});
    ctx.drawImage(bitmap,0,0,w,hh);
    const data=ctx.getImageData(0,0,w,hh).data,values=new Uint8Array(w*hh);
    for(let i=0;i<values.length;i++)
     values[i]=Math.round(.299*data[i*4]+.587*data[i*4+1]+.114*data[i*4+2]);
    change('grid')(afEncodeGrid(w,hh,values));
    change('photoName')(file.name.slice(0,60));
   }catch{window.alert('Não foi possível ler essa foto. Tente outra imagem.')}
  };
  return h('div',null,
   panel('medidas',
    h('label',{className:'field'},h('span',null,'Foto da litofania'),
     h('input',{type:'file',accept:'image/*',className:'af-pencil-text',onChange:onPhoto})),
    hint(s.photoName?'Foto atual: '+s.photoName+'. A imagem é processada no seu navegador e não sai do dispositivo.':
     'Envie uma foto com bom contraste. Ela é processada no seu navegador e não sai do dispositivo. Sem foto, usamos um coração de exemplo.'),
    grid(b('width','Largura da placa',60,190,1),b('contrast','Contraste',.6,1.8,.05)),
    h(Toggle,{label:'Inverter claro e escuro',enabled:!!s.invert,onChange:change('invert')})),
   panel('peca',grid(b('base','Espessura mínima',.7,2.2,.1),b('depth','Profundidade do relevo',1,3.6,.1)),
    h(Toggle,{label:'Moldura com pés de apoio',enabled:!!s.frame,onChange:change('frame')}),
    !!s.frame&&b('frameWidth','Largura da moldura',3,12,.5),
    hint('Imprima com a foto para cima, em filamento branco ou claro e camadas finas. A imagem aparece contra a luz.')));
 }
 if(id==='chaveiro-logo')return h('div',null,
  panel('medidas',
   choose('style','Formato do chaveiro',[['plaque','Placa arredondada'],['contour','Contorno da logo']]),
   grid(b('size','Largura da logo',28,95,1),b('relief','Relevo',.6,2.2,.1)),
   hint('Envie a logo na aba Imagem. Logos com fundo limpo e traços grossos funcionam melhor em relevo.')),
  panel('peca',
   choose('ringSide','Posição da argola',[['left','Esquerda'],['top','Topo'],['right','Direita']]),
   grid(b('diameter','Diâmetro do furo',3,8,.1),b('ringWall','Parede da alça',1.6,3.5,.1)),
   grid(b('plate','Espessura da base',2,5,.1),b('border','Borda',1.5,6,.5)),
   hint('Imprima com a logo para cima e teste o encaixe da argola antes de produzir em série.')));
 return h('div',null,
  panel('medidas',...nameFields('Nome no suporte',24),
   grid(b('width','Largura do suporte',65,120,1),b('relief','Relevo do nome',.6,2,.1)),
   hint('O nome fica em relevo na base, na frente do aparelho.')),
  panel('peca',
   grid(b('slot','Espaço para o aparelho',13,26,.5),b('angle','Ângulo do encosto',62,84,1)),
   grid(b('depth','Profundidade da base',85,140,1),b('backHeight','Altura do encosto',80,150,1)),
   grid(b('thickness','Espessura',4,9,.5),b('lip','Altura da trava frontal',10,28,1)),
   hint('Meça a espessura do celular com a capa e deixe 1 a 2 mm de folga. A abertura central na trava passa o cabo de carga. Imprima deitado sobre a base, sem suportes.')));
}

// Colorização das peças novas para a prévia 3D. Não depende do afColorMini
// dos demais módulos: sem plateRGB/reliefRGB/accent, a pintura da prévia
// (afPaintMini) lança exceção e o editor inteiro desmonta.
function afNovosColor(result,s){
 if(!afNovosPart(result?.parts?.[0]?.id))return result;
 const hex=(key,fallback)=>typeof s?.[key]==='string'&&/^#[0-9a-f]{6}$/i.test(s[key])?s[key].toLowerCase():fallback;
 const plate=hex('plateColor','#1556b8'),relief=hex('reliefColor','#ffdf61'),base=hex('baseColor','#ff9a24');
 const bytes=c=>[1,3,5].map(i=>parseInt(c.slice(i,i+2),16));
 const linear=c=>bytes(c).map(n=>n<=10?n/3294.6:((n/255+.055)/1.055)**2.4);
 const parts=result.parts.map(p=>({...p,tint:parseInt(plate.slice(1),16),
  plateRGB:linear(plate),reliefRGB:linear(relief),accent:bytes(relief),
  inks:{plate,relief,base:result.parts.length===2?base:undefined,split:p.plateZ}}));
 return {...result,parts};
}
// Atualização de ajustes das ferramentas de texto: regenera a arte quando o
// texto/fonte muda, sem depender do afPencilUpdate dos demais módulos.
function afNovosUpdate(model,update,fallback){
 const textTools=['topo-bolo','cortador-letras','suporte-celular','placa-qr-pix'];
 if(!textTools.includes(model.generator))return fallback(model,update);
 const settings=update(model.settings);
 if(['text','age','company','font','letterStyle','intensity','letterSpacing']
   .every(k=>settings[k]===model.settings[k]))return {...model,settings};
 return {...model,settings,art:afNovosArt(settings,model.generator)};
}

export function novosClient(){
 return 'const afNovosDefs='+JSON.stringify(Object.fromEntries(novosProducts.map(p=>[p.id,p])))+
  ',afEncodeGrid='+encodeGrid.toString()+',afNovosProduct='+afNovosProduct.toString()+
  ',afNovosNoImage='+afNovosNoImage.toString()+',afNovosPart='+afNovosPart.toString()+',afNovosTabLabel='+afNovosTabLabel.toString()+
  ',afFitPaths='+afFitPaths.toString()+',afNovosExample='+afNovosExample.toString()+
  ',afNovosArt='+afNovosArt.toString()+',afNovosBadge='+afNovosBadge.toString()+
  ',afNovosInfo='+afNovosInfo.toString()+',afNovosFields='+afNovosFields.toString()+
  ',afTraceLogo='+traceLogo.toString()+
  ',afNovosColor='+afNovosColor.toString()+',afNovosUpdate='+afNovosUpdate.toString()+';\n';
}
export const novosCSS=`
.af-products{flex-wrap:wrap}
@media(min-width:981px){.af-products{display:grid;width:100%;grid-template-columns:repeat(5,minmax(0,1fr))}.af-products button{flex-direction:column;font-size:12px;padding:8px 3px}}
`;
