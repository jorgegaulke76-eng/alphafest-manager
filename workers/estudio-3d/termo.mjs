// A largura informada é o comprimento desenvolvido da linha neutra. Dobra cilíndrica de um eixo.
export const thermo={
 id:'termomoldagem',title:'Enfeite termomoldado',
 description:'Personalize a placa, veja a curvatura e prepare o par de moldes para impressão.',
 parts:[{id:'placa',name:'Placa plana'},{id:'convexo',name:'Macho convexo'},{id:'concavo',name:'Fêmea côncava'}],
 defaults:{source:'name',font:'Pacifico',text:'Laura',form:'rounded',letterStyle:'straight',intensity:60,letterSpacing:0,size:12,autoSize:false,margin:2,width:70,height:42,thickness:1.4,cut:.5,
  angle:80,hanging:true,hole:4,molds:true,gap:.3,base:4,flange:6,guide:.3,mirror:false,stroke:0,smoothing:.04}
};

export function buildThermo({CrossSection:C},{settings:s,paths},part){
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
  let blank,perimeter;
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
   const loopExtra=s.hanging?s.hole+2.2:0;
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
   if(body.toPolygons().length!==1||offset(body,-.45).toPolygons().filter(positive).length!==1)
    fail('A imagem tem partes separadas ou ligações muito finas. Aumente a borda ou una os elementos na imagem.');
   let hole;
   if(s.hanging){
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
   const gapTop=s.hanging?s.hole+4:0;
   if(s.hanging){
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

function afThermoUpdate(model,update){
 if(model.generator!=='termomoldagem')return afPencilUpdate(model,update);
 const settings=update(model.settings),old=model.settings;
 if(settings.source==='image')return {...model,settings,art:old.source==='image'?model.art:model.lastImage||afRocket()};
 if(settings.form==='contour')return {...model,settings:{...settings,form:'rounded'},art:afNameArt(settings),lastImage:model.art};
 const changed=old.source!=='name'||['text','font','letterStyle','intensity','letterSpacing'].some(k=>settings[k]!==old[k]);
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
   s.source==='name'&&afLetterPicker(h,s,change),
   s.source==='name'&&afLetterSpacing(h,s,change),
   s.source==='name'&&!s.autoSize&&b('size','Altura do nome',4,60,.5,'A altura inclui os acentos e o efeito das letras. Se faltar espaço, o nome será reduzido para caber na placa.'),
   s.source==='name'&&toggle('Ajustar nome à placa','autoSize'),
   art.error&&h('p',{role:'alert',className:'form-error'},art.error),
   h(Select,{value:s.form,label:'Formato do enfeite',options:[['rounded','Retangular arredondado'],['oval','Oval'],['disc','Redondo'],...(s.source==='image'?[['contour','Contorno da imagem']]:[])],onChange:change('form')}),
   s.form==='contour'?grid(b('width','Tamanho máximo',40,140,1),b('margin','Borda da arte',1,6,.1)):s.form==='disc'?b('width','Diâmetro plano',40,140,1):grid(b('width','Largura plana',40,140,1),b('height','Altura',30,120,1)),
   s.form==='contour'&&hint('A placa e os moldes seguem a silhueta. Os detalhes internos ficam gravados. Aumente a borda para unir elementos próximos.'),
   h('label',{className:'range-field'},h('span',null,'Curvatura ',h('output',null,s.angle+'°')),
    h('input',{type:'range','aria-label':'Curvatura',value:s.angle,min:20,max:100,step:1,onChange:e=>change('angle')(+e.target.value)})),
   hint('Quanto maior o ângulo, mais fechada fica a curva. Regule a gravação e a folga na aba Moldes.'),
   toggle('Furo para pendurar','hanging'),s.hanging&&b('hole','Diâmetro do furo',2,6,.1)),
  section('peca',
   grid(b('thickness','Espessura',.8,2.4,.1),b('cut','Gravação',.2,1,.1)),
   hint('A gravação é em baixo-relevo. Deixe pelo menos 0,6 mm no fundo da placa.'),
   toggle('Gerar o par de moldes','molds'),
   s.molds&&h('p',{className:'af-petg'},h('strong',null,'Moldes em PETG, no mínimo. PLA proibido. '),
    'Confira a resistência térmica do filamento sob pressão. O PETG também pode deformar com o calor.'),
   s.molds&&grid(b('gap','Folga entre faces',.1,1,.1),b('base','Base dos moldes',3,8,.5)),
   s.molds&&grid(b('flange','Borda do macho',4,12,.5),b('guide','Folga por lado',.2,.8,.05)),
   s.molds&&hint('A borda serve de pega e bate na fêmea ao fechar. A folga por lado regula o encaixe da placa plana. A folga entre faces se soma à espessura da placa.'),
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
 const pair=result.parts.length===3;
 const bedWidth=result.parts.reduce((sum,p)=>sum+p.width,0)+(pair?24:0);
 const bedDepth=Math.max(...result.parts.map(p=>p.depth));
 const seat=['assento','convexo','concavo'].includes(view);
 const help={assento:result.info.contour?'Coloque a placa com a gravação para baixo e alinhe as marcas do macho e da fêmea.':'Placa no rebaixo da fêmea, com a gravação para baixo. Alinhe o furo, se houver, com a marca na borda.',
  concavo:'O rebaixo mantém a placa no esquadro. Teste o encaixe a frio antes de aquecer.',
  convexo:'Segure o macho pela borda. Vire a face curva para baixo e alinhe as marcas com as da fêmea.',
  montada:'Curva simulada. Faça uma prova com o material escolhido.'};
 return h('div',{className:'af-si-info af-mini-info',role:'status'},
  h('div',{className:'af-si-summary'},stats('Placa plana',dims(w,height,t)),
   ...(seat?[stats('Borda do macho',dims(flange)),stats('Folga por lado',dims(guide)),stats('Rebaixo',dims(recess))]:
   [stats('Largura após a dobra',dims(span)),stats('Profundidade',dims(rise)),pair&&stats('Vão entre moldes',dims(t+gap))])),
  !seat&&result.info.nameHeight!=null&&h('p',{className:'af-name-height'},
   h('strong',null,'Altura gravada de '+dims(result.info.nameHeight)),
   result.info.limited?' · Nome reduzido para caber. Aumente a placa ou diminua o espaçamento.':''),
  h('p',null,help[view]||(pair?'Área do conjunto no 3MF de '+dims(bedWidth,bedDepth)+'. Reorganize no fatiador se necessário.':'O arquivo inclui somente a placa plana.')),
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
.af-petg label{display:flex;align-items:flex-start;gap:9px;margin-top:6px;font-weight:600;cursor:pointer}
.af-petg input{flex:0 0 auto;width:17px;height:17px;accent-color:#0766aa;margin:1px 0 0}
.preview-panel:has(.af-petg) .download-menu button:disabled{color:#768293;cursor:not-allowed;background:#f4f6f9}
.preview-panel:has(.af-petg) .preview-tabs{flex-wrap:wrap}
.af-thermo-header{padding:13px 14px;background:#fff;border-bottom:1px solid #dce9f8}
.af-thermo-header .af-si-options{grid-template-columns:1fr 1fr}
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
  ['const Tt={..._t.defaults,...Z.settings};','const Tt={..._t.defaults,...Z.settings};if(_t.id==="termomoldagem"&&Z.settings.size===undefined)Tt.autoSize=true;'],
  ['function afSample(id){return ', 'Yu.termomoldagem=afThermo;function afSample(id){return id==="termomoldagem"?afNameArt(afThermo.defaults):'],
  ['id=["lapis","caneta","etiqueta"].includes(product)', 'id=product==="termomoldagem"?"termomoldagem":["lapis","caneta","etiqueta"].includes(product)'],
  ['art:i.art.example||afNameProduct(id)','art:i.art.example||id==="termomoldagem"||i.generator==="termomoldagem"||afNameProduct(id)'],
  ["option('etiqueta-lapis','Etiqueta para lápis'", "option('termomoldagem','Termomoldagem','M3 6Q12 0 21 6V18Q12 12 3 18ZM3 21Q12 15 21 21'),option('etiqueta-lapis','Etiqueta para lápis'"],
  ['afPencilUpdate(Z,F)','afThermoUpdate(Z,F)'],
  ['i(afSample(o.id)),I("")','i('+is+'?afRocket():afSample(o.id)),I("")'],
  ['afNameProduct(o.id)?afPencilBadge(',is+'&&afThermoHead(w.createElement,r,F,y,O),'+isName+'?null:afNameProduct(o.id)?afPencilBadge('],
  ['afNameProduct(o.id)?afPencilFields(',is+'?afThermoFields(w.createElement,S,r,b,F,VC,mr,e):afNameProduct(o.id)?afPencilFields('],
  ['afNameProduct(o.id)?(o.id==="chaveiro-nome"?"Argola":"Encaixe")',is+'?"Moldes":afNameProduct(o.id)?(o.id==="chaveiro-nome"?"Argola":"Encaixe")'],
  ['!(afNameProduct(o.id))&&w.createElement("button",{type:"button",className:S==="imagem"','!'+isName+'&&!(afNameProduct(o.id))&&w.createElement("button",{type:"button",className:S==="imagem"'],
  ['!(afNameProduct(o.id))&&w.createElement("div",{className:"fields","data-section":"imagem"','!'+isName+'&&!(afNameProduct(o.id))&&w.createElement("div",{className:"fields","data-section":"imagem"'],
  ['label:o.id==="miniatura-relevo"?"Espelhar a arte"', 'label:('+is+'||o.id==="miniatura-relevo")?"Espelhar a arte"'],
  ['help:o.id==="miniatura-relevo"?"Inverte o desenho na horizontal."', 'help:('+is+'||o.id==="miniatura-relevo")?"Inverte o desenho na horizontal."'],
  ['[z,P]=Qt.useState(o.id==="miniatura-relevo"',
   '[afApproved,afConfirm]=Qt.useState(null),afBlocked='+is+'&&u?.parts?.length===3&&afApproved!==u.info,[z,P]=Qt.useState(('+is+'||o.id==="miniatura-relevo")'],
  ['function L(j=null){if(!te||!E)return;', 'function L(j=null){if(!te||!E||(afBlocked&&j!=="placa"))return;'],
  ['type:"button",onClick:()=>L()','type:"button",disabled:afBlocked,onClick:()=>L()'],
  ['type:"button",onClick:()=>L(j.id)','type:"button",disabled:afBlocked&&j.id!=="placa",onClick:()=>L(j.id)'],
  ['const gt=YC(g||e.name);','const gt=YC(g||e.name),afFileId=id=>'+is+'&&id!=="placa"?id+"-petg":id;'],
  ['gt+"-"+j+".stl"','gt+"-"+afFileId(j)+".stl"'],
  ...(src.includes('gt+"-"+zt.id+".stl"')?[['gt+"-"+zt.id+".stl"','gt+"-"+afFileId(zt.id)+".stl"']]:[]),
  ...(src.includes('afDownload3mf(')?[
   ['filename,inks:parts[0]?.inks','filename,moldMaterial:parts[0]?.moldMaterial,inks:parts[0]?.inks'],
   ['type:"button",onClick:()=>{$(false);afDownload3mf(u.parts)}',
    'type:"button",disabled:afBlocked,onClick:()=>{if(!afBlocked){$(false);afDownload3mf(u.parts)}}']]:[]),
  ['Tt=z==="montada"&&u?.mounted?', 'Tt=z==="assento"&&u?.seated?"assento":z==="montada"&&u?.mounted?'],
  ['Tt==="montada"?u.mounted:', 'Tt==="assento"?u.seated:Tt==="montada"?u.mounted:'],
  ['if(e==="montada")return o.map(', 'if(e==="montada"||e==="assento")return o.map('],
  ['label:gt,value:r[j],min:ct','label:gt,value:r[j]??('+is+'?afThermo.defaults[j]:r[j]),min:ct'],
  ['_t?z:"kit",Mt=', '_t?z:o.id==="termomoldagem"&&u?.parts?.length===1?"placa":"kit",Mt='],
  ['be=afNameProduct(o.id)?[]:', 'be='+is+'?[["montada","Curva"],["placa","Plana"],...(u?.parts.length===3?[["convexo","Macho"],["concavo","Fêmea"],["assento","Encaixe"],["kit","Conjunto"]]:[])]:afNameProduct(o.id)?[]:'],
  ['afNameProduct(o.id)?o.title',is+'?(Tt==="montada"?"Enfeite curvado":Tt==="assento"?"Placa na fêmea":"Peças para impressão"):afNameProduct(o.id)?o.title'],
  ['te&&afNameProduct(o.id)&&afPencilInfo','te&&'+is+'&&afThermoInfo(w.createElement,u,Tt,E,afApproved,afConfirm),te&&afNameProduct(o.id)&&afPencilInfo'],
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
