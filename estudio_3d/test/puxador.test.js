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
