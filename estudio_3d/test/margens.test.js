import assert from 'node:assert/strict';
import test from 'node:test';
import Module from 'manifold-3d';
import { exampleArt } from '../web/src/art.js';
import { defaultGenerator } from '../web/src/generators.js';
import { createCutterKit } from '../web/src/mesh.js';

const engine=await Module();
engine.setup();
const settings={...defaultGenerator.defaults,form:'retangulo',rectWidth:80,rectHeight:50};
const build=(changes)=>createCutterKit(engine,{
  settings:{...settings,...changes},paths:exampleArt.paths,example:true
}).parts;
const near=(actual,expected)=>assert(Math.abs(actual-expected)<0.01,`Esperado ${expected}, recebido ${actual}`);

function measureSlice(part,z,measure) {
  const solid=new engine.Manifold(new engine.Mesh({numProp:3,vertProperties:part.positions,triVerts:part.indices}));
  const slice=solid.slice(z);
  try { return measure(slice); }
  finally { slice.delete(); solid.delete(); }
}

test('a aba externa e a margem do desenho são medidas independentes',()=>{
  const [noFlange,stamp]=build({grip:0,inset:3});
  const [wideFlange,sameStamp]=build({grip:6,inset:3});
  const [sameCutter,wideMargin]=build({grip:6,inset:9});
  near(wideFlange.width-noFlange.width,12);
  near(wideFlange.depth-noFlange.depth,12);
  const area=(slice)=>slice.area();
  near(measureSlice(wideFlange,5,area),measureSlice(noFlange,5,area));
  assert.deepEqual(stamp,sameStamp);
  assert.deepEqual(wideFlange,sameCutter);
  near(stamp.depth,wideMargin.depth);
  const reliefHeight=settings.stampBase+settings.relief/2;
  assert(measureSlice(stamp,reliefHeight,area)>measureSlice(wideMargin,reliefHeight,area));
});

test('a borda opcional acompanha o tipo de estampa dentro da base',()=>{
  const sideY=settings.rectHeight/2-settings.clearance-0.9;
  const square=engine.CrossSection.square([1,0.2],true);
  const sample=square.translate([0,sideY]);
  const areaAtBorder=(slice)=>{
    const band=slice.intersect(sample);
    try { return band.area(); }
    finally { band.delete(); }
  };
  const reliefHeight=settings.stampBase+settings.relief/2;
  try {
    for(const recessed of [false,true]) {
      const [cutter,stamp]=build({recessed});
      const [sameCutter,bordered]=build({recessed,stampBorder:true});
      assert.deepEqual(cutter,sameCutter);
      near(stamp.width,bordered.width);
      near(stamp.depth,bordered.depth);
      near(measureSlice(stamp,reliefHeight,areaAtBorder),recessed?0.2:0);
      near(measureSlice(bordered,reliefHeight,areaAtBorder),recessed?0:0.2);
    }
  } finally {
    sample.delete(); square.delete();
  }
});

test('remove o aro da imagem do carimbo, inclusive quando unido ao desenho',()=>{
  const circle=radius=>Array.from({length:80},(_,i)=>[
    0.5+radius*Math.cos(i*Math.PI/40),0.5+radius*Math.sin(i*Math.PI/40)
  ]);
  const drawing=[[0.40,0.33],[0.57,0.33],[0.60,0.52],[0.55,0.64],[0.36,0.63]];
  const separate=new engine.CrossSection([circle(0.49),circle(0.443),drawing],'EvenOdd');
  const join=new engine.CrossSection([[[0.5,0.44],[0.98,0.44],[0.98,0.55],[0.5,0.55]]]);
  const connected=separate.add(join);
  const generate=(paths,removeArtRim)=>createCutterKit(engine,{
    settings:{...settings,form:'silhueta',removeArtRim,relief:2.4},paths
  });
  try {
    for(const art of [separate,connected]) {
      const paths=art.toPolygons();
      const initial=generate(paths,false);
      const cleaned=generate(paths,true);
      assert.deepEqual(cleaned.parts[0],initial.parts[0]);
      const stamp=cleaned.parts[1];
      near(stamp.height,settings.stampBase+2.4);
      const interiorHoles=slice=>slice.toPolygons().filter(polygon=>{
        const signedTwiceArea=polygon.reduce((sum,[x,y],i)=>{
          const [nx,ny]=polygon[(i+1)%polygon.length];
          return sum+x*ny-y*nx;
        },0);
        return signedTwiceArea<0;
      }).length;
      assert(measureSlice(initial.parts[1],5.3,interiorHoles)>0);
      assert.equal(measureSlice(stamp,5.3,interiorHoles),0);
      assert(!cleaned.warnings.some(warning=>warning.includes('aro fechado')));
    }
    const noRim=generate([drawing],true);
    assert.deepEqual(noRim.parts,generate([drawing],false).parts);
    assert(noRim.warnings.some(warning=>warning.includes('aro fechado')));
  } finally {
    connected.delete();join.delete();separate.delete();
  }
});
