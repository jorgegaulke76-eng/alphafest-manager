import assert from 'node:assert/strict';
import test from 'node:test';
import Module from 'manifold-3d';
import { binarySTL, createCutterKit } from '../web/src/mesh.js';
import { exampleArt } from '../web/src/art.js';
import { defaultGenerator } from '../web/src/generators.js';

const engine=await Module();
engine.setup();
const previous={...defaultGenerator.defaults};
delete previous.pullHandle;
const build=(settings)=>createCutterKit(engine,{settings,paths:exampleArt.paths,example:true}).parts;
const near=(actual,expected,tolerance=0.001)=>{
  assert(Math.abs(actual-expected)<tolerance,`Esperado ${expected}, recebido ${actual}`);
};

test('o puxador avulso é opcional e preserva as outras duas malhas',()=>{
  const baseline=build(previous);
  const kit=build({...defaultGenerator.defaults,pullHandle:true});
  assert.deepEqual(baseline.map(part=>part.id),['cortador','carimbo']);
  assert.deepEqual(kit.map(part=>part.id),['cortador','carimbo','puxador']);
  assert.deepEqual(kit.slice(0,2),baseline);

  const puller=kit[2];
  for(const [actual,expected] of [[puller.width,12],[puller.depth,12],[puller.height,8]]){
    assert(Math.abs(actual-expected)<0.001);
  }
  const bottom=puller.positions.filter((z,index)=>index%3===2 && Math.abs(z)<0.001);
  assert(bottom.length>=36,'a peça precisa ter base plana');

  const stl=binarySTL(puller);
  const data=new DataView(stl.buffer);
  assert.equal(data.getUint32(80,true),puller.indices.length/3);
  assert.equal(stl.length,84+50*puller.indices.length/3);
  const edges=new Map();
  for(let i=0;i<puller.indices.length;i+=3){
    const triangle=puller.indices.subarray(i,i+3);
    for(let j=0;j<3;j++){
      const a=triangle[j], b=triangle[(j+1)%3];
      const key=a<b?`${a}:${b}`:`${b}:${a}`;
      edges.set(key,(edges.get(key)||0)+1);
    }
  }
  assert([...edges.values()].every(count=>count===2),'cada aresta deve pertencer a duas faces');
});

test('o puxador aceita diâmetro e altura independentes',()=>{
  const puller=build({...previous,pullHandle:true,pullHandleDiameter:16.4,pullHandleHeight:10.3}).at(-1);
  assert.equal(puller.id,'puxador');
  near(puller.width,16.4);
  near(puller.depth,16.4);
  near(puller.height,10.3);
});

test('a gravação no verso preserva a lâmina e a estampa do conjunto retangular',()=>{
  const settings={...previous,form:'retangulo',rectWidth:84,rectHeight:44};
  const plain=build(settings);
  const engraved=build({...settings,brandCutter:true,brandStamp:true});
  for (const [index,workingSlice] of [settings.wallHeight-0.2,settings.stampBase+settings.relief/2].entries()) {
    const before=plain[index], after=engraved[index];
    assert(after.engravingDepth>0);
    for(const axis of ['width','depth','height']) near(after[axis],before[axis]);
    const solids=[before,after].map(part=>new engine.Manifold(new engine.Mesh({
      numProp:3,vertProperties:part.positions,triVerts:part.indices
    })));
    try {
      const slices=[0.15,workingSlice].map(z=>solids.map(solid=>solid.slice(z)));
      try {
        assert(slices[0][0].area()-slices[0][1].area()>1,'a escrita deve ficar rebaixada no verso');
        near(slices[1][0].area(),slices[1][1].area(),0.01);
        if (index===0) {
          const [,opening]=slices[1][1].toPolygons();
          const spans=[0,1].map(i=>Math.max(...opening.map(p=>p[i]))-Math.min(...opening.map(p=>p[i])));
          near(spans[0],84);
          near(spans[1],44);
        }
      } finally {
        slices.flat().forEach(slice=>slice.delete());
      }
    } finally {
      solids.forEach(solid=>solid.delete());
    }
  }
});
