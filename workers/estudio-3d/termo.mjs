// A largura informada é o comprimento desenvolvido da linha neutra. Dobra cilíndrica de um eixo.
export const thermo={
 id:'termomoldagem',title:'Enfeite termomoldado',
 description:'Personalize a placa, veja a curvatura e prepare o par de moldes para impressão.',
 parts:[{id:'placa',name:'Placa plana'},{id:'convexo',name:'Macho convexo'},{id:'concavo',name:'Fêmea côncava'}],
 defaults:{source:'name',font:'Pacifico',text:'Laura',form:'rounded',letterStyle:'straight',intensity:60,letterSpacing:0,size:12,autoSize:false,margin:2,width:70,height:42,thickness:1.4,cut:.5,
  double:false,screen:true,gyroid:25,frameMax:30,autoDepth:true,pocket:20,clipFit:.2,clipPhase:0,angle:80,hanging:true,hole:4,molds:true,gap:.3,base:4,flange:6,guide:.3,mirror:false,stroke:0,smoothing:.04}
};

export function buildThermo(lib,{settings:s,paths},part){
 const {CrossSection:C}=lib;
 const all=[],own=x=>{all.push(x);return x};
 const fail=msg=>{throw Error(msg)};
 if(!s||!['name','image'].includes(s.source)||!['rounded','oval','disc','contour'].includes(s.form)||
    ['molds','hanging','mirror'].some(k=>typeof s[k]!=='boolean'))fail('Restaure os ajustes do enfeite.');
 const measures=[['width',40,140],['height',30,120],['angle',20,100],['cut',.2,1],['thickness',.8,2.4],
  ['hole',2,6],['gap',.1,1],['base',3,8],['stroke',-1.5,2],['smoothing',0,.5]];
 for(const [k,lo,hi] of measures)if(!Number.isFinite(s[k])||s[k]<lo||s[k]>hi)fail('Confira as medidas do enfeite.');
 if(s.thickness-s.cut<.59999)fail('Deixe pelo menos 0,6 mm de fundo sob a gravação. Reduza a profundidade ou aumente a espessura.');
 if(!paths?.length)fail('Confira o nome ou envie uma imagem com áreas preenchidas.');
 const name=s.source==='name';
 const automatic=s.autoSize??(s.size===undefined);
 if(name&&(typeof automatic!=='boolean'||(!automatic&&(!Number.isFinite(s.size)||s.size<4||s.size>60))))
  fail('Use uma altura do nome entre 4 e 60 mm.');
 let nameHeight;
 const contour=s.form==='contour';
 if(contour&&s.source!=='image')fail('Para seguir o contorno, escolha Imagem ou SVG.');
 let w=s.width,h=s.form==='disc'?w:s.height;
 const t=s.thickness,a=s.angle*Math.PI/360;
 const {flange=6,guide=.3}=s;
 if(s.molds&&(!Number.isFinite(flange)||flange<4||flange>12||!Number.isFinite(guide)||guide<.2||guide>.8))
  fail('Confira a borda do macho e a folga lateral da fêmea.');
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
  let blank,perimeter,adapted=false;
  let logo=own(new C(paths.map(line=>line.map(([x,y])=>[x-.5,.5-y])),s.source==='name'?'NonZero':'EvenOdd'));
  if(logo.isEmpty())fail('A arte não contém áreas preenchidas.');
  if(s.source==='image'&&s.mirror)logo=own(logo.mirror([1,0]));
  // O contorno usa a mesma arte da gravação. Vazados internos ficam no desenho,
  // sem abrir a parede da placa nem gerar ilhas soltas no encaixe.
  const positive=loop=>loop.reduce((sum,[x,y],i)=>{
   const [a,b]=loop[(i+1)%loop.length];
   return sum+x*b-y*a;
  },0)>0;
  const shell=section=>own(new C(section.toPolygons().filter(positive),'NonZero'));
  const clean=(shape,d=.015)=>own(shape.simplify(d));
  function shapedBlank(){
   const margin=s.margin??2;
   if(!Number.isFinite(margin)||margin<1||margin>6)fail('Escolha uma borda de 1 a 6 mm.');
   const loopExtra=!s.double&&s.hanging?s.hole+2.2:0;
   const resize=shape=>{
    if(shape.isEmpty())fail('A arte desapareceu. Confira os ajustes de imagem.');
    const {min,max}=shape.bounds(),dx=max[0]-min[0],dy=max[1]-min[1];
    const k=Math.min((s.width-2*margin)/dx,(s.width-2*margin-loopExtra)/dy);
    if(!Number.isFinite(k)||Math.min(dx,dy)*k<3)fail('A arte está muito estreita. Aumente o tamanho ou reduza a borda.');
    return own(own(shape.translate([-(min[0]+max[0])/2,-(min[1]+max[1])/2])).scale(k));
   };
   logo=resize(logo);
   if(s.stroke)logo=offset(logo,s.stroke);
   logo=resize(clean(logo,Math.max(.012,s.smoothing)));
   let body=clean(shell(offset(shell(logo),margin)),.035);
   if(s.double){
    // Une elementos soltos sem transferir as ilhas internas da imagem ao molde.
    const linked=a=>a.toPolygons().length===1&&offset(a,-.85).toPolygons().filter(positive).length===1;
    if(!linked(body)){
     adapted=true;
     for(const radius of [1.5,3,6,10,16]){
      const joined=clean(shell(offset(offset(body,radius),-radius)),.04);
      if(linked(joined)){body=joined;break}
     }
     if(!linked(body))body=clean(own(body.hull()),.035);
    }
   }
   if(body.toPolygons().length!==1||offset(body,-.45).toPolygons().filter(positive).length!==1)
    fail('A imagem tem partes separadas ou ligações muito finas. Aumente a borda ou una os elementos na imagem.');
   let hole;
   if(!s.double&&s.hanging){
    // Apoie a alça sobre o ponto superior mais próximo do centro, sem cortar a gravação.
    const {max}=body.bounds(),top=max[1],pts=body.toPolygons()[0];
    let x=pts.reduce((best,[u,v],i)=>{
     const [a,b]=pts[(i+1)%pts.length];
     if(v<top-.02)return best;
     if(b>=top-.02&&a*u<=0)return 0;
     return Math.abs(u)<Math.abs(best)?u:best;
    },Infinity);
    const radius=s.hole/2,outer=radius+2.2;
    // O olhal deve caber na largura prevista, inclusive em artes assimétricas.
    x=Math.sign(x)*Math.min(Math.abs(x),s.width/2-outer);
    const pos=[x,top+radius];
    const ear=own(disk(outer).translate(pos));
    body=clean(shell(own(body.add(ear))),.012);
    if(body.toPolygons().length!==1||offset(body,-.5).toPolygons().filter(positive).length!==1)
     fail('A alça ficou sem apoio. Aumente a borda ou desative o furo para pendurar.');
    hole=own(disk(radius).translate(pos));
   }
   const {min,max}=body.bounds(),shift=[-(min[0]+max[0])/2,-(min[1]+max[1])/2];
   w=max[0]-min[0];h=max[1]-min[1];
   if(w<12||h<8)fail('Aumente o tamanho da arte para criar uma placa mais larga.');
   perimeter=own(body.translate(shift));
   blank=hole?own(perimeter.subtract(own(hole.translate(shift)))):perimeter;
   logo=own(logo.translate(shift));
  }
  if(contour)shapedBlank();
  else{
   blank=s.form==='rounded'?offset(rect(w-2*corner,h-2*corner),corner):own(disk(1).scale([w/2,h/2]));
   perimeter=blank;
   const gapTop=!s.double&&s.hanging?s.hole+4:0;
   if(!s.double&&s.hanging){
    const hole=own(disk(s.hole/2).translate([0,h/2-s.hole/2-2.5]));
    blank=own(blank.subtract(hole));
   }
   const fit=shape=>{
    if(shape.isEmpty())fail('A imagem desapareceu. Reduza a simplificação.');
    const {min,max}=shape.bounds(),dx=max[0]-min[0],dy=max[1]-min[1];
    let scale=Math.min((w-8)/dx,(h-gapTop-7)/dy);
    if(s.form!=='rounded'){
     // Todo o retângulo do desenho deve caber na elipse, inclusive os cantos.
     for(let i=0;i<80&&Math.hypot(dx*scale/(w-6),(dy*scale+gapTop)/(h-6))>1;i++)scale*=.975;
    }
    // Mesma medida da etiqueta. Inclui acentos e deslocamentos do estilo.
    // A altura não altera a placa e nunca amplia o desenho além da área segura.
    if(name&&!automatic)scale=Math.min(scale,s.size/dy);
    if(!Number.isFinite(scale)||Math.min(dx,dy)*scale<1)fail('Use uma arte menos estreita ou amplie a placa.');
    return own(own(own(shape.translate([-(min[0]+max[0])/2,-(min[1]+max[1])/2])).scale(scale)).translate([0,-gapTop/2]));
   };
   logo=fit(logo);
   if(s.source==='image'&&s.stroke)logo=offset(logo,s.stroke);
   logo=fit(own(logo.simplify(s.source==='name' ? .008 : Math.max(.008,s.smoothing))));
  }
  if(name){
   const {min,max}=logo.bounds();
   nameHeight=max[1]-min[1];
  }
  if(s.double)return buildDouble(lib,s,{own,fail,logo,perimeter,offset,shell,clean,extrude,mesh,positive,nameHeight,adapted});
  const r=w/(2*a),inner=r-(t+s.gap)/2,outer=r+(t+s.gap)/2;
  if(!own(logo.subtract(offset(blank,-.65))).isEmpty())fail('Falta margem para a gravação. Use uma placa maior.');
  const engraving=own(extrude(logo,s.cut+.1).translate([0,0,t-s.cut]));
  const plate=mesh(own(extrude(blank,t).subtract(engraving)),'Placa plana','placa',0x16aac6);
  const parts=[plate];
  // Os planos externos do macho e da fêmea coincidem no fim do curso.
  // A profundidade do berço não é a folga radial nem a folga lateral da placa.
  const sag=(R,x)=>R-Math.sqrt(R*R-x*x);
  const half=inner*Math.sin(a);
  // Patamares laterais para apoiar a placa ainda plana sem invadir o arco do macho.
  const land=Math.max(half,Math.min(w/2-.7,outer*Math.sin(a)+.3));
  const seatZ=s.base+sag(outer,land),recess=t+s.gap+1,rimZ=seatZ+recess;
  const crown=rimZ-s.base-t-s.gap;
  let seated;
  if(s.molds){
   // A face do macho segue a projeção da arte. No recorte livre as laterais
   // podem avançar para dentro das reentrâncias durante a dobra. Libere apenas
   // a faixa percorrida por cada aresta entre a forma plana e a curvada.
   const project=x=>inner*Math.sin(x/r);
   const loops=perimeter.toPolygons();
   const rings=contour?loops.map(line=>line.flatMap(([x,y],i)=>{
    const [u,v]=line[(i+1)%line.length],n=Math.ceil(Math.abs(u-x)/1.25)||1;
    return Array.from({length:n},(_,j)=>[x+(u-x)*j/n,y+(v-y)*j/n]);
   })):loops;
   const curvedLoops=rings.map(line=>line.map(([x,y])=>[project(x),y]));
   const face=own(new C(curvedLoops,'NonZero'));
   let envelope=perimeter;
   if(contour){
    // A face externa, especialmente nas placas espessas, pode ir além da
    // projeção plana no início da dobra. A folga regulável é aplicada depois.
    const limits=rings.map(line=>line.map(([x,y])=>{
     let span=Math.abs(x);
     for(let j=1;j<=12;j++){
      const radius=r*12/j;
      span=Math.max(span,(radius+t/2)*Math.sin(Math.abs(x)/radius));
     }
     return [Math.sign(x)*span,y];
    }));
    const swept=[...limits,...curvedLoops];
    limits.forEach((line,k)=>line.forEach((p,i)=>{
     const j=(i+1)%line.length,a=curvedLoops[k][i],b=curvedLoops[k][j];
     const strip=[p,line[j],b,a];
     swept.push(positive(strip)?strip:strip.reverse());
    }));
    envelope=clean(shell(own(new C(swept,'NonZero'))),.012);
   }
   const border=d=>s.form==='rounded'?offset(rect(w-2*corner,h-2*corner),corner+d):
    contour?clean(shell(offset(envelope,d)),.02):clean(offset(perimeter,d),.002);
   const outside=border(flange),socket=border(guide);
   let rim=outside;
   for(const dir of [-1,1]){
    let x=0,y=dir*(h/2+flange);
    if(contour){
     const extreme=outside.toPolygons().flat().reduce((a,b)=>dir*(a[1]-b[1])>0?a:b);
     [x,y]=extreme;
    }
    const groove=own(disk(1.7).translate([x,y+dir*.5]));
    rim=own(rim.subtract(groove));
   }
   const W=w/2+flange+1,D=h+2*flange+2;
   // Varre o perfil XZ em Y e recorta pela silhueta XY.
   function sweep(points){
    const body=extrude(own(new C([points],'NonZero')),D);
    return own(own(body.rotate([90,0,0])).translate([0,D/2,0]));
   }
   function arc(R,x,fn){
    const steps=128;
    return Array.from({length:steps+1},(_,j)=>{
     const xx=x*(1-2*j/steps);
     return [xx,fn(sag(R,xx))];
    });
   }
   const dx=half+.04;
   const maleProfile=sweep([[-dx,s.base/2],[dx,s.base/2],...arc(inner,dx,d=>s.base+crown-d)]);
   const punch=own(maleProfile.intersect(extrude(face,s.base+crown+1)));
   const male=own(extrude(rim,s.base).add(punch));
   // Subtração pelo contorno externo completo, sem criar um pino no furo do enfeite.
   const voidProfile=sweep([[-W,rimZ+1],[-W,seatZ],
    ...arc(outer,land,d=>s.base+d).reverse(),[W,seatZ],[W,rimZ+1]]);
   const pocket=own(voidProfile.intersect(extrude(socket,rimZ+2)));
   // A placa vira sobre o eixo Y antes da prensagem. O macho é impresso
   // com a face para cima e será virado na mesma direção na montagem.
   const base=own(extrude(rim,rimZ).subtract(pocket));
   const female=contour?own(base.mirror([1,0,0])):base;
   parts.push(mesh(male,'Macho convexo','convexo',0x3386de),mesh(female,'Fêmea côncava','concavo',0xf69638));
   // Gire a placa em torno de Y. A gravação fica para fora, voltada para a fêmea.
   const placed=plate.positions.slice();
   for(let i=0;i<placed.length;i+=3){
    placed[i]=-placed[i];
    placed[i+2]=seatZ+t-placed[i+2];
   }
   plate.moldMaterial='PETG';
   seated=[parts[2],{...plate,positions:placed,height:seatZ+t}];
  }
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
  return {parts,mounted:[curved],seated,warnings:[],info:{w,h,span,rise,r,inner,outer,half,gap:s.gap,t,
   land,flange,guide,recess,rimZ,seatZ,crown,contour,nameHeight,limited:name&&!automatic&&nameHeight<s.size-.01}};
 }finally{for(const item of all.reverse())item.delete()}
}


// As metades são moldadas com a gravação para fora. As presilhas são impressas
// separadas, deitadas de lado para que a flexão ocorra no plano das camadas.
export function buildDouble({Manifold:M,Mesh,CrossSection:C,triangulate},s,tools){
 const {own,fail,logo,perimeter,offset,shell,clean,extrude,mesh,positive,nameHeight,adapted}=tools;
 const {gap,base,thickness:t,flange=6,guide=.3,clipFit=.2,clipPhase=0,pocket=20,autoDepth=false,frameMax=30,gyroid=25}=s;
 if(!Number.isInteger(gyroid)||gyroid<10||gyroid>50)fail('Escolha a densidade do giroide de 10% a 50%, em números inteiros.');
 if(!Number.isFinite(frameMax)||frameMax<10||frameMax>70)fail('Defina a altura máxima da fêmea entre 10 e 70 mm.');
 if(typeof autoDepth!=='boolean'||![clipFit,clipPhase,pocket].every(Number.isFinite)||clipFit<.1||clipFit>.4||Math.abs(clipPhase)>50||pocket<3||pocket>60)
  fail('Confira a profundidade, a distribuição e a folga das presilhas.');
 if(t<1.2)fail('Use uma placa com pelo menos 1,2 mm para as presilhas.');
 const move=(a,...d)=>own(a.translate(d)),cut=(a,b)=>own(a.subtract(b)),join=(a,b)=>own(a.add(b));
 const mirror=a=>own(a.mirror([1,0,0])),both=(a,b)=>own(a.intersect(b));
 const poly=p=>own(new C([p],'NonZero'));
 const {min,max}=perimeter.bounds(),w=max[0]-min[0],h=max[1]-min[1];
 const loop=perimeter.toPolygons()[0];
 if(!loop||loop.length>3400)fail('Reduza detalhes na aba Imagem para preparar os encaixes.');
 // Comprimento de arco real, inclusive em desenhos assimétricos e côncavos.
 let length=0;
 const edges=loop.map(([x,y],i)=>{
  const [u,v]=loop[(i+1)%loop.length],dx=u-x,dy=v-y,d=Math.hypot(dx,dy),start=length;
  length+=d;
  return {x,y,u,v,dx,dy,d,start};
 });
 const mod=x=>((x%length)+length)%length;
 const point=f=>{
  f=mod(f);
  let lo=0,hi=edges.length;
  while(lo+1<hi){const m=(hi+lo)>>1;if(edges[m].start<=f)lo=m;else hi=m}
  const {x,y,dx,dy,d,start}=edges[lo],k=(f-start)/(d||1);
  return [x+k*dx,y+k*dy];
 };
 function distance(x,y){
  let inside=false,best=Infinity;
  for(const e of edges){
   if((e.y>y)!==(e.v>y)&&x<e.x+(y-e.y)*e.dx/e.dy)inside=!inside;
   const a=x-e.x,b=y-e.y,f=Math.min(1,Math.max(0,(a*e.dx+b*e.dy)/(e.d*e.d||1)));
   const u=a-f*e.dx,v=b-f*e.dy;
   best=Math.min(best,u*u+v*v);
  }
  return (inside?1:-1)*Math.sqrt(best);
 }
 const samples=360;
 let top,score=-Infinity;
 for(let i=0;i<samples;i++){
  const d=length*i/samples,[x,y]=point(d),q=y-Math.abs(x)*.16;
  if(q>score){score=q;top=d}
 }
 const start=top+length*clipPhase/300;
 const anchors=[],tabs=[],slots=[],exclusions=[];
 const signed=(i)=>i===0?0:(i%2?1:-1)*Math.ceil(i/2);
 // A abertura de cada presilha precisa de uma trajetória livre até a borda.
 for(let j=0;j<3;j++){
  let chosen;
  for(let attempt=0;attempt<=72;attempt++){
   const arc=mod(start+length*(j/3+signed(attempt)/samples));
   const [x,y]=point(arc),[x0,y0]=point(arc-5),[x1,y1]=point(arc+5);
   const d=Math.hypot(x1-x0,y1-y0);
   if(d<4)continue;
   const ux=(x1-x0)/d,uy=(y1-y0)/d;
   const at=(u,v)=>[x+ux*u+uy*v,y+uy*u-ux*v];
   if(distance(...at(0,-2))<1.15||distance(...at(0,2))>-.8)continue;
   const panel=(r,a,b)=>poly([at(-r,a),at(-r,b),at(r,b),at(r,a)]);
   const zone=panel(8.5,-3,j===0&&s.hanging?21:14);
   if(exclusions.some(q=>!both(q,zone).isEmpty()))continue;
   // Evite encostar a janela no desenho ou bloquear o encaixe numa reentrância.
   if(!both(perimeter,panel(8.2,1.8,j===0&&s.hanging?21:14)).isEmpty())continue;
   const pad=offset(panel(6.5,-2,7.25),1.2);
   if(both(pad,perimeter).area()<14)continue;
   const slot=offset(panel(4.05,3.35,5.25),.55);
   chosen={arc,x,y,ux,uy};
   tabs.push(pad);slots.push(slot);exclusions.push(zone);
   break;
  }
  if(!chosen)fail('Sem espaço livre para as três presilhas. Aumente o tamanho ou a borda, ou desloque os encaixes.');
  anchors.push(chosen);
 }
 let wide=perimeter;
 for(const pad of tabs)wide=join(wide,pad);
 wide=clean(shell(wide),.018);
 if(wide.toPolygons().length!==1||offset(wide,-.7).toPolygons().filter(positive).length!==1)
  fail('Há uma ligação estreita entre partes do enfeite. Amplie a borda.');
 let blank=wide;
 for(const slot of slots)blank=cut(blank,slot);
 if(blank.toPolygons().length!==4||!both(logo,cut(wide,blank)).isEmpty())fail('Desloque as presilhas ou aumente a borda para liberar os encaixes.');
 const bounds=wide.bounds(),cx=(bounds.min[0]+bounds.max[0])/2,cy=(bounds.min[1]+bounds.max[1])/2;
 const W=bounds.max[0]-bounds.min[0],H=bounds.max[1]-bounds.min[1];
 const center=a=>move(a,-cx,-cy,0);
 const mark=move(extrude(logo,s.cut+.2),0,0,t-s.cut);
 const flat=center(cut(extrude(blank,t),mark));
 const front=mesh(flat,'Frente','frente',0x16aac6),back=mesh(mirror(flat),'Verso espelhado','verso',0x39a9b9);
 for(const p of [front,back]){
  const colors=new Uint8Array(p.indices.length/3);
  for(let k=0;k<colors.length;k++)colors[k]=[0,1,2].every(i=>Math.abs(p.positions[3*p.indices[k*3+i]+2]-t+s.cut)<.001)?1:0;
  p.layerZ=t;p.thermal=colors;
 }
 // A gravação e as abas podem mudar de lado. Compare a silhueta que será
 // esticada e reserve espaço no berço para as duas posições das abas.
 const reflected=own(perimeter.mirror([1,0]));
 const match=Math.min(1.2,Math.max(.35,.009*Math.max(w,h)));
 const shared=cut(perimeter,offset(reflected,match)).isEmpty()&&
  cut(reflected,offset(perimeter,match)).isEmpty();
 const common=shared?both(perimeter,reflected):perimeter;
 // A borda se apoia na fêmea. As abas, fora do perímetro, ficam planas.
 // A faixa de apoio nominal de 0,8 mm corresponde a duas larguras de
 // 0,4 mm; aumente com a guia. As abas mantêm todo o apoio externo.
 // Nas partes estreitas, amostras mais próximas preservam o relevo local.
 const land=.8+Math.max(0,guide-.3),clearance=t+gap,step=Math.max(.42,Math.max(w,h)/178);
 const nx=2*Math.ceil(w/(2*step))+2,ny=2*Math.ceil(h/(2*step))+2,dx=w/(nx-2),dy=h/(ny-2);
 const field=[],index=(i,j)=>j*(nx+1)+i;
 const X=i=>min[0]+(i-1)*dx,Y=j=>min[1]+(j-1)*dy;
 for(let j=0;j<=ny;j++)for(let i=0;i<=nx;i++){
  const x=X(i),y=Y(j);
  const d=shared&&i>nx/2?field[index(nx-i,j)]:shared?Math.min(distance(x,y),distance(-x,y)):distance(x,y);
  field.push(d);
 }
 // Suavize o eixo medial sem arredondar a faixa plana. O topo curvo
 // acompanha a área disponível e continua respondendo ao ajuste de altura.
 let smooth=field;
 for(let pass=0;pass<3;pass++){
  const z=smooth.slice();
  for(let j=1;j<ny;j++)for(let i=1;i<nx;i++){
   const k=index(i,j);
   z[k]=.5*smooth[k]+.125*(smooth[k-1]+smooth[k+1]+smooth[k-nx-1]+smooth[k+nx+1]);
  }
  smooth=z;
 }
 // A distância assinada é 1-Lipschitz. A média baricêntrica das
 // distâncias aos vértices de um triângulo da grade é no máximo metade
 // da diagonal. Reserve essa margem e .08 mm, além do apoio da fêmea.
 const inset=land+Math.hypot(dx,dy)/2+.08;
 const radii=smooth.map((a,k)=>Math.max(0,Math.min(a,field[k])-inset));
 const radius=Math.max(...radii);
 const target=autoDepth?Math.round(2.7*Math.max(w,h))/10:pocket;
 // A espessura da base do macho não determina a altura da moldura vazada.
 // Reserve 2 mm sob a placa formada, incluindo toda a espessura e a folga.
 const safety=2,available=Math.floor((frameMax-t-gap-safety)*10+1e-6)/10;
 const shapeLimit=Math.floor((clearance/2+2.1*(radius-clearance))*10)/10;
 const deep=Math.min(target,shapeLimit,available);
 const frameLimited=available<target&&available<=shapeLimit;
 if(deep<1.8)fail('Área útil estreita para o enfeite duplo. Aumente o tamanho ou a borda, ou escolha uma placa oval.');
 // O arco ao redor do canto da fêmea protege a espessura e a folga.
 // A tangente a 80% do raio continua abaixo do arco de segurança,
 // permitindo ganhar altura mais cedo sem fazer uma parede vertical.
 const rampEnd=.8*clearance,tangent=4/3;
 const shoulder=.4*clearance+.2*clearance*tangent;
 const span=radius-clearance;
 // Reduza a inclinação em peças rasas e mantenha o perfil monotônico.
 const gain=Math.min(1,deep/(shoulder+.9*span));
 const levels=radii.map(r=>{
  if(r<=clearance){
   const z=gain*(r<=rampEnd?clearance-Math.sqrt(clearance**2-r**2):.4*clearance+tangent*(r-rampEnd));
   // Evite microfaces coincidentes com a base ao converter para Float32.
   return z<.01?0:z;
  }
  const u=(r-clearance)/span,v=1-u;
  // Continuidade da tangente na transição; topo horizontal para extração.
  return gain*shoulder+(deep-gain*shoulder)*u*u*(3-2*u+1.5*v*v)+gain*tangent*span*u*v*v;
 });
 // Volume sob a superfície, com laterais e fundo fechados e orientação consistente.
 function column(values){
  const v=[],f=[],edge=[];
  for(let j=0;j<=ny;j++)for(let i=0;i<=nx;i++){
   const k=index(i,j);v.push(X(i),Y(j),values[k]||-.1); // sobreposição com a base, sem faces coincidentes
   if(i<nx&&j<ny){
    if(shared&&i>=nx/2)f.push(k,k+1,k+nx+1,k+1,k+nx+2,k+nx+1);
    else f.push(k,k+1,k+nx+2,k,k+nx+2,k+nx+1);
   }
  }
  for(let i=0;i<nx;i++)edge.push(index(i,0));
  for(let j=0;j<ny;j++)edge.push(index(nx,j));
  for(let i=nx;i>0;i--)edge.push(index(i,ny));
  for(let j=ny;j>0;j--)edge.push(index(0,j));
  const off=v.length/3;
  for(const k of edge)v.push(v[k*3],v[k*3+1],-1);
  const middle=v.length/3;v.push(0,0,-1);
  edge.forEach((k,i)=>{
   const j=(i+1)%edge.length,l=edge[j],a=off+i,b=off+j;
   f.push(k,a,b,k,b,l,middle,b,a);
  });
  const block=own(M.ofMesh(new Mesh({vertProperties:Float32Array.from(v),triVerts:Uint32Array.from(f)})));
  // A simplificação pode remover o vértice do topo. Recupere o curso
  // nominal antes de unir o relevo à base, sem mover o plano de apoio.
  const reduced=own(block.simplify(.025)),peak=reduced.boundingBox().max[2];
  return own(reduced.scale([1,1,deep/peak]));
 }
 // A malha de exibição fica separada das peças para impressão. O 3MF
 // continua entregando os parâmetros ao fatiador, que calcula os fios reais.
 function screenPlates(){
  const xyz=[],faces=[],tone=[];
  const point=(x,y,z)=>{xyz.push(x-cx,y-cy,z);return xyz.length/3-1};
  function skin(region,z,shade){
   const loops=region.toPolygons();
   if(!loops.length)return;
   const off=xyz.length/3;
   for(const line of loops)for(const [x,y] of line)point(x,y,z);
   for(const [a,b,c] of triangulate(loops)){
    faces.push(off+a,off+b,off+c);tone.push(shade);
   }
  }
  function sides(region,z0,z1,shade){
   for(const path of region.toPolygons()){
    let [x,y]=path.at(-1),a=point(x,y,z0),b=point(x,y,z1);
    for(const [u,v] of path){
     const c=point(u,v,z0),d=point(u,v,z1);
     faces.push(a,c,d,a,d,b);tone.push(shade,shade);a=c;b=d;
    }
   }
  }
  const raised=cut(blank,logo),floor=t-s.cut;
  const inside=offset(blank,-.86),top=offset(raised,-.86);
  sides(blank,0,floor,186);
  sides(raised,floor,t,194);
  skin(cut(blank,inside),0,145);
  skin(cut(raised,top),t,255);
  // Seções de sen(x)cos(y) + sen(y)cos(z) + sen(z)cos(x) = 0.
  // Parametrize pelo eixo de maior amplitude para não interromper as ondas.
  // Com a mesma largura de linha, o passo varia inversamente à densidade.
  // Referência visual de 4,8 mm a 25%, bico de 0,4 mm e camada de 0,2 mm.
  const pitch=120/gyroid,k=2*Math.PI/pitch;
  const area=blank.area(),cells=area/(pitch*pitch);
  const samples=cells>1800?6:cells>950?8:12;
  function wave(z){
   const phase=k*z,sin=Math.sin(phase),cos=Math.cos(phase);
   const swap=Math.abs(sin)>Math.abs(cos);
   const a=swap?sin:cos,b=swap?cos:sin;
   const span=swap?H:W,cross=swap?W:H;
   const count=Math.ceil(cross/(2*pitch))+2;
   const runs=[],step=pitch/samples;
   const sample=(u,side)=>{
    const phase=k*u,v=swap?Math.cos(phase):Math.sin(phase);
    const target=-b*(swap?Math.sin(phase):Math.cos(phase))/Math.hypot(a,v);
    const angle=Math.asin(Math.min(1,Math.max(-1,target)));
    const value=(side?Math.PI-angle:angle)-Math.atan(v/a)-(a<0?Math.PI:0);
    return (swap?Math.PI/2-value:value)/k;
   };
   for(const side of [false,true]){
    const line=[];
    for(let n=-Math.ceil(span/2/step)-2;n<=Math.ceil(span/2/step)+2;n++){
     const u=n*step,v=sample(u,side);
     const slope=(sample(u+step/2,side)-sample(u-step/2,side))/step;
     line.push([u,v,.225*Math.hypot(1,slope)]);
    }
    for(let n=-count;n<=count;n++){
     const ring=[];
     for(const sign of [-1,1])for(let j=0;j<line.length;j++){
      const [u,v,r]=line[sign<0?j:line.length-1-j],d=v+n*pitch+sign*r;
      ring.push(swap?[d+cx,u+cy]:[u+cx,d+cy]);
     }
     runs.push(ring);
    }
   }
   return own(new C(runs,'NonZero'));
  }
  // As três seções representam o fundo, uma camada intermediária e o
  // acabamento. Na gravação, a última camada fica abaixo da superfície.
  skin(both(inside,wave(.16)),.07,106);
  // Mantenha o mesmo número de camadas ao arrastar o controle. Acima
  // de 88 cm², use as duas faces para limitar o custo da prévia a 50%.
  if(area<8800)skin(both(inside,wave(Math.max(.34,floor*.56))),floor*.54,160);
  skin(both(both(inside,logo),wave(floor-.04)),floor,96);
  skin(both(top,wave(t-.04)),t,245);
  const v=Float32Array.from(xyz),f=Uint32Array.from(faces);
  const r=v.slice(),g=f.slice();
  for(let i=0;i<r.length;i+=3)r[i]=-r[i];
  for(let i=0;i<g.length;i+=3)[g[i],g[i+1]]=[g[i+1],g[i]];
  const view=(p,positions,indices)=>({...p,positions,indices,weave:true,thermal:Uint8Array.from(tone)});
  return [view(front,v,f),view(back,r,g)];
 }
 let views,screenUnavailable=false;
 if(s.screen===true){
  // Uma triangulação de visualização nunca deve invalidar as peças para impressão.
  try{views=screenPlates()}catch{screenUnavailable=true}
 }

 const parts=[front,back];
 if(s.screen===true)front.plateInfill='gyroid'+gyroid;
 const preview=views?{}:undefined;
 let seated,secondSeat,toolWidth,toolDepth;
 if(s.molds){
  const half=shared?0:W/2+flange*.52;
  const position=a=>move(a,shared?0:-cx-half,-cy);
  const pair=a=>clean(shell(join(a,own(a.mirror([1,0])))),.018);
  // Na matriz comum, a união abre somente os alojamentos externos.
  // A área de moldagem é a interseção simétrica das duas silhuetas.
  const outline=position(wide),inside=position(common);
  const rim=pair(offset(outline,flange)),socket=pair(offset(outline,guide));
  const opening=pair(offset(inside,-land));
  const region=extrude(rim,base);
  const first=move(column(levels),shared?0:-cx-half,-cy,base);
  const peaks=shared?first:join(first,mirror(first));
  // Recorte inclusive a parte enterrada da grade retangular dentro da base.
  const male=join(region,both(peaks,extrude(offset(rim,-.5),base+deep+1)));
  // Moldura vazada de altura suficiente para não apoiar o macho na mesa.
  const seat=safety+deep,rimZ=seat+t+gap;
  const sleeve=cut(extrude(rim,rimZ),extrude(opening,rimZ+1));
  const female=cut(sleeve,move(extrude(socket,t+gap+1),0,0,seat));
  parts.push(mesh(male,shared?'Macho reutilizável':'Macho duplo','convexo',0x3386de),
   mesh(female,shared?'Fêmea reutilizável':'Fêmea dupla','concavo',0xf69638));
  front.moldMaterial='PETG';
  toolWidth=parts[2].width;toolDepth=parts[2].depth;
  const place=(piece,x)=>{
   const v=piece.positions.slice();
   for(let i=0;i<v.length;i+=3){v[i]=-v[i]+x;v[i+2]=seat+t-v[i+2]}
   return {...piece,positions:v};
  };
  if(shared){
   seated=[parts[3],place(front,-cx)];
   secondSeat=[parts[3],place(back,cx)];
  }else seated=[parts[3],place(front,half),place(back,-half)];
  if(preview){
   preview.seated=shared?[parts[3],place(views[0],-cx)]:[parts[3],place(views[0],half),place(views[1],-half)];
   if(shared)preview.secondSeat=[parts[3],place(views[1],cx)];
  }
 }

 // A abertura do C passa pela borda do par. Os ressaltos param nas janelas.
 const clips=[],wall=1.45,free=t+clipFit,stop=8.45+clipFit,lip=t-.32;
 function clip(j){
  const half=[[4.05,free+.28],[4.95,lip],[5.45,lip],[5.8,free],[stop,free],
   [stop,0],[stop+wall,0],[stop+wall,free+wall-.6],[stop+wall-.6,free+wall],[4.5,free+wall],[4.05,free+wall-.45]];
  let profile=poly(half);
  profile=join(profile,own(profile.mirror([0,1])));
  const eye=j===0&&s.hanging;
  if(eye){
   const r=s.hole/2,axis=stop+wall+r+.65;
   const circle=d=>move(own(C.circle(d,56)),axis,0);
   profile=cut(join(profile,circle(r+1.8)),circle(r));
  }
  const box=profile.bounds(),origin=(box.min[0]+box.max[0])/2;
  const id='presilha'+(j+1),label='Presilha '+(j+1)+(eye?' com alça':'');
  const piece=mesh(extrude(move(profile,-origin,0),8),label,id,eye?0xffa52b:0xf89036);
  parts.push(piece);
  const v=piece.positions.slice(),{x,y,ux,uy}=anchors[j];
  for(let i=0;i<v.length;i+=3){
   const a=4-v[i+2],b=v[i]+origin,z=v[i+1];
   v[i]=x-cx+ux*a+uy*b;v[i+1]=y-cy+uy*a-ux*b;v[i+2]=z;
  }
  clips.push({...piece,positions:v});
 }
 for(let j=0;j<3;j++)clip(j);
 if(parts.reduce((n,p)=>n+p.indices.length,0)>360000)fail('Simplifique a imagem para exportar as peças do conjunto.');
 // A montagem é somente uma simulação. Subdivida as faces longas antes de
 // interpolar o mesmo campo das ferramentas, sem alterar os arquivos planos.
 function height(x,y){
  const a=(x+cx-min[0])/dx+1,b=(y+cy-min[1])/dy+1,i=Math.floor(a),j=Math.floor(b);
  if(i<0||i>=nx||j<0||j>=ny)return 0;
  const p=index(i,j),f=a-i,g=b-j;
  const a0=levels[p],a1=levels[p+1],b0=levels[p+nx+1],b1=levels[p+nx+2];
  if(shared&&i>=nx/2)return f+g<=1?(1-f-g)*a0+f*a1+g*b0:(f+g-1)*b1+(1-f)*b0+(1-g)*a1;
  return f>=g?(1-f)*a0+(f-g)*a1+g*b1:(1-g)*a0+(g-f)*b0+f*b1;
 }
 // Compartilhe os vértices dos fios e subdivida apenas as faces que
 // atravessam a curvatura. Assim, a montagem ocupa menos memória no celular.
 function fold(piece){
  const v=Array.from(piece.positions),faces=[],shades=[];
  const distance2=(a,b)=>(v[a]-v[b])**2+(v[a+1]-v[b+1])**2;
  function face(a,b,c,color,level=0){
   const ab=distance2(a,b),bc=distance2(b,c),ca=distance2(c,a);
   if(Math.max(ab,bc,ca)>11&&level<12){
    if(bc>ab&&bc>=ca)[a,b,c]=[b,c,a];
    else if(ca>ab&&ca>bc)[a,b,c]=[c,a,b];
    const x=(v[a]+v[b])/2,y=(v[a+1]+v[b+1])/2;
    if(!piece.weave||height(x,y)>0||height(v[a],v[a+1])>0||height(v[b],v[b+1])>0||
     height(v[c],v[c+1])>0||Math.max(ab,bc,ca)>100){
     const mid=v.length;
     v.push(x,y,(v[a+2]+v[b+2])/2);
     face(a,mid,c,color,level+1);face(mid,b,c,color,level+1);return;
    }
   }
   if(faces.length>600000)fail('Reduza o tamanho ou simplifique a imagem antes de gerar.');
   faces.push(a/3,b/3,c/3);shades.push(color);
  }
  const f=piece.indices;
  for(let k=0;k<f.length;k+=3)face(3*f[k],3*f[k+1],3*f[k+2],piece.thermal[k/3]);
  for(let k=0;k<v.length;k+=3)v[k+2]+=height(v[k],v[k+1]);
  return {...piece,formed:true,positions:Float32Array.from(v),indices:Uint32Array.from(faces),
   height:t+deep,thermal:Uint8Array.from(shades)};
 }
 let shellMesh;
 if(preview){
  try{shellMesh=fold(views[0])}catch{screenUnavailable=true}
 }
 if(!shellMesh)shellMesh=fold(front);
 const reverse=shellMesh.positions.slice(),indices=shellMesh.indices.slice();
 for(let k=2;k<reverse.length;k+=3)reverse[k]*=-1;
 for(let k=0;k<indices.length;k+=3)[indices[k],indices[k+1]]=[indices[k+1],indices[k]];
 const mounted=[shellMesh,{...shellMesh,positions:reverse,indices,id:'verso',tint:back.tint},...clips];
 const centerZ=Math.max(deep+t,free+wall,s.hanging?s.hole/2+1.8:0);
 for(const p of mounted){
  const v=p.positions;
  for(let i=2;i<v.length;i+=3)v[i]+=centerZ;
  p.height=centerZ*2;
 }
 if(preview)preview.parts=[...views,...parts.slice(2)];
 const positions=anchors.map(({arc,x,y,ux,uy})=>({arc,x:x-cx,y:y-cy,ux,uy}));
 const arcs=anchors.map((p,i)=>mod(anchors[(i+1)%3].arc-p.arc));
 const warnings=[];
 if(screenUnavailable)warnings.push('A simulação da tela ficou complexa. A prévia mostra as placas fechadas. Confira a tela ao fatiar o 3MF.');
 if(Math.max(toolWidth,toolDepth)>240)warnings.push('Confira se o molde duplo cabe na mesa da impressora. Se precisar, reduza o tamanho do enfeite e gere novamente.');
 if(adapted)warnings.push('Unimos as áreas separadas por uma borda comum. Confira o contorno antes de imprimir.');
 return {parts,preview:screenUnavailable?undefined:preview,mounted,seated,secondSeat,warnings,info:{double:true,screen:s.screen===true,gyroid,shared,target,frameLimited,frameMax,anchors:positions,arcs,length,deep,land,toolWidth,toolDepth,w:W,h:H,t,gap,guide,flange,
  nameHeight,limited:nameHeight!=null&&!s.autoSize&&nameHeight<s.size-.01,adapted}};
}

function afThermoUpdate(model,update){
 if(model.generator!=='termomoldagem')return afNovosUpdate(model,update,afPencilUpdate);
 let settings=update(model.settings);
 const old=model.settings;
 if(old.autoDepth&&!settings.autoDepth){
  const span=settings.form==='rounded'||settings.form==='oval'?Math.max(settings.width,settings.height):settings.width;
  settings={...settings,pocket:Math.round(.54*span)/2};
 }
 if(settings.double&&!old.double){
  settings={...settings,thickness:Math.max(1.2,settings.thickness),form:settings.source==='image'?'contour':settings.form};
 }
 if(settings.double&&settings.source==='image'&&old.source!=='image')settings={...settings,form:'contour'};
 if(settings.source==='image')return {...model,settings,art:old.source==='image'?model.art:model.lastImage||afRocket()};
 if(settings.form==='contour')return {...model,settings:{...settings,form:'rounded'},art:afNameArt(settings),lastImage:model.art};
 const changed=old.source!=='name'||['text','font','letterStyle','intensity','letterSpacing'].some(k=>settings[k]!==old[k]);
 return {...model,settings,art:changed?afNameArt(settings):model.art,
  lastImage:old.source==='image'?model.art:model.lastImage};
}

function afThermoHead(h,s,change,tab,busy){
 const opt=(source,label)=>h('button',{type:'button',disabled:busy,'aria-pressed':s.source===source,
  onClick:()=>{change('source')(source);tab('medidas')}},label);
 const mode=(value,label)=>h('button',{type:'button','aria-pressed':!!s.double===value,disabled:busy,
  onClick:()=>{change('double')(value);tab('medidas')}},label);
 return h('div',{className:'af-thermo-header'},
  h('div',{className:'af-si-options',role:'group','aria-label':'Tipo de enfeite'},mode(false,'Simples'),mode(true,'Duplo 3D')),
  s.double&&h('p',{className:'af-double-note'},'Duas metades espelhadas e três presilhas. Faça uma impressão de teste.'),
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
   s.source==='name'&&afLetterPicker(h,s,change),
   s.source==='name'&&afLetterSpacing(h,s,change),
   s.source==='name'&&!s.autoSize&&b('size','Altura do nome',4,60,.5,'A altura inclui os acentos e o efeito das letras. Se faltar espaço, o nome será reduzido para caber na placa.'),
   s.source==='name'&&toggle('Ajustar nome à placa','autoSize'),
   art.error&&h('p',{role:'alert',className:'form-error'},art.error),
   h(Select,{value:s.form,label:'Formato do enfeite',options:[['rounded','Retangular arredondado'],['oval','Oval'],['disc','Redondo'],...(s.source==='image'?[['contour','Contorno da imagem']]:[])],onChange:change('form')}),
   s.form==='contour'?grid(b('width','Tamanho máximo',40,140,1),b('margin','Borda da arte',1,6,.1)):s.form==='disc'?b('width','Diâmetro plano',40,140,1):grid(b('width','Largura plana',40,140,1),b('height','Altura',30,120,1)),
   s.form==='contour'&&hint('A placa e os moldes seguem a silhueta. Os detalhes internos ficam gravados. Aumente a borda para unir elementos próximos.'),
   s.double&&toggle('Tela no 3MF · Giroide','screen'),
   s.double&&s.screen&&h('label',{className:'range-field'},h('span',null,'Densidade do giroide ',h('output',null,s.gyroid+'%')),
    h('input',{type:'range','aria-label':'Densidade do giroide','aria-valuetext':s.gyroid+'%',value:s.gyroid,min:10,max:50,step:1,onChange:e=>change('gyroid')(+e.target.value)})),
   s.double&&s.screen&&h('div',{className:'af-density-labels'},h('span',null,'10% · Mais aberta'),h('span',null,'50% · Mais fechada')),
   s.double&&hint(s.screen?'A prévia se atualiza ao ajustar a densidade. O 3MF guarda essa porcentagem só na frente e no verso. Para STL, ajuste no fatiador.':'O fatiador usará o seu perfil de impressão para as placas.'),
   s.double&&b('frameMax','Altura máxima da fêmea',10,70,1,'Limite total da moldura vazada. O macho se ajusta para deixar ao menos 2 mm livres sob a placa moldada. Uma peça menor pode usar uma fêmea mais baixa.'),
   s.double&&toggle('Profundidade automática','autoDepth'),
   s.double&&(s.autoDepth?hint('Calculada por lado, com base em 27% da maior medida da arte com borda. Desative para ajustar em milímetros.'):
    b('pocket','Profundidade por lado',3,60,.5,'A prévia mostra a medida atingida. Áreas estreitas limitam a profundidade.')),
   s.double&&b('clipFit','Folga da presilha',.1,.4,.05),
   s.double&&h('label',{className:'range-field'},h('span',null,'Posição das presilhas ',h('output',null,s.clipPhase===0?'Automática':s.clipPhase+'%')),
    h('input',{type:'range','aria-label':'Posição das presilhas',value:s.clipPhase,min:-50,max:50,step:1,onChange:e=>change('clipPhase')(+e.target.value)})),
   s.double&&hint('A posição muda em relação a um terço do contorno. Desloque as três presilhas juntas para evitar pontas ou detalhes. Volte a zero para usar a posição automática.'),
   !s.double&&h('label',{className:'range-field'},h('span',null,'Curvatura ',h('output',null,s.angle+'°')),
    h('input',{type:'range','aria-label':'Curvatura',value:s.angle,min:20,max:100,step:1,onChange:e=>change('angle')(+e.target.value)})),
   !s.double&&hint('Quanto maior o ângulo, mais fechada fica a curva. Regule a gravação e a folga na aba Moldes.'),
   toggle(s.double?'Alça na primeira presilha':'Furo para pendurar','hanging'),s.hanging&&b('hole','Diâmetro do furo',2,6,.1)),
  section('peca',
   grid(b('thickness','Espessura',s.double?1.2:.8,2.4,.1),b('cut','Gravação',.2,1,.1)),
   hint('A gravação é em baixo-relevo. Deixe pelo menos 0,6 mm no fundo da placa.'),
   toggle('Gerar o par de moldes','molds'),
   s.molds&&h('p',{className:'af-petg'},h('strong',null,'Moldes em PETG, no mínimo. PLA proibido. '),
    'Confira a resistência térmica do filamento sob pressão. O PETG também pode deformar com o calor.'),
   s.molds&&grid(b('gap','Folga entre faces',.1,1,.1),b('base',s.double?'Base do macho':'Base dos moldes',3,8,.5)),
   s.molds&&grid(b('flange','Borda do macho',4,12,.5),b('guide','Folga por lado',.2,.8,.05)),
   s.molds&&hint('A borda serve de pega e bate na fêmea ao fechar. A folga por lado regula o encaixe da placa plana. A folga entre faces se soma à espessura da placa.'),
   s.double?h('details',{className:'af-assembly',open:true},h('summary',null,'Como montar o enfeite duplo'),
    h('ol',null,
     h('li',null,'Confira as medidas dos moldes na prévia. Imprima frente, verso e presilhas separados dos moldes. Não redimensione as peças no fatiador.'),
     h('li',null,'Teste a frio com as gravações para baixo. No berço único, molde uma metade por vez com o mesmo par. Se houver dois berços, ponha a frente à direita e o verso à esquerda.'),
     h('li',null,'Use proteção térmica e ventilação. Faça uma prova com menor profundidade se o material afinar demais ou rasgar. Aqueça a área a moldar conforme o fabricante. Preserve a borda plana e as janelas das presilhas.'),
     h('li',null,'Alinhe o macho com a fêmea, pressione sem forçar e mantenha os dedos afastados. Espere esfriar.'),
     h('li',null,'Junte as bordas com as cavidades voltadas para dentro. Deslize as presilhas até as travas entrarem nas três janelas. Teste a retenção antes de pendurar. Peças pequenas, mantenha longe de crianças.'))):
   h('details',{className:'af-assembly',open:true},h('summary',null,'Como montar e testar'),
    h('ol',null,h('li',null,'Imprima a placa com a gravação para cima. Apoie as bases planas dos moldes na mesa.'),
     h('li',null,'Teste o encaixe a frio. A placa deve entrar sem forçar. Use as marcas centrais para alinhar o furo, principalmente no formato redondo.'),
     h('li',null,'Com proteção térmica e ventilação, aqueça apenas a placa conforme as instruções do fabricante. Encaixe-a na fêmea com a gravação para baixo.'),
     h('li',null,'Vire o macho sobre a placa e alinhe as marcas das bordas. Mantenha os dedos fora da área de fechamento. Pressione aos poucos, sem forçar. Espere esfriar antes de soltar.')))));
}

function afThermoInfo(h,result,view,canExport,approved,setApproved){
 const {w,h:height,span,rise,t,gap,flange,guide,recess}=result.info;
 const fmt=n=>Number(n.toFixed(2)).toString().replace('.',',');
 const dims=(...ns)=>ns.map(fmt).join(' × ')+' mm';
 const stats=(a,b)=>h('div',null,h('small',null,a),h('strong',null,b));
 const pair=!!result.seated,d=result.info.double;
 const bedWidth=result.parts.reduce((sum,p)=>sum+p.width,0)+(pair?24:0);
 const bedDepth=Math.max(...result.parts.map(p=>p.depth));
 const seat=['assento','assento2','convexo','concavo'].includes(view);
 const help={assento:result.info.contour?'Coloque a placa com a gravação para baixo e alinhe as marcas do macho e da fêmea.':'Placa no rebaixo da fêmea, com a gravação para baixo. Alinhe o furo, se houver, com a marca na borda.',
  concavo:'O rebaixo mantém a placa no esquadro. Teste o encaixe a frio antes de aquecer.',
  convexo:'Segure o macho pela borda. Vire a face curva para baixo e alinhe as marcas com as da fêmea.',
  montada:'Curva simulada. Faça uma prova com o material escolhido.'};
 return h('div',{className:'af-si-info af-mini-info',role:'status'},
  d?h('div',{className:'af-si-summary'},
   stats('Cada metade plana',dims(w,height,t)),
   stats('Profundidade por lado',dims(result.info.deep)),
   pair&&stats('Moldes · largura × comprimento',dims(result.info.toolWidth,result.info.toolDepth)),
   pair&&stats('Altura da fêmea',dims(result.parts[3].height)),
   pair&&stats('Altura do macho com base',dims(result.parts[2].height)),
   stats('Intervalos no contorno',result.info.arcs.map(n=>fmt(n)+' mm').join(' · '))):
  h('div',{className:'af-si-summary'},stats('Placa plana',dims(w,height,t)),
   ...(seat?[stats('Borda do macho',dims(flange)),stats('Folga por lado',dims(guide)),stats('Rebaixo',dims(recess))]:
   [stats('Largura após a dobra',dims(span)),stats('Profundidade',dims(rise)),pair&&stats('Vão entre moldes',dims(t+gap))])),
  !seat&&result.info.nameHeight!=null&&h('p',{className:'af-name-height'},
   h('strong',null,'Altura gravada de '+dims(result.info.nameHeight)),
   result.info.limited?' · Nome reduzido para caber. Aumente a placa ou diminua o espaçamento.':''),
  d&&result.preview&&!['convexo','concavo','presilha1'].includes(view)&&h('p',{className:'af-screen-note'},
   h('strong',null,'Tela simulada · Giroide '+result.info.gyroid+'%'),' As aberturas podem variar com o bico, as camadas e o fatiador.'),
  d&&pair&&h('p',{className:'af-name-height'},
   h('strong',null,result.info.shared?'Um único berço para as duas metades. ':'Dois berços espelhados para este contorno. '),
   result.info.shared?'Use o mesmo macho e a mesma fêmea vazada. Molde a frente, espere esfriar e repita com o verso.':'A silhueta é assimétrica. Posicione a frente à direita e o verso à esquerda.'),
  d&&pair&&h('details',{className:'af-screen-help'},
   h('summary',null,'Como o macho se ajusta à fêmea'),
   h('p',null,'A fêmea tem '+dims(result.parts[3].height)+'. O relevo do macho ocupa '+dims(result.info.deep)+'. O restante corresponde à placa de '+dims(t)+', à folga de '+dims(gap)+' e aos 2 mm livres até a mesa.'),
   h('p',null,'O macho ganha relevo junto à borda com uma rampa arredondada. A faixa de apoio tem '+dims(result.info.land)+' na região comum e as três abas das presilhas continuam planas. Gere e utilize o par de moldes da mesma versão. Imprima um par de teste com o material e a espessura escolhidos. Se algum detalhe ficar plano demais, aumente o tamanho ou a borda da arte.'),
   h('p',null,'A base de '+dims(result.parts[2].height-result.info.deep)+' fica fora do encaixe. Por isso o macho mede '+dims(result.parts[2].height)+' no total.')),
  d&&result.info.deep+.01<result.info.target&&h('p',{role:'status'},result.info.frameLimited?
   'A altura máxima da fêmea limitou a profundidade a '+dims(result.info.deep)+' por lado. Para aprofundar, aumente esse limite em Essencial e gere o conjunto novamente.':
   'A área útil limitou a profundidade de '+dims(result.info.target)+' para '+dims(result.info.deep)+' por lado. Aumente o tamanho ou a borda.'),
  d?h('p',null,view==='assento2'?'Segundo encaixe. Coloque o verso com a gravação para baixo.':
   view==='assento'?(result.info.shared?'Primeiro encaixe. Coloque a frente com a gravação para baixo.':'Gravações para baixo. Frente à direita e verso à esquerda.'):
   view==='montada'?'Montagem simulada. As três presilhas encaixam depois de esfriar. Confira a retenção em uma prova física.':
   'O verso espelha também a gravação. Reorganize as peças em mesas separadas no fatiador, mantendo a escala.'):
  h('p',null,help[view]||(pair?'Área do conjunto no 3MF de '+dims(bedWidth,bedDepth)+'. Reorganize no fatiador se necessário.':'O arquivo inclui somente a placa plana.')),
  d&&h('details',{className:'af-screen-help'},
   h('summary',null,result.info.screen?'Tela no 3MF · Como conferir no fatiador':'Como imprimir a frente e o verso em tela'),
   h('p',null,result.info.screen?
    'Abra o 3MF como projeto no Bambu Studio ou PrusaSlicer. Mantenha as peças como objetos separados. O perfil de tela se aplica só à frente e ao verso. Confira a prévia após fatiar.':
    'Para incluir o perfil de tela no projeto, ative Tela no 3MF em Essencial e gere os modelos novamente.'),
   h('p',null,'Se usar STL ou o fatiador ignorar o perfil, configure as duas placas manualmente.'),
   h('ol',null,
    h('li',null,'Separe as placas dos moldes e das presilhas. Selecione as duas placas.'),
    h('li',null,'Use 2 paredes e preenchimento giroide (Gyroid) a '+result.info.gyroid+'%.'),
    h('li',null,'Defina 0 camadas sólidas no topo e no fundo. Zere também as espessuras mínimas dessas camadas, se houver.'),
    h('li',null,'Fatie e confira as aberturas na prévia das camadas. Teste a resistência das bordas antes de moldar.')),
   h('strong',null,'Mantenha as camadas sólidas nos moldes e nas presilhas.')),
  pair&&h('div',{className:'af-petg'},
   h('strong',null,'PLA proibido nos moldes. PETG é o mínimo. '),
   canExport?'Confirme para baixar os moldes e confira o filamento no fatiador.':'Verifique a resistência ao calor sob pressão.',
   canExport&&h('label',null,h('input',{type:'checkbox',checked:approved===result.info,
    onChange:event=>setApproved(event.target.checked?result.info:null)}),
    'Usarei PETG ou material de maior resistência térmica, adequado à temperatura de trabalho.')));
}

const thermoCSS=String.raw`
.af-petg{padding:10px 12px;border:1px solid #ffd699;border-radius:9px;background:#fff8e9;color:#774009;font-size:13px;line-height:1.48;margin:9px 0 0}
.af-si-fields .af-petg{margin:0;color:#774009}
.af-si-info .af-screen-note{color:#125276;background:#eaf7ff;border-radius:7px;padding:7px 10px;margin:9px 0 0}
.af-density-labels{display:flex;justify-content:space-between;font-size:12px;color:#325473;gap:8px;margin-top:-6px;flex-wrap:wrap}
.af-screen-help{padding:9px 12px;border:1px solid #d0e4f7;background:#fff;color:#22486d;border-radius:9px;font-size:13px;line-height:1.5;margin-top:10px}
.af-screen-help summary{cursor:pointer;color:#0669ac;font-weight:650}
.af-screen-help ol{margin:6px 0;padding-left:20px}
.af-screen-help li{padding:2px 0}
.af-petg label{display:flex;align-items:flex-start;gap:9px;margin-top:6px;font-weight:600;cursor:pointer}
.af-petg input{flex:0 0 auto;width:17px;height:17px;accent-color:#0766aa;margin:1px 0 0}
.preview-panel:has(.af-petg) .download-menu button:disabled{color:#768293;cursor:not-allowed;background:#f4f6f9}
.preview-panel:has(.af-petg) .preview-tabs{flex-wrap:wrap}
.af-thermo-header{padding:13px 14px;background:#fff;border-bottom:1px solid #dce9f8}
.af-thermo-header .af-si-options{grid-template-columns:1fr 1fr}
.af-thermo-header .af-si-options+.af-si-options{margin-top:9px}
.af-thermo-header .af-double-note{font-size:12px;line-height:1.45;margin:8px 1px;color:#325473}
.preview-panel:has(.af-mini-info) .preview-tabs{flex-wrap:wrap}
.preview-panel:has(.af-mini-info) .download-menu{max-height:min(420px,60vh);overflow-y:auto}
.af-products{width:100%;display:grid;grid-template-columns:repeat(7,minmax(0,1fr))}
.af-products button{min-width:0;padding:10px 3px;gap:5px;font-size:13px;line-height:1.25}
@media(min-width:981px) and (max-width:1199px){.af-products button{flex-direction:column;font-size:12px}}
.af-products button:last-child{grid-column:auto}
@media(min-width:581px) and (max-width:980px){.af-products{grid-template-columns:repeat(24,minmax(0,1fr));gap:4px}.af-products button:nth-child(n){grid-column:span 6;flex-direction:column;font-size:12px}.af-products button:nth-child(n+5){grid-column:span 8}}
@media(max-width:580px){.af-products{grid-template-columns:repeat(2,minmax(0,1fr))}.af-products button{font-size:12px;padding:8px 5px;justify-content:flex-start}.af-products button:last-child{grid-column:1/-1;justify-content:center}.preview-panel:has(.af-mini-info) .preview-tabs{flex-wrap:wrap}}
`;

// Extensão comum à prévia gratuita e aos projetos com exportação autorizada.
export function thermoStudio(src){
 const is='o.id==="termomoldagem"',isName='('+is+'&&r.source==="name")';
 const patches=[
  // Projetos salvos antes do ajuste em milímetros preenchiam a área útil.
  ['const Tt={..._t.defaults,...Z.settings};','const Tt={..._t.defaults,...Z.settings};if(_t.id==="termomoldagem"&&Z.settings.size===undefined)Tt.autoSize=true;if(_t.id==="termomoldagem"&&Z.settings.double&&Z.settings.autoDepth===undefined)Tt.autoDepth=false;if(_t.id==="termomoldagem"&&Z.settings.double&&Z.settings.screen===undefined)Tt.screen=false;'],
  ['function afSample(id){return ', 'Yu.termomoldagem=afThermo;function afSample(id){return id==="termomoldagem"?afNameArt(afThermo.defaults):'],
  ['id=["lapis","caneta","etiqueta"].includes(product)', 'id=product==="termomoldagem"?"termomoldagem":["lapis","caneta","etiqueta"].includes(product)'],
  ['art:i.art.example||afNameProduct(id)','art:i.art.example||id==="termomoldagem"||i.generator==="termomoldagem"||afNameProduct(id)'],
  ["option('etiqueta-lapis','Etiqueta para lápis'", "option('termomoldagem','Termomoldagem','M3 6Q12 0 21 6V18Q12 12 3 18ZM3 21Q12 15 21 21'),option('etiqueta-lapis','Etiqueta para lápis'"],
  ['afPencilUpdate(Z,F)','afThermoUpdate(Z,F)'],
  // Aguarde o fim do movimento do controle. Uma geração manual, a troca
  // de projeto ou outra edição cancela o pedido de prévia pendente.
  ['const $=xy(i),Y=l?.key!==$;', 'const $=xy(i),Y=l?.key!==$;'+
   'const afPreviousGyroid=Qt.useRef(i);Qt.useEffect(()=>{const prev=afPreviousGyroid.current;afPreviousGyroid.current=i;'+
   'if(o!=="/"||i.generator!=="termomoldagem"||!i.settings.double||!i.settings.screen||prev.art!==i.art||prev.settings.gyroid===i.settings.gyroid||!Y)return;'+
   'const id=at.current,timer=setTimeout(()=>{if(id===at.current&&G.current===i)wt(i)},480);return()=>clearTimeout(timer)},[i,o]);'],
  ['i(afSample(o.id)),I("")','i('+is+'?afRocket():afSample(o.id)),I("")'],
  ['afNameProduct(o.id)?afPencilBadge(',is+'&&afThermoHead(w.createElement,r,F,y,O),'+isName+'?null:afNameProduct(o.id)?afPencilBadge('],
  ['afNameProduct(o.id)?afPencilFields(',is+'?afThermoFields(w.createElement,S,r,b,F,VC,mr,e):afNameProduct(o.id)?afPencilFields('],
  ['afNameProduct(o.id)?(o.id==="chaveiro-nome"?"Argola":"Encaixe")',is+'?"Moldes":afNameProduct(o.id)?(o.id==="chaveiro-nome"?"Argola":"Encaixe")'],
  ['!(afNameProduct(o.id)||afNovosNoImage(o.id))&&w.createElement("button",{type:"button",className:S==="imagem"','!'+isName+'&&!(afNameProduct(o.id)||afNovosNoImage(o.id))&&w.createElement("button",{type:"button",className:S==="imagem"'],
  ['!(afNameProduct(o.id)||afNovosNoImage(o.id))&&w.createElement("div",{className:"fields","data-section":"imagem"','!'+isName+'&&!(afNameProduct(o.id)||afNovosNoImage(o.id))&&w.createElement("div",{className:"fields","data-section":"imagem"'],
  ['label:o.id==="miniatura-relevo"?"Espelhar a arte"', 'label:('+is+'||o.id==="miniatura-relevo")?"Espelhar a arte"'],
  ['help:o.id==="miniatura-relevo"?"Inverte o desenho na horizontal."', 'help:('+is+'||o.id==="miniatura-relevo")?"Inverte o desenho na horizontal."'],
  ['[z,P]=Qt.useState(o.id==="miniatura-relevo"',
   '[afApproved,afConfirm]=Qt.useState(null),afBlocked='+is+'&&!!u?.seated&&afApproved!==u.info,[z,P]=Qt.useState(('+is+'||o.id==="miniatura-relevo")'],
  ['function L(j=null){if(!te||!E)return;', 'function L(j=null){if(!te||!E||(afBlocked&&(!j||["convexo","concavo"].includes(j))))return;'],
  ['type:"button",onClick:()=>L()','type:"button",disabled:afBlocked,onClick:()=>L()'],
  ['type:"button",onClick:()=>L(j.id)','type:"button",disabled:afBlocked&&["convexo","concavo"].includes(j.id),onClick:()=>L(j.id)'],
  ['const gt=YC(g||e.name);','const gt=YC(g||e.name),afFileId=id=>'+is+'&&["convexo","concavo"].includes(id)?id+"-petg":id;'],
  ['gt+"-"+j+".stl"','gt+"-"+afFileId(j)+".stl"'],
  ...(src.includes('gt+"-"+zt.id+".stl"')?[['gt+"-"+zt.id+".stl"','gt+"-"+afFileId(zt.id)+".stl"']]:[]),
  ...(src.includes('afDownload3mf(')?[
   ['filename,inks:parts[0]?.inks','filename,moldMaterial:parts[0]?.moldMaterial,plateInfill:parts[0]?.plateInfill,inks:parts[0]?.inks'],
   ['type:"button",onClick:()=>{$(false);afDownload3mf(u.parts)}',
    'type:"button",disabled:afBlocked,onClick:()=>{if(!afBlocked){$(false);afDownload3mf(u.parts)}}']]:[]),
  ['Tt=z==="montada"&&u?.mounted?', 'Tt=z==="assento2"&&u?.secondSeat?"assento2":z==="assento"&&u?.seated?"assento":z==="montada"&&u?.mounted?'],
  ['Tt==="montada"?u.mounted:', 'Tt==="assento2"?(u.preview?.secondSeat??u.secondSeat):Tt==="assento"?(u.preview?.seated??u.seated):Tt==="montada"?u.mounted:'],
  ['Tt==="silicone"?u.cured:u.parts','Tt==="silicone"?u.cured:(u.preview?.parts??u.parts)'],
  // Centralize a montagem no plano de contato e deixe girar até o verso.
  ['afAim=h[0].aim||0,E=new Nm','afTela=h[0].weave&&e!=="kit",afAim=afTela?h[0].height/2:h[0].aim||0,E=new Nm'],
  ['afAim?E.position.set(x*.32','afTela?E.position.set(x*.27,-x,afAim+x*1.48):afAim?E.position.set(x*.32'],
  ['et=afAim?Math.max((afAim*2','et=afTela?Math.max(g*.565+_*.09,(_+g*.27)*.56/at,afAim*1.35):afAim?Math.max((afAim*2'],
  ['A.maxPolarAngle=l?', 'A.maxPolarAngle=afTela&&h[0].formed?Math.PI-.07:l?'],
  ['afAim=e[0]?.aim||0,d=afAim ? .3','afTela=e[0]?.weave&&(e.length===1||e[0].formed),afAim=afTela?e[0].height/2:e[0]?.aim||0,d=afTela?1:afAim ? .3'],
  ['h=afAim ? .31','h=afTela?.265:afAim ? .31'],
  ['Math.min(N/x*.93,X/x*1.4)*_', '(afTela?Math.min(N*.89/(e[0].width+e[0].depth*.27),X*.88/(e[0].depth+e[0].width*.16),X*.74/e[0].height):Math.min(N/x*.93,X/x*1.4))*_'],
  ['Math.max(r?-1.51:.16,m+', 'Math.max(r||afTela&&e[0].formed?-1.51:.16,m+'],
  ['roughness:.64,metalness:.02,vertexColors:et}', 'roughness:.64,metalness:.02,vertexColors:et,side:I.weave?2:0}'],
  ['if(xt>=0)continue;','if(xt>=0&&!et.weave)continue;'],
  ['if(e==="montada")return o.map(', 'if(e==="montada"||e==="assento"||e==="assento2")return o.map('],
  ['label:gt,value:r[j],min:ct','label:gt,value:r[j]??('+is+'?afThermo.defaults[j]:r[j]),min:ct'],
  ['_t?z:"kit",Mt=', '_t?z:o.id==="termomoldagem"&&u?.info?.double&&z!=="kit"?"montada":o.id==="termomoldagem"&&u?.parts?.length===1?"placa":"kit",Mt='],
  ['be=(afNameProduct(o.id)||afNovosProduct(o.id))?[]:', 'be='+is+'?u?.info?.double?[["montada","Fechado"],["frente","Frente"],["verso","Verso"],...(u.seated?[["convexo","Macho"],["concavo","Fêmea"],["assento","Encaixe"],...(u.secondSeat?[["assento2","2º encaixe"]]:[])]:[]),["presilha1","Presilha"],["kit","Conjunto"]]:[["montada","Curva"],["placa","Plana"],...(u?.parts.length===3?[["convexo","Macho"],["concavo","Fêmea"],["assento","Encaixe"],["kit","Conjunto"]]:[])]:(afNameProduct(o.id)||afNovosProduct(o.id))?[]:'],
  ['(afNameProduct(o.id)||afNovosProduct(o.id))?o.title',is+'?(Tt==="montada"?(u?.info?.double?"Enfeite duplo 3D":"Enfeite curvado"):Tt==="assento2"?"Verso na fêmea":Tt==="assento"?(u?.secondSeat?"Frente na fêmea":u?.info?.double?"Metades na fêmea":"Placa na fêmea"):"Peças para impressão"):(afNameProduct(o.id)||afNovosProduct(o.id))?o.title'],
  ['te&&afNameProduct(o.id)&&afPencilInfo','te&&'+is+'&&afThermoInfo(w.createElement,u,Tt,E,afApproved,afConfirm),te&&afNameProduct(o.id)&&afPencilInfo'],
  ['afProducts(w.createElement,o.id,afChoose,d||O)', 'w.createElement("style",null,'+JSON.stringify(thermoCSS)+'),afProducts(w.createElement,o.id,afChoose,d||O)'],
  ['afShade=function shade(mesh,k){','afShade=function shade(mesh,k){if(mesh.weave)return mesh.thermal[k/3]/255;if(mesh.thermal)return mesh.thermal[k/3] ? .12 : 1;']
 ];
 for(const [key,value] of patches){
  if(src.split(key).length!==2)throw Error('Versão incompatível com termomoldagem • '+key.slice(0,46));
  src=src.replace(key,()=>value);
 }
 return 'const afThermo='+JSON.stringify(thermo)+',afThermoUpdate='+afThermoUpdate.toString()+
  ',afThermoFields='+afThermoFields.toString()+',afThermoInfo='+afThermoInfo.toString()+
  ',afThermoHead='+afThermoHead.toString()+';\n'+src;
}
