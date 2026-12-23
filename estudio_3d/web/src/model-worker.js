import Module from 'manifold-3d';
import wasm from 'manifold-3d/manifold.wasm?url';
import { createCutterKit } from './mesh.js';

const ready=Module({locateFile:()=>wasm}).then((module)=>{module.setup();return module;});
const builders={'cortador-carimbo':createCutterKit};
self.onmessage=async ({data})=>{
  try {
    const result=builders[data.generator](await ready,data);
    self.postMessage({id:data.id,key:data.key,stampBorder:Boolean(data.settings.stampBorder),
      removeArtRim:Boolean(data.settings.removeArtRim),...result},
      result.parts.flatMap(part=>[part.positions.buffer,part.indices.buffer]));
  } catch(error) {
    self.postMessage({id:data.id,error:error.message || 'Não foi possível gerar os modelos.'});
  }
};
