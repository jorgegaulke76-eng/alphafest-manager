// Todos os comprimentos em mm. A arte fica na orientação da peça final.
// A prévia do silicone reproduz o molde virado para cima após a desmoldagem.
export const silicone={
 id:'forma-silicone',title:'Forma para silicone',
 description:'Crie a forma para imprimir e confira as cavidades do molde de silicone.',
 parts:[{id:'forma',name:'Forma'}],
 defaults:{mode:'caixa',form:'retangular',size:30,relief:6,rows:2,cols:2,gap:6,margin:6,
  wall:2,base:2.4,back:5,withBase:true,stroke:0,smoothing:.04,mirror:false}
};

export function heart(){
 const ring=Array.from({length:144},(_,i)=>{
  const a=i*Math.PI/72;
  const x=16*Math.sin(a)**3;
  const y=13*Math.cos(a)-5*Math.cos(2*a)-2*Math.cos(3*a)-Math.cos(4*a);
  return [.5+x/34,.45-y/34].map(v=>Math.round(v*100000)/100000);
 });
 return {name:'Coração',example:true,paths:[ring]};
}

// Executada no Web Worker com as mesmas primitivas do gerador de cortadores.
export function buildSilicone({CrossSection:C,Manifold:M},{settings:s,paths,example},part,area){
 const items=[];
 const own=object=>{items.push(object);return object};
 const fail=text=>{throw Error(text)};
 const bounds=shape=>{
  const {min,max}=shape.bounds();
  return {w:max[0]-min[0],d:max[1]-min[1],cx:(min[0]+max[0])/2,cy:(min[1]+max[1])/2};
 };
 const offset=(shape,n)=>own(shape.offset(n,'Round',2,80));
 const extrude=(shape,height,z=0)=>{
  const solid=own(shape.extrude(height));
  return z?own(solid.translate([0,0,z])):solid;
 };
 const union=solids=>own(M.union(solids));
 const solidPart=(solid,label,id)=>{
  const mesh=part(own(solid.simplify(.0005)),label,id,own);
  if(mesh.indices.length>3*120000)fail('A forma tem detalhes demais. Reduza as cópias ou aumente a simplificação da imagem.');
  // Confere os pontos na precisão de saída usada pelos formatos STL e 3MF.
  const {positions:v,indices:t}=mesh;
  for(let i=0;i<t.length;i+=3){
   const a=t[i]*3,b=t[i+1]*3,c=t[i+2]*3;
   const x=v[b]-v[a],y=v[b+1]-v[a+1],z=v[b+2]-v[a+2];
   const X=v[c]-v[a],Y=v[c+1]-v[a+1],Z=v[c+2]-v[a+2];
   if(!(Math.hypot(y*Z-z*Y,z*X-x*Z,x*Y-y*X)>0))
    fail('Há detalhes menores que a precisão do arquivo. Aumente a simplificação da arte ou o tamanho da forma.');
  }
  return mesh;
 };
 if(!s||!['caixa','positiva'].includes(s.mode)||!['retangular','circular'].includes(s.form)
    ||typeof s.withBase!=='boolean'||typeof s.mirror!=='boolean')fail('Restaure os ajustes da forma para silicone.');
 const box=s.mode==='caixa',bare=!box&&!s.withBase;
 for(const [name,min,max] of [
  ['size',8,180],['relief',.5,40],['smoothing',0,.5],['stroke',-1.5,2],
  ...(!bare?[['rows',1,6],['cols',1,6],['margin',2,30],['base',1.2,10]]:[]),
  ...(!bare&&s.cols*s.rows>1?[['gap',2,30]]:[]),
  ...(box?[['wall',1.2,6],['back',2,20]]:[])
 ])if(!Number.isFinite(s[name])||s[name]<min||s[name]>max)fail('Revise as medidas da forma antes de gerar.');
 const rows=bare?1:s.rows,cols=bare?1:s.cols,count=rows*cols;
 if(!Number.isInteger(rows)||!Number.isInteger(cols))fail('Use números inteiros nas linhas e colunas.');
 if(!Array.isArray(paths)||!paths.length)fail('Envie uma arte com áreas preenchidas.');
 try{
  const rings=paths.map(path=>{
   const points=path.map(([x,y])=>[x-.5,.5-y]);
   return example&&area(points)<0?points.reverse():points;
  });
  let art=own(new C(rings,example?'NonZero':'EvenOdd'));
  if(art.isEmpty()||art.area()<=0)fail('Não há área suficiente na imagem. Ajuste o contraste ou use outra arte.');
  if(s.mirror)art=own(art.mirror([1,0]));
  function normalize(shape){
   const {w,d,cx,cy}=bounds(shape);
   if(!Number.isFinite(w+d)||Math.min(w,d)<=0)fail('Use uma arte com largura e altura.');
   return own(own(shape.translate([-cx,-cy])).scale(s.size/Math.max(w,d)));
  }
  art=normalize(art);
  if(s.stroke)art=offset(art,s.stroke);
  art=own(art.simplify(Math.max(.006,s.smoothing)));
  if(art.isEmpty()||art.area()<.025)fail('O desenho desapareceu. Reduza a simplificação ou engrosse o traço.');
  art=normalize(art);
  const polygons=art.toPolygons(),{w,d}=bounds(art);
  if(polygons.reduce((n,ring)=>n+ring.length,0)*count>23000)
   fail('Há detalhes demais para essa quantidade. Reduza as cópias ou simplifique o desenho.');
  const warnings=[];
  if(bare){
   if(polygons.filter(p=>area(p)>0).length!==1)fail('A arte tem partes separadas. Ative a base para unir todos os detalhes.');
   return {parts:[solidPart(extrude(art,s.relief),'Matriz positiva','matriz')],warnings,info:{count:1}};
  }
  const gap=count===1?0:s.gap;
  const width=w*cols+gap*(cols-1),depth=d*rows+gap*(rows-1);
  const repeats=[];
  let maxRadius=0;
  for(let y=0;y<rows;y++)for(let x=0;x<cols;x++){
   const dx=(x-(cols-1)/2)*(w+gap),dy=(y-(rows-1)/2)*(d+gap);
   for(const ring of polygons)repeats.push(ring.map(([px,py])=>{
    const point=[px+dx,py+dy];
    maxRadius=Math.max(maxRadius,Math.hypot(...point));
    return point;
   }));
  }
  // O espaço é medido entre as caixas delimitadoras, depois do ajuste do traço.
  const layout=own(new C(repeats,'NonZero'));
  const profile=margin=>s.form==='circular'?own(C.circle(maxRadius+margin,160)):
    offset(own(C.square([width,depth],true)),margin);
  const inner=profile(s.margin),outer=box?profile(s.margin+s.wall):inner;
  const dims=bounds(outer);
  if(Math.max(dims.w,dims.d)>300.001)fail('A forma passa de 300 mm. Reduza o tamanho ou a quantidade de cópias.');
  if(Math.max(dims.w,dims.d)>220.001)warnings.push('A peça passa de 220 mm. Confira a área útil da sua impressora.');
  const positive=extrude(layout,s.relief+.02,s.base-.02);
  if(!box){
   const master=solidPart(union([extrude(inner,s.base),positive]),'Matriz positiva','matriz');
   master.layerZ=s.base+s.relief;
   return {parts:[master],warnings,info:{count}};
  }
  const freeboard=1.5,fill=s.relief+s.back;
  // Uma única extrusão externa evita faces coincidentes na junção entre parede e piso.
  const block=extrude(outer,s.base+fill+freeboard);
  const openTray=own(block.subtract(extrude(inner,fill+freeboard+.02,s.base)));
  const tray=solidPart(union([openTray,positive]),'Forma','forma');
  // Virar a peça em torno do eixo Y inverte a leitura do texto no molde curado.
  const castBlank=extrude(inner,fill);
  const cavities=extrude(own(layout.mirror([1,0])),s.relief+.02,s.back);
  const cast=own(castBlank.subtract(cavities));
  const ml=cast.volume()/1000;
  if(!Number.isFinite(ml)||ml<=0)fail('Não foi possível calcular a capacidade desta forma.');
  const cured=solidPart(cast,'Silicone','silicone');
  tray.layerZ=s.base+s.relief;
  cured.layerZ=s.back;
  return {parts:[tray],cured:[cured],warnings,info:{count,ml,fill,freeboard}};
 }finally{for(let i=items.length-1;i>=0;i--)items[i].delete()}
}

// São passados os componentes e atualizadores do editor, sem outro estado de projeto.
function siliconeFields(h,tab,s,b,change,Select,Toggle){
 if(tab==='imagem')return null;
 const box=s.mode==='caixa',bare=!box&&!s.withBase;
 const grid=(...items)=>h('div',{className:'field-grid'},...items);
 const hint=text=>h('p',{className:'field-hint'},text);
 const mode=(value,label)=>h('button',{type:'button','aria-pressed':s.mode===value,
  onClick:()=>change('mode')(value)},label);
 const qty=(key,label)=>h('div',{className:'af-qty'},h('span',null,label),
  h('div',null,h('button',{type:'button',disabled:s[key]<=1,'aria-label':'Diminuir '+label.toLowerCase(),
   onClick:()=>change(key)(s[key]-1)},'−'),h('output',{'aria-label':label},s[key]),
  h('button',{type:'button',disabled:s[key]>=6,'aria-label':'Aumentar '+label.toLowerCase(),
   onClick:()=>change(key)(s[key]+1)},'+')));
 const section=(name,...children)=>h('div',{className:'fields af-si-fields','data-section':name,hidden:tab!==name},...children);
 return h('div',null,
  section('medidas',
   h('div',{className:'af-si-options',role:'group','aria-label':'Tipo de impressão'},
    mode('caixa','Forma com paredes'),mode('positiva','Matriz positiva')),
   hint(box?'O relevo no fundo cria cavidades no silicone.':'Imprima o relevo sem paredes e use uma caixa própria para despejar o silicone.'),
   !box&&h(Toggle,{label:'Incluir base plana',enabled:s.withBase,onChange:change('withBase')}),
   grid(b('size','Tamanho da arte',8,180,.5),b('relief','Altura do relevo',.5,40,.1)),
   bare?hint('Uma peça sem base precisa ter todos os traços unidos.'):
    h('div',{className:'af-si-grid'},
     grid(qty('rows','Linhas'),qty('cols','Colunas')),
     s.rows*s.cols>1&&b('gap','Espaço entre cópias',2,30,.5)),
   h('details',{className:'af-assembly'},h('summary',null,'Como preparar o molde'),
    h('ol',null,
     h('li',null,'O tamanho corresponde ao maior lado de cada desenho. Ajuste a base na aba Estrutura.'),
     h('li',null,'Confira a orientação das letras e gere novamente após os ajustes. Imprima com o relevo para cima.'),
     h('li',null,box?'Teste a vedação e a compatibilidade do material. Despeje o silicone até 1,5 mm abaixo da borda.':'Fixe a matriz no fundo de uma caixa estanque. Teste a compatibilidade do silicone com a peça impressa.'),
     h('li',null,'Respeite a dosagem e o tempo de cura do fabricante. Para uso culinário, escolha materiais e processos adequados ao contato com alimentos.')))),
  section('peca',bare?hint('A matriz sem base segue o contorno da arte. Para montar várias cópias, ative a base plana na aba Essencial.'):
   h('div',{className:'af-si-grid'},
    h(Select,{label:'Formato da base',value:s.form,options:[['retangular','Retangular'],['circular','Redonda']],onChange:change('form')}),
    grid(b('margin','Margem lateral',2,30,.5),b('base','Base impressa',1.2,10,.1)),
    box&&grid(b('wall','Parede',1.2,6,.1),b('back','Fundo de silicone',2,20,.5)),
    hint(box?'O fundo de silicone é a camada que fica acima do relevo durante o preenchimento. A forma tem mais 1,5 mm de borda livre.':'A margem envolve os desenhos e a base impressa une os detalhes da arte.'))));
}

function siliconeInfo(h,result,showCast){
 const {info,parts}=result;
 if(!info)return null;
 const fmt=n=>n.toLocaleString('pt-BR',{maximumFractionDigits:1});
 const shape=parts[0];
 const stats=(label,detail)=>h('div',null,h('small',null,label),h('strong',null,detail));
 return h('div',{className:'af-si-info',role:'status'},
  h('div',{className:'af-si-summary'},
   stats('Peça impressa',[shape.width,shape.depth,shape.height].map(fmt).join(' × ')+' mm'),
   stats('Cópias',info.count),
   info.ml!=null&&stats('Silicone estimado',info.ml<.1?'< 0,1 mL':'≈ '+fmt(info.ml)+' mL')),
  info.ml!=null&&h('p',null,showCast?'Simulação do silicone desenformado. O download contém a forma para imprimir.':
   'Preencha até '+fmt(info.fill)+' mm do fundo. Deixe '+fmt(info.freeboard)+' mm livres até a borda.'));
}

const css=`
.af-si-options{display:grid;grid-template-columns:1.15fr 1fr;border-radius:10px;background:#eaf4ff;padding:3px;gap:3px}
.af-si-options button{padding:9px 3px;border:1px solid transparent;background:transparent;color:#285d89;font:inherit;font-size:12px;font-weight:700;line-height:1.35;border-radius:8px;cursor:pointer}
.af-si-options button[aria-pressed=true]{background:white;color:#005ba8;border-color:#c6e2fc;box-shadow:0 1px 4px #003d7821}
.af-si-grid{display:grid;gap:12px}
.af-si-fields .field-hint{line-height:1.5;color:#405e79}
.af-qty{display:grid;gap:5px;font-size:12px;font-weight:700;color:#214d71}
.af-qty>div{display:flex;align-items:center;justify-content:space-between;border:1px solid #cfe3f7;border-radius:9px;overflow:hidden}
.af-qty button{padding:0;min-width:33px;height:34px;line-height:1;border:0;color:#0069bd;font-size:19px;background:#f3f9ff;cursor:pointer}
.af-qty button:disabled{opacity:.35;cursor:default}
.af-qty output{font-size:14px;font-weight:750}
.af-qty button:focus-visible,.af-si-options button:focus-visible{outline:2px solid #0070c8;outline-offset:-2px}
.af-si-summary{display:flex;gap:10px 22px;flex-wrap:wrap;justify-content:space-between;align-items:start}
.af-si-summary small,.af-si-summary strong{display:block}
.af-si-summary small{color:#49667d;font-size:12px}
.af-si-summary strong{color:#005fae;font-size:16px;margin-top:2px;font-variant-numeric:tabular-nums}
.af-si-info{padding:13px 16px;background:#f5fbff;border-top:1px solid #daeafa}
.af-si-info p{margin:6px 0 0;color:#365971;line-height:1.4;font-size:12px}
@media(max-width:480px){.af-si-summary strong{font-size:14px}.af-si-summary{gap:7px 12px}.af-si-info{padding:12px}.af-si-summary>div:first-child{flex:1 0 100%}}
`;

// O destaque é aplicado só na visualização, sem mudar a malha a imprimir.
function shade(mesh,k){
 const {positions,indices,layerZ}=mesh;
 for(let i=k;i<k+3;i++)if(Math.abs(positions[3*indices[i]+2]-layerZ)>.001)return 1;
 return mesh.id==='silicone' ? .54 : 1.85;
}

export const siliconeCSS=css;
export function siliconeClient(){
 return 'const afSilicone='+JSON.stringify(silicone)+',afHeart='+heart.toString()+
  ',afShade='+shade.toString()+',afSiliconeFields='+siliconeFields.toString()+',afSiliconeInfo='+siliconeInfo.toString()+';\n';
}
