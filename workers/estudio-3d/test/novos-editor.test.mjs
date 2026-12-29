import assert from 'node:assert/strict';
import test from 'node:test';
import {novosClient,novosModelCode,novosProducts} from '../novos.mjs';
import {studioModelWorker} from '../ejetor.mjs';

// Regressões do teste ao vivo de 2026-12-29 (6 ferramentas novas):
// 1. Topo de bolo, litofania e chaveiro com logo desmontavam o editor inteiro
//    (tela em branco): a pintura da prévia (afPaintMini) recebia
//    plateRGB/reliefRGB undefined, porque a colorização dos demais módulos
//    em produção não conhecia as peças novas. afNovosColor coloriza sem
//    depender deles.
// 2. Cortador de letras e suporte de celular falhavam com "peças soltas":
//    o wt() do editor exige um único sólido por parte, mas cada letra é um
//    corpo separado. afNovosPartMesh aceita vários sólidos.
// 3. O botão de exemplo da placa Pix não preenchia os campos.

function loadClient(){
 const afNameArt=s=>({name:s.text,example:false,paths:[[[0,0],[1,0],[1,1],[0,1]]]});
 const afFontPicker=()=>null,afLetterPicker=()=>null,afLetterSpacing=()=>null,afMiniFields=()=>null;
 const code=novosClient()+'return {afNovosColor,afNovosUpdate,afNovosFields,afNovosArt,afNovosDefs};';
 return new Function('afNameArt','afFontPicker','afLetterPicker','afLetterSpacing','afMiniFields',code)
  (afNameArt,afFontPicker,afLetterPicker,afLetterSpacing,afMiniFields);
}

test('afNovosColor preenche plateRGB/reliefRGB/accent de todas as peças novas',()=>{
 const {afNovosColor}=loadClient();
 const ids=['topo','letras','placa-qr','litofania','moldura','chaveiro-logo','suporte','suporte-nome'];
 for(const id of ids){
  const result={parts:[{id,plateZ:3,positions:new Float32Array(9),indices:new Uint32Array([0,1,2])}]};
  const colored=afNovosColor(result,{plateColor:'#1556b8',reliefColor:'#ffdf61',baseColor:'#ff9a24'});
  const [part]=colored.parts;
  assert.equal(part.plateRGB.length,3,id);
  assert.equal(part.reliefRGB.length,3,id);
  assert.equal(part.accent.length,3,id);
  assert.ok(part.plateRGB.every(Number.isFinite),id);
  // A pintura da prévia faz buffer.set(rgb,...): não pode lançar.
  const buffer=new Float32Array(9);
  buffer.set(part.reliefRGB,0);buffer.set(part.plateRGB,3);
 }
 // Peças de outras ferramentas passam intactas.
 const other={parts:[{id:'miniatura'}]};
 assert.equal(afNovosColor(other,{}),other);
});

test('afNovosUpdate regenera a arte das ferramentas de texto',()=>{
 const {afNovosUpdate}=loadClient();
 const fallback=(model,update)=>({...model,settings:update(model.settings)});
 const model={generator:'topo-bolo',settings:{text:'Sofia',age:'5 anos',font:'Fredoka'},art:{name:'Sofia'}};
 const changed=afNovosUpdate(model,s=>({...s,text:'Maria'}),fallback);
 assert.equal(changed.settings.text,'Maria');
 assert.match(changed.art.name,/Maria/);
 const same=afNovosUpdate(model,s=>({...s,width:130}),fallback);
 assert.equal(same.art,model.art);
 const other=afNovosUpdate({generator:'litofania',settings:{},art:null},s=>s,fallback);
 assert.equal(other.generator,'litofania');
});

test('campos da placa Pix têm botão de exemplo que preenche a chave',()=>{
 const {afNovosFields}=loadClient();
 const h=(type,props,...children)=>({type,props,children});
 const changes={};
 const change=key=>value=>{changes[key]=value};
 const b=()=>null,Select=()=>null,Toggle=()=>null;
 const settings={...novosProducts[2].defaults};
 const tree=afNovosFields(h,'medidas',settings,b,change,Select,Toggle,'placa-qr-pix');
 const find=(node)=>{
  if(!node||typeof node!=='object')return null;
  if(node.type==='button'&&node.children?.includes('Usar exemplo'))return node;
  for(const child of node.children||[]){const found=find(child);if(found)return found}
  return null;
 };
 const button=find(tree);
 assert.ok(button,'botão Usar exemplo presente');
 button.props.onClick();
 assert.match(changes.pixKey,/@/);
 assert.ok(changes.receiver&&changes.city);
});

test('afNovosPartMesh aceita vários sólidos e gera malha não vazia',()=>{
 const code=novosModelCode()+'return afNovosPartMesh;';
 const afNovosPartMesh=new Function(code)();
 // Dois tetraedros separados (como duas letras do cortador).
 const vertProperties=new Float32Array([
  0,0,0, 10,0,0, 0,10,0, 0,0,10,
  20,0,0, 30,0,0, 20,10,0, 20,0,10]);
 const fake={
  isEmpty:()=>false,status:()=>'NoError',
  getMesh:()=>({vertProperties,numProp:3,triVerts:new Uint32Array([0,1,2,0,1,3,4,5,6,4,5,7])}),
  boundingBox:()=>({min:[0,0,0],max:[30,10,10]})};
 const mesh=afNovosPartMesh(fake,'Cortadores','letras',x=>x);
 assert.equal(mesh.positions.length,24);
 assert.equal(mesh.indices.length,12);
 assert.equal(mesh.width,30);
 assert.throws(()=>afNovosPartMesh({...fake,isEmpty:()=>true},'X','letras',x=>x),/não pôde ser fechada/);
});

test('Worker de modelos usa afNovosPartMesh nas seis ferramentas',()=>{
 const asset='An={"cortador-carimbo":Fn};function wt(){};const qr=W=>W.reduce((a,b)=>a+b,0);';
 const bundle=studioModelWorker(asset);
 assert.ok(bundle);
 for(const fn of ['afBuildCakeTopper','afBuildLetterCutter','afBuildPixPlate',
   'afBuildLithophane','afBuildLogoKeychain','afBuildPhoneStand'])
  assert.ok(bundle.includes(fn+'(lib,args,afNovosPartMesh)'),fn);
 assert.ok(bundle.includes('afNovosPartMesh=function afNovosPartMesh'));
});

test('código injetado só referencia identificadores conhecidos do editor',()=>{
 const known=new Set(['afNameArt','afFontPicker','afLetterPicker','afLetterSpacing','afMiniFields']);
 const declared=new Set();
 for(const match of novosClient().matchAll(/(?:const\s+|,)(af[A-Za-z]+)=/g))declared.add(match[1]);
 const referenced=new Set();
 for(const match of novosClient().matchAll(/\b(af[A-Z][A-Za-z]*)\b/g))referenced.add(match[1]);
 for(const name of referenced)
  assert.ok(declared.has(name)||known.has(name),'identificador sem definição: '+name);
});

test('exemplo da placa Pix preenche logo, empresa e símbolo',()=>{
 const {afNovosFields}=loadClient();
 const h=(type,props,...children)=>({type,props,children});
 const changes={};
 const change=key=>value=>{changes[key]=value};
 const b=()=>null,Select=()=>null,Toggle=()=>null;
 const settings={...novosProducts[2].defaults};
 const tree=afNovosFields(h,'medidas',settings,b,change,Select,Toggle,'placa-qr-pix');
 const find=(node,predicate)=>{
  if(!node||typeof node!=='object')return null;
  if(predicate(node))return node;
  for(const child of node.children||[]){const found=find(child,predicate);if(found)return found}
  return null;
 };
 find(tree,node=>node.type==='button'&&node.children?.includes('Usar exemplo')).props.onClick();
 assert.equal(changes.company,'AlphaFest');
 assert.equal(changes.pixSymbol,true);
 assert.ok(JSON.parse(changes.logoPaths).length>=2,'logo de exemplo em contornos');
 // Campo de upload da logo presente nos campos da placa.
 const upload=find(tree,node=>node.type==='input'&&node.props?.type==='file');
 assert.ok(upload,'upload da logo presente');
});

test('arte da placa compõe empresa no topo e texto embaixo; empresa regenera',()=>{
 const {afNovosArt,afNovosUpdate}=loadClient();
 // afNameArt de mentira devolve um quadrado 0..1 para qualquer texto.
 const art=afNovosArt({text:'Pague com Pix',company:'AlphaFest'},'placa-qr-pix');
 assert.ok(art.paths.some(line=>line[0][1]<.5),'empresa na metade de cima');
 assert.ok(art.paths.some(line=>line[0][1]>=.5),'texto na metade de baixo');
 const onlyLabel=afNovosArt({text:'Pague com Pix',company:''},'placa-qr-pix');
 assert.equal(onlyLabel.paths.length,1,'só texto mantém a arte antiga');
 const fallback=(model,update)=>({...model,settings:update(model.settings)});
 const model={generator:'placa-qr-pix',
  settings:{text:'Pague com Pix',company:'',font:'Fredoka'},art:onlyLabel};
 const changed=afNovosUpdate(model,s=>({...s,company:'AlphaFest'}),fallback);
 assert.ok(changed.art.paths.length>1,'mudar a empresa regenera a arte');
 const logoOnly=afNovosUpdate(model,s=>({...s,logoPaths:'[[[0,0],[1,0],[1,1]]]'}),fallback);
 assert.equal(logoOnly.art,model.art,'logo não mexe na arte de texto');
});

test('colorização da placa Pix no padrão do modelo: placa preta, relevo branco',()=>{
 const {afNovosColor}=loadClient();
 const defaults=novosProducts[2].defaults;
 assert.equal(defaults.plateColor,'#000000');
 assert.equal(defaults.reliefColor,'#ffffff');
 assert.equal(defaults.pixSymbol,true);
 // Duas entradas da mesma peça (placa+moldura+relevos e módulos do QR),
 // vários sólidos: todas colorizadas sem depender dos demais módulos.
 const result={parts:[{id:'placa-qr',plateZ:3},{id:'placa-qr',plateZ:3}]};
 const colored=afNovosColor(result,defaults);
 for(const part of colored.parts){
  assert.deepEqual(part.plateRGB,[0,0,0]);
  assert.deepEqual(part.reliefRGB,[1,1,1]);
  assert.deepEqual(part.accent,[255,255,255]);
  assert.equal(part.inks.split,3);
 }
});
