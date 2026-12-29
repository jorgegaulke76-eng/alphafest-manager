import assert from 'node:assert/strict';
import test from 'node:test';
import {novosProducts,novosClient,novosModelCode,pixPayload,qrMatrix,
 parseGrid,sampleGrid,encodeGrid,lithophaneMesh} from '../novos.mjs';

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
