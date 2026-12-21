// Marcador de taça AlphaFest. A presilha e a placa são uma única extrusão:
// não há mecanismos articulados, peças emprestadas nem necessidade de suporte.
export const glass={
 id:'marcador-taca',title:'Marcador de taça',
 description:'Crie nomes para taças e copos em uma peça com presilha, pronta para imprimir deitada.',
 parts:[{id:'marcador',name:'Marcadores'}],
 defaults:{text:'Sofia',font:'Pacifico',letterStyle:'straight',intensity:60,letterSpacing:0,
  style:'fine',size:14,maxWidth:75,border:.15,plate:2.4,relief:.8,
  clipGap:1.6,clipDepth:13,clipWall:1.6,clipSide:'center',plateColor:'#f0ede7',reliefColor:'#b38a44'}
};

export function glassNames(text){
 return String(text??'').normalize('NFC').split(/[,;\n]+/).map(s=>s.trim()).filter(Boolean);
}

// Cada nome é traçado com as fontes locais do Estúdio. Empacota os contornos
// na própria arte (não apenas nas opções), para salvar e reabrir o lote intacto.
export function glassArt(s,nameArt){
 const names=glassNames(s.text);
 const invalid=error=>({name:'Marcadores de taça',paths:[],example:false,error});
 if(names.length<1||names.length>12)return invalid('Digite de 1 a 12 nomes separados por vírgula ou por linha.');
 const rows=Math.ceil(names.length/2),cols=Math.min(2,names.length),scale=1/Math.max(rows,cols),paths=[];
 for(const [i,text] of names.entries()){
  const a=nameArt({...s,text});
  if(a.error)return invalid(text.slice(0,24)+': '+a.error);
  const x=(i%cols)*scale+(1-cols*scale)/2,y=Math.floor(i/cols)*scale+(1-rows*scale)/2;
  for(const line of a.paths)paths.push(line.map(([u,v])=>[x+(.08+.84*u)*scale,y+(.08+.84*v)*scale]));
 }
 return {name:names.length===1?names[0]:names.length+' marcadores de taça',paths,example:false};
}

export function buildGlass({CrossSection:C},{settings:s,paths},part){
 const owned=[],own=x=>(owned.push(x),x),fail=message=>{throw Error(message)};
 for(const [k,min,max] of [['size',5,16],['maxWidth',30,100],['border',.1,3],['plate',1.8,4],
  ['relief',.4,1.6],['clipGap',.8,5],['clipDepth',8,18],['clipWall',1.6,3]]){
  if(!Number.isFinite(s[k])||s[k]<min||s[k]>max)fail('Confira as medidas do marcador de taça.');
 }
 if(!['fine','outline','capsule'].includes(s.style)||!['left','center','right'].includes(s.clipSide))
  fail('Escolha o formato da placa e a posição da presilha.');
 const names=String(s.text??'').normalize('NFC').split(/[,;\n]+/).map(v=>v.trim()).filter(Boolean);
 if(names.length<1||names.length>12||!paths?.length)fail('Digite de 1 a 12 nomes válidos.');
 const rows=Math.ceil(names.length/2),cols=Math.min(2,names.length),cell=1/Math.max(rows,cols),ox=(1-cols*cell)/2,oy=(1-rows*cell)/2;
 const groups=names.map(()=>[]);
 for(const line of paths){
  const [u,v]=line[0]??[],col=Math.floor((u-ox)/cell),row=Math.floor((v-oy)/cell),i=row*cols+col;
  if(!groups[i]||col<0||col>=cols||row<0||row>=rows||!line.every(([x,y])=>
   x>=ox+col*cell-1e-6&&x<=ox+(col+1)*cell+1e-6&&y>=oy+row*cell-1e-6&&y<=oy+(row+1)*cell+1e-6))
   fail('Reabra ou gere novamente a arte do lote.');
  groups[i].push(line.map(([x,y])=>[((x-ox)/cell-col-.08)/.84,1-((y-oy)/cell-row-.08)/.84]));
 }
 const offset=(p,r)=>own(p.offset(r,'Round',2,36)),move=(p,x,y)=>own(p.translate([x,y]));
 const box=(w,h,x=0,y=0)=>move(own(C.square([w,h],true)),x,y);
 const disk=(x,y,r)=>move(own(C.circle(r,48)),x,y);
 const round=(w,h,r,x,y)=>offset(box(w-2*r,h-2*r,x,y),r);
 const capsule=(p,q,r)=>own(own(disk(...p,r).add(disk(...q,r))).hull());
 const area=a=>a.reduce((n,[x,y],i)=>{const [u,v]=a[(i+1)%a.length];return n+x*v-y*u},0);
 const outer=p=>own(new C(p.toPolygons().filter(a=>area(a)>0),'NonZero'));
 const meshes=[],details=[],warnings=[];
 try{
  for(const [i,rings] of groups.entries()){
   if(!rings.length)fail('Há um nome sem contorno. Revise a lista.');
   const letter=own(new C(rings,'NonZero')),b=letter.bounds(),w=b.max[0]-b.min[0],h=b.max[1]-b.min[1];
   if(letter.isEmpty()||!(w>0&&h>0))fail('Um dos nomes não possui letras visíveis.');
   const scale=Math.min(s.size/h,(s.maxWidth-2*s.border)/w),height=h*scale,width=w*scale;
   if(height<3.3)fail('O nome '+names[i]+' ficaria pequeno demais. Aumente a largura máxima ou use uma fonte mais estreita.');
   if(height<s.size-.05)warnings.push(names[i]+': altura reduzida para '+height.toFixed(1).replace('.',',')+' mm.');
   const text=own(move(letter,-(b.min[0]+b.max[0])/2,-(b.min[1]+b.max[1])/2).scale(scale));
   const g=s.clipGap,t=s.clipWall,reach=s.clipDepth,L=reach+t+g/2,margin=s.border;
   const fine=s.style==='fine',W=Math.max(width+2*margin,L+4),H=height+2*margin,y=-H/2;
   const center=s.clipSide==='left'?(-W+L)/2+1:s.clipSide==='right'?(W-L)/2-1:0;
   // A faixa de união deixa a base sólida sob os acentos; as ligações mais
   // curtas entre ilhas mantêm os vazios e as reentrâncias do nome.
   let profile;
   if(s.style==='capsule')profile=round(W,H,Math.min(2.6,H/3,1.5*margin),0,0);
   else{
    // Letras livres: preserva até os vazados no corpo, sem uma placa
    // de contorno larga. Uma pequena longarina arqueada dá apoio à escrita.
    const back=fine?offset(text,margin):outer(offset(outer(text),margin));
    let rail;
    if(fine){
     const radius=.66,half=W/2-radius;
     const points=Array.from({length:25},(_,k)=>{
      const x=half*(k/12-1),distance=Math.abs(x-center);
      // Forma uma curva suave nas pontas e mantém praticamente plana
      // a zona que recebe a presilha, inclusive quando deslocada.
      const p=Math.min(1,Math.max(0,(distance-L/2)/Math.max(2.5,half+Math.abs(center)-L/2)));
      return [x,y+radius+.28*(x/half)**2+1.38*p*p*(3-2*p)];
     });
     rail=disk(...points[0],radius);
     for(let k=1;k<points.length;k++)rail=own(rail.add(capsule(points[k-1],points[k],radius)));
    }else rail=round(W,2.4,1,0,y+1.2);
    profile=own(back.add(rail));
    const loops=own(profile.simplify(.025)).toPolygons().filter(p=>area(p)>0);
    if(loops.length>100)fail('Use uma fonte com menos detalhes.');
    const links=[],root=loops.map((_,i)=>i);
    for(let a=0;a<loops.length;a++)for(let b=0;b<a;b++){
     let best=Infinity,p,q;
     for(const x of loops[a])for(const z of loops[b]){
      const d=(x[0]-z[0])**2+(x[1]-z[1])**2;
      if(d<best){best=d;p=x;q=z}
     }
     links.push({a,b,p,q,best});
    }
    for(const {a,b,p,q} of links.sort((a,b)=>a.best-b.best)){
     if(root[a]===root[b])continue;
     profile=own(profile.add(capsule(p,q,fine?Math.max(.56,Math.min(margin,.9)):Math.max(.85,Math.min(margin,1.45)))));
     const old=root[b];for(let k=0;k<root.length;k++)if(root[k]===old)root[k]=root[a];
    }
    if(fine){
     // Até três ancoragens locais, somente onde a distância à longarina
     // é pequena. Reforça as extremidades sem preencher as letras.
     const letterPoints=back.toPolygons().filter(p=>area(p)>0).flat();
     const railPoints=rail.toPolygons().flat();
     for(const center of [-width/3,0,width/3]){
      let best=Infinity,a,b;
      for(const p of letterPoints){
       if(Math.abs(p[0]-center)>Math.max(2,width/6))continue;
       for(const q of railPoints){
        const d=(p[0]-q[0])**2+(p[1]-q[1])**2;
        if(d<best){best=d;a=p;b=q}
       }
      }
      if(best>.08&&best<12.25)profile=own(profile.add(capsule(a,b,.56)));
     }
     profile=own(profile.intersect(box(W,H+8,0,y+H/2)));
    }
   }
   // Mordente aberto, com raiz circular e boca em rampa. A face superior
   // invade a faixa 0,9 mm para uma união sólida. O vão nunca cruza a placa.
   const overlap=.9,cy=y+overlap-t-g/2,clipH=g+2*t;
   const start=-L/2,end=L/2,rootX=start+t+g/2;
   let stock;
   if(fine){
    // Presilha própria: raiz circular de parede cheia e dois braços
    // esbeltos, tangentes, com o inferior afunilado e ponta arredondada.
    const r=t/2,rTip=t*.42,root=disk(rootX,cy,g/2+t);
    const upper=capsule([rootX,cy+g/2+r],[end-r,cy+g/2+r],r);
    const lowerStart=disk(rootX,cy-g/2-r,r);
    const lowerEnd=disk(end-rTip,cy-g/2-rTip-.25,rTip);
    const lower=own(own(lowerStart.add(lowerEnd)).hull());
    stock=own(own(root.add(upper)).add(lower));
   }else stock=round(L,clipH,.7,0,cy);
   const bore=own(disk(rootX,cy,g/2).add(box(end-rootX+2,g,(rootX+end+2)/2,cy)));
   const flare=.38,lead=2.4;
   const mouth=own(new C([[[end-lead,cy-g/2],[end+1,cy-g/2-flare],[end+1,cy+g/2+flare],[end-lead,cy+g/2]]],'NonZero'));
   let jaw=own(stock.subtract(own(bore.add(mouth))));
   if(s.clipSide==='right')jaw=own(jaw.mirror([1,0]));
   jaw=move(jaw,center,0);
   const section=own(profile.add(jaw)),base=own(section.extrude(s.plate));
   const raised=own(own(text.extrude(s.relief+.025)).translate([0,0,s.plate-.025]));
   let model=own(base.add(raised));
   const bounds=model.boundingBox(),dx=-(bounds.min[0]+bounds.max[0])/2,dy=-(bounds.min[1]+bounds.max[1])/2;
   model=own(model.translate([dx,dy,0]));
   const mesh=part(own(model.simplify(.0001)),'Marcador '+(i+1),'marcador',own);
   details.push({height,width:mesh.width,depth:mesh.depth,baseArea:section.area(),letterArea:text.area(),volume:model.volume(),clip:{x:center+dx,y:cy+dy,root:s.clipSide==='right'?-rootX:rootX,mouth:s.clipSide==='right'?-end:end}});
   meshes.push(mesh);
  }
  // Empacota as peças independentes em uma única malha de exportação.
  // Não usa o layout de conjunto do editor, que espaça as peças em fila.
  const spacing=4,limit=250,layout=[];let x=0,y=0,rowH=0,maxX=0;
  for(const mesh of meshes){
   if(x>0&&x+mesh.width>limit){x=0;y+=rowH+spacing;rowH=0}
   if(y+mesh.depth>limit)fail('O lote não cabe em uma mesa de 250 × 250 mm. Divida os nomes em dois projetos.');
   layout.push([x+mesh.width/2,y+mesh.depth/2]);x+=mesh.width+spacing;maxX=Math.max(maxX,x-spacing);rowH=Math.max(rowH,mesh.depth);
  }
  const maxY=y+rowH,totalV=meshes.reduce((n,m)=>n+m.positions.length,0),totalT=meshes.reduce((n,m)=>n+m.indices.length,0);
  if(totalT/3>120000||totalV>360000)fail('O lote ficou complexo demais. Divida os nomes em projetos menores.');
  const positions=new Float32Array(totalV),indices=new Uint32Array(totalT);let a=0,b=0;
  for(const [i,m] of meshes.entries()){
   const [dx,dy]=layout[i];for(let j=0;j<m.positions.length;j+=3){
    positions[a+j]=m.positions[j]+dx-maxX/2;positions[a+j+1]=m.positions[j+1]+dy-maxY/2;positions[a+j+2]=m.positions[j+2];
   }
   for(let j=0;j<m.indices.length;j++)indices[b+j]=m.indices[j]+a/3;
   details[i].clip.x+=dx-maxX/2;details[i].clip.y+=dy-maxY/2;a+=m.positions.length;b+=m.indices.length;
  }
  const mesh={id:'marcador',label:names.length===1?'Marcador de taça':names.length+' marcadores na mesa',positions,indices,width:maxX,depth:maxY,height:s.plate+s.relief,plateZ:s.plate,layerZ:s.plate+s.relief};
  return {parts:[mesh],warnings,info:{glass:true,count:names.length,gap:s.clipGap,details}};
 }finally{for(let i=owned.length-1;i>=0;i--)owned[i].delete()}
}

function glassFields(h,tab,s,b,change,Select,Toggle){
 if(tab==='cores')return afMiniFields(h,tab,s,b,change,Select,Toggle);
 const group=(...c)=>h('div',{className:'field-grid'},...c),hint=t=>h('p',{className:'field-hint'},t);
 const choose=(key,label,options)=>h(Select,{label,value:s[key],options,onChange:change(key)});
 const panel=(name,...c)=>h('div',{className:'fields af-mini-fields','data-section':name,hidden:tab!==name},...c);
 return h('div',null,
  panel('medidas',
   h('label',{className:'field'},h('span',null,'Nomes para as taças'),h('textarea',{className:'af-pencil-text',rows:3,maxLength:320,value:s.text,placeholder:'Sofia, João, Lívia',onChange:e=>change('text')(e.target.value)})),
   hint('Separe os nomes por vírgula ou por linha. Até 12 por projeto; o lote é distribuído em uma mesa de até 250 × 250 mm.'),
   h(afFontPicker,{value:s.font,change:change('font'),Select}),afLetterPicker(h,s,change),afLetterSpacing(h,s,change),
   choose('style','Estilo do marcador',[['fine','Delicado · letras livres'],['outline','Contorno do nome'],['capsule','Placa arredondada']]),
   group(b('size','Altura das letras',5,16,.5),b('maxWidth','Largura máxima',30,100,1)),
   group(b('border','Borda das letras',.1,3,.05),b('relief','Relevo',.4,1.6,.1)),
   s.style==='fine'&&hint('Letras com vazados, ligações discretas e presilha de braços arredondados. Uma pequena borda ajuda na impressão.')),
  panel('peca',
   choose('clipSide','Posição da presilha',[['left','Esquerda'],['center','Central'],['right','Direita']]),
   group(b('clipGap','Abertura da presilha',.8,5,.1),b('clipDepth','Profundidade do encaixe',8,18,.5)),
   group(b('clipWall','Parede da presilha',1.6,3,.1),b('plate','Espessura da placa',1.8,4,.1)),
   hint('Meça a espessura máxima da borda da taça. Comece com abertura ligeiramente maior e reduza apenas após testar. Nunca force o vidro.'),
   hint('Imprima deitada, com o nome para cima, sem suportes. O relevo começa na espessura da placa; use uma troca de cor nessa altura. Retire a peça antes de lavar ou beber. Faça um protótipo e verifique o encaixe antes de imprimir o lote.')));
}

function glassBadge(h,s,art){
 const count=glassNames(s.text).length;
 return h('section',{className:'af-pencil-badge'},art.error?h('p',{className:'form-error',role:'alert'},art.error):
  h('div',null,h('span',null,'Marcadores na mesa'),h('strong',null,count===1?'1 nome':count+' nomes')));
}
function glassInfo(h,model){
 const p=model.parts[0],I=model.info,mm=v=>v.toFixed(1).replace('.',',');
 const item=(label,value)=>h('div',null,h('small',null,label),h('strong',null,value));
 return h('div',{className:'af-si-info af-mini-info',role:'status'},h('div',{className:'af-si-summary'},
  item('Marcadores',String(I.count)),item('Abertura da presilha',mm(I.gap)+' mm'),
  item('Mesa',mm(p.width)+' × '+mm(p.depth)+' mm'),item('Troca de cor',mm(p.plateZ)+' mm')),
  h('p',null,'Peças independentes no lote. Confira o encaixe em uma taça antes de imprimir em quantidade.'));
}
export function glassClient(){
 return 'const afGlass='+JSON.stringify(glass)+',glassNames='+glassNames.toString()+',afGlassArt='+glassArt.toString()+',afGlassFields='+glassFields.toString()+',afGlassBadge='+glassBadge.toString()+',afGlassInfo='+glassInfo.toString()+';\n';
}
