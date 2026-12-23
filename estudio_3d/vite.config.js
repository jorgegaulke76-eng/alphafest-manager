import { readFileSync } from 'node:fs';
import { defineConfig } from 'vite';

const libraries=['react','react-dom','scheduler','three','fflate','lucide-react','manifold-3d'];

export default defineConfig(({mode})=>{
  const site=mode==='site';
  return {
    root:'web',
    ...(site?{base:'/assets/estudio-3d/'}:{}),
    build:site?{
      outDir:'../../assets/estudio-3d',
      emptyOutDir:true,
      manifest:'manifest.json',
      assetsDir:'',
      copyPublicDir:false,
      rollupOptions:{input:{estudio:new URL('web/src/main.jsx',import.meta.url).pathname}}
    }:{outDir:'../dist',emptyOutDir:true},
    worker:{format:'es'},
    plugins:site?[{
      name:'studio-library-licenses',
      generateBundle(){
        const source=libraries.map(name=>name+'\n\n'+readFileSync(
          new URL('./node_modules/'+name+'/LICENSE',import.meta.url),'utf8'
        )).join('\n\n');
        this.emitFile({type:'asset',fileName:'licencas.txt',source});
      }
    }]:[]
  };
});
