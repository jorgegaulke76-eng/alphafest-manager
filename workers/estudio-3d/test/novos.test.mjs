import assert from 'node:assert/strict';
import test from 'node:test';
import {novosProducts,novosClient,novosModelCode,pixPayload,qrMatrix,
 parseGrid,sampleGrid,encodeGrid,lithophaneMesh,pixPlateLayout,pixSymbolPaths,
 parseLogoPaths,traceLogo} from '../novos.mjs';

test('seis novos geradores com ids únicos e padrões completos',()=>{
 assert.equal(novosProducts.length,6);
 assert.equal(new Set(novosProducts.map(p=>p.id)).size,6);
 for(const product of novosProducts){
  assert.ok(product.title&&product.description&&product.parts.length);
  assert.ok(product.defaults.plateColor&&product.defaults.reliefColor);
 }
});

test('payload Pix com chave, valor e CRC',()=>{
 const payload=pixPayload({pixKey:'loja@alphafest.com.br',receiver:'AlphaFest Itatiba',
  city:'Itatiba',amount:'49,90'});
 assert.ok(payload.startsWith('000201'));
 assert.ok(payload.includes('br.gov.bcb.pix'));
 assert.ok(payload.includes('540549.90'));
 assert.match(payload,/6304[0-9A-F]{4}$/);
 assert.equal(pixPayload({pixKey:'000201copiaecola'}),'000201copiaecola');
 assert.throws(()=>pixPayload({pixKey:'',receiver:'Loja',city:'Itatiba'}),/chave Pix/);
 assert.throws(()=>pixPayload({pixKey:'a@b.com',receiver:'',city:''}),/recebedor/);
});

test('QR Code em versões crescentes e limite seguro',()=>{
 for(const [length,version] of [[5,1],[40,3],[110,7],[200,10],[280,12]]){
  const qr=qrMatrix('x'.repeat(length));
  assert.equal(qr.version,version);
  assert.equal(qr.size,version*4+17);
  assert.equal(qr.modules.length,qr.size*qr.size);
  // Padrões de localização nos três cantos.
  assert.equal(qr.modules[0],1);
  assert.equal(qr.modules[qr.size-1],1);
  assert.equal(qr.modules[(qr.size-1)*qr.size],1);
 }
 assert.throws(()=>qrMatrix('x'.repeat(400)),/longo demais/);
});

test('grade da litofania ida e volta e malha com moldura',()=>{
 const grid=parseGrid(sampleGrid());
 assert.equal(grid.values.length,grid.width*grid.height);
 const roundTrip=parseGrid(encodeGrid(8,8,new Uint8Array(64).fill(128)));
 assert.equal(roundTrip.values[0],128);
 assert.throws(()=>parseGrid('invalido'),/foto/);
 const framed=lithophaneMesh({grid:'',width:110,base:1,depth:2.6,contrast:1.1,
  invert:false,frame:true,frameWidth:6});
 assert.equal(framed.parts.length,2);
 assert.ok(framed.parts[0].indices.length>10000);
 assert.ok(framed.parts[0].height>3);
 const plain=lithophaneMesh({grid:sampleGrid(),width:80,base:1,depth:2,contrast:1,
  invert:true,frame:false,frameWidth:6});
 assert.equal(plain.parts.length,1);
});

test('código do editor e do Worker de modelos contém os seis geradores',()=>{
 const client=novosClient(),model=novosModelCode();
 for(const id of ['topo-bolo','cortador-letras','placa-qr-pix','litofania','chaveiro-logo','suporte-celular'])
  assert.ok(client.includes(id),id);
 for(const builder of ['afBuildCakeTopper','afBuildLetterCutter','afBuildPixPlate',
  'afBuildLithophane','afBuildLogoKeychain','afBuildPhoneStand'])
  assert.ok(model.includes(builder),builder);
});

// Melhoria pedida em 2026-12-29 seguindo o modelo de referência do Jorge
// (placa vertical preta, moldura e relevo branco): logo e nome da empresa no
// topo, QR Code no meio e símbolo do Pix com texto embaixo.
const placaBase={...novosProducts[2].defaults,pixKey:'loja@alphafest.com.br',
 receiver:'AlphaFest Itatiba',city:'Itatiba'};

test('layout da placa Pix: faixas sem invadir o QR Code nem a zona de silêncio',()=>{
 const full=pixPlateLayout({...placaBase,company:'AlphaFest',
  logoPaths:'[[[0,0],[1,0],[1,1]]]',logoSize:20});
 assert.ok(full.logo&&full.company&&full.label&&full.symbol);
 // Proporção vertical próxima da do modelo (98 × 141 mm).
 assert.ok(full.width/full.totalH>.6&&full.width/full.totalH<.75);
 const qrTop=full.qr.top,qrBottom=full.qr.bottom;
 assert.ok(full.logo.cy-full.logo.h/2>=qrTop,'logo acima do QR');
 assert.ok(full.company.cy-full.company.h/2>=qrTop,'empresa acima do QR');
 assert.ok(full.label.cy+full.label.h/2<=qrBottom,'texto abaixo do QR');
 assert.ok(full.symbol.cy+full.symbol.size/2<=qrBottom,'símbolo abaixo do QR');
 // Margem lateral: moldura fora da zona de silêncio de 4 módulos.
 const qr=qrMatrix(pixPayload(placaBase)),module=full.qrSize/(qr.size+8);
 const moduleEdge=full.qrSize/2-4*module,frameEdge=full.width/2-full.borderInset-full.borderWidth;
 assert.ok(frameEdge-moduleEdge>=4*module,'moldura fora da zona de silêncio');
 // Sem logo/empresa/texto/símbolo, a placa volta a ser só o QR Code.
 const plain=pixPlateLayout({...placaBase,text:'',pixSymbol:false});
 assert.equal(plain.header,0);assert.equal(plain.footer,0);
 assert.equal(plain.logo,null);assert.equal(plain.symbol,null);
 // Símbolo desligável e tamanho da logo limitado.
 assert.equal(pixPlateLayout({...placaBase,pixSymbol:false}).symbol,null);
 assert.equal(pixPlateLayout({...placaBase,logoPaths:'[[[0,0],[1,0],[1,1]]]',logoSize:99}).logo.h,34);
});

test('símbolo do Pix vetorial: quatro pétalas dentro do losango',()=>{
 const paths=pixSymbolPaths();
 assert.equal(paths.length,4);
 for(const line of paths){
  assert.ok(line.length>=12);
  for(const [x,y] of line)assert.ok(Math.abs(x)<=.5&&Math.abs(y)<=.5);
 }
 const centers=paths.map(line=>[line.reduce((n,p)=>n+p[0],0)/line.length,
  line.reduce((n,p)=>n+p[1],0)/line.length]);
 assert.ok(centers.some(([x,y])=>Math.abs(x)<.05&&y<-.2),'pétala de cima');
 assert.ok(centers.some(([x,y])=>x>.2&&Math.abs(y)<.05),'pétala da direita');
 assert.ok(centers.some(([x,y])=>Math.abs(x)<.05&&y>.2),'pétala de baixo');
 assert.ok(centers.some(([x,y])=>x<-.2&&Math.abs(y)<.05),'pétala da esquerda');
});

test('traçado local da logo e leitura dos contornos salvos',()=>{
 const make=(w,h,pixel)=>{
  const data=new Uint8ClampedArray(w*h*4);
  for(let y=0;y<h;y++)for(let x=0;x<w;x++)data.set(pixel(x,y),(y*w+x)*4);
  return data;
 };
 // Logo escura sobre fundo branco: anel quadrado vira dois contornos.
 const ring=traceLogo(make(60,40,(x,y)=>{
  const inside=x>=10&&x<50&&y>=5&&y<35,hole=x>=20&&x<40&&y>=13&&y<27;
  const v=inside&&!hole?20:245;return [v,v,v,255];
 }),60,40);
 assert.equal(ring.length,2);
 for(const line of ring)for(const [x,y] of line)
  assert.ok(x>=0&&x<=1&&y>=0&&y<=40/60+.01);
 // Logo clara sobre fundo transparente: vale a transparência.
 const alpha=traceLogo(make(40,40,(x,y)=>
  x>=8&&x<32&&y>=8&&y<32?[255,255,255,255]:[0,0,0,0]),40,40);
 assert.equal(alpha.length,1);
 assert.throws(()=>traceLogo(make(20,20,()=>[255,255,255,255]),20,20),/logo/);
 assert.equal(parseLogoPaths(''),null);
 assert.deepEqual(parseLogoPaths(JSON.stringify(ring)),ring);
 assert.throws(()=>parseLogoPaths('quebrado'),/logo/);
 assert.throws(()=>parseLogoPaths('[[[0,0]]]'),/logo/);
});

test('QR Code da placa continua íntegro com logo, empresa e símbolo',()=>{
 // A matriz gerada a partir do payload é a que o construtor desenha em
 // caixas na faixa do meio; padrões de localização e formato conferem a
 // decodificabilidade estrutural (leitura real é testada no navegador).
 const payload=pixPayload(placaBase),qr=qrMatrix(payload);
 assert.ok(payload.includes('loja@alphafest.com.br'));
 for(const [x,y] of [[0,0],[qr.size-1,0],[0,qr.size-1],[3,3],[qr.size-4,3],[3,qr.size-4]])
  assert.equal(qr.modules[y*qr.size+x],1,'localizador '+x+','+y);
 const model=novosModelCode();
 for(const fn of ['afPixLayout','afPixSymbol','afLogoPaths'])
  assert.ok(model.includes(fn),fn);
 assert.ok(novosClient().includes('afTraceLogo'));
});
