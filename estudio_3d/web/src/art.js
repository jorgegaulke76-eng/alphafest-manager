export const exampleArt = {
  name: 'Ramo botânico',
  example: true,
  paths: [
    [[0.47,0.915],[0.53,0.915],[0.54,0.76],[0.55,0.68],[0.55,0.55],[0.53,0.46],[0.54,0.36],[0.53,0.26],[0.52,0.15],[0.48,0.15],[0.48,0.29],[0.49,0.43],[0.50,0.57],[0.49,0.68],[0.48,0.80]],
    [[0.50,0.33],[0.455,0.28],[0.425,0.19],[0.445,0.115],[0.50,0.06],[0.535,0.13],[0.555,0.21],[0.535,0.28]],
    [[0.53,0.47],[0.556,0.367],[0.616,0.302],[0.688,0.278],[0.752,0.276],[0.730,0.355],[0.686,0.419],[0.63,0.457]],
    [[0.51,0.51],[0.435,0.51],[0.36,0.484],[0.31,0.438],[0.277,0.373],[0.25,0.313],[0.341,0.32],[0.41,0.352],[0.463,0.416]],
    [[0.52,0.68],[0.56,0.59],[0.623,0.538],[0.71,0.521],[0.79,0.531],[0.745,0.603],[0.693,0.653],[0.631,0.681]],
    [[0.51,0.736],[0.415,0.724],[0.345,0.691],[0.276,0.635],[0.229,0.558],[0.32,0.563],[0.404,0.59],[0.461,0.644]],
    [[0.49,0.82],[0.592,0.776],[0.685,0.767],[0.677,0.72],[0.587,0.725],[0.523,0.75]]
  ]
};

const imageTypes = /^(image\/(png|jpeg|webp|svg\+xml|gif))$/;
export async function readArt(file) {
  if (!imageTypes.test(file.type) || file.size > 10 * 1024 * 1024) {
    throw new Error('Escolha uma imagem PNG, JPG, WebP, GIF ou SVG de até 10 MB.');
  }
  const url = URL.createObjectURL(file);
  const image = new Image();
  try {
    image.src = url;
    await image.decode();
    const scale = Math.min(1, 480 / Math.max(image.naturalWidth,image.naturalHeight));
    const canvas = document.createElement('canvas');
    canvas.width = Math.max(1, Math.round(image.naturalWidth * scale));
    canvas.height = Math.max(1, Math.round(image.naturalHeight * scale));
    const context = canvas.getContext('2d', { willReadFrequently: true });
    context.drawImage(image,0,0,canvas.width,canvas.height);
    return {
      name: file.name.replace(/\.[^.]+$/, '').slice(0, 100),
      thumbnail: canvas.toDataURL('image/png'),
      pixels: context.getImageData(0,0,canvas.width,canvas.height)
    };
  } catch {
    throw new Error('Não foi possível ler essa imagem. Tente outro arquivo.');
  } finally { URL.revokeObjectURL(url); }
}

function squaredDistance([x,y],[ax,ay],[bx,by]) {
  const dx=bx-ax, dy=by-ay;
  const part = Math.max(0,Math.min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy || 1)));
  return (x-ax-part*dx)**2+(y-ay-part*dy)**2;
}

function simplify(points, tolerance) {
  const last = points.length - 1;
  const selected = new Uint8Array(points.length);
  selected[0] = selected[last] = 1;
  const stack = [[0,last]];
  while (stack.length) {
    const [start,end] = stack.pop();
    let threshold=tolerance*tolerance, best=-1;
    for (let i=start+1;i<end;i++) {
      const distance=squaredDistance(points[i],points[start],points[end]);
      if (distance>threshold) { threshold=distance; best=i; }
    }
    if (best>=0) {selected[best]=1; stack.push([start,best],[best,end]);}
  }
  return points.filter((_,i) => selected[i]);
}

export function traceArt({data,width,height}, threshold, negative) {
  const size=width*height;
  const mask=new Uint8Array(size);
  const corners=[0,width-1,(height-1)*width,size-1];
  const alphaBackground=corners.some(i=>data[i*4+3]<35);
  const luma=(j)=>0.23*data[j]+0.62*data[j+1]+0.15*data[j+2];
  const darkBackground=corners.filter(i=>luma(i*4)<threshold).length>=3;
  for (let i=0;i<size;i++) {
    const alpha=data[i*4+3];
    const filled=alphaBackground ? alpha>Math.max(12,Math.min(245,threshold)) : alpha>=35 && ((luma(i*4)<threshold)!==darkBackground);
    mask[i]=Number(alphaBackground && alpha<12 ? false : filled!==negative);
  }
  const stride=width+1;
  const edges=new Map();
  function edge(x,y,endX,endY,dir) {
    const key=y*stride+x;
    const entry={point:endY*stride+endX,dir};
    if (edges.has(key)) edges.get(key).push(entry);
    else edges.set(key,[entry]);
  }
  for(let y=0;y<height;y++) for(let x=0;x<width;x++) {
    const p=y*width+x;
    if(!mask[p]) continue;
    if(y===0 || !mask[p-width]) edge(x,y,x+1,y,0);
    if(x===width-1 || !mask[p+1]) edge(x+1,y,x+1,y+1,1);
    if(y===height-1 || !mask[p+width]) edge(x+1,y+1,x,y+1,2);
    if(x===0 || !mask[p-1]) edge(x,y+1,x,y,3);
  }
  const paths=[];
  const turnPriority=[1,0,3,2];
  while(edges.size) {
    const start=edges.keys().next().value;
    let next=start, previousDirection=0;
    const path=[];
    do {
      path.push([next%stride,Math.floor(next/stride)]);
      const outgoing=edges.get(next);
      if(!outgoing) break;
      const selected=outgoing.length===1 ? 0 : turnPriority.map(turn=>(previousDirection+turn)%4).map(dir=>outgoing.findIndex(e=>e.dir===dir)).find(index=>index>=0);
      const [route]=outgoing.splice(selected,1);
      if(!outgoing.length) edges.delete(next);
      next=route.point;
      previousDirection=route.dir;
    } while(next!==start);
    if(path.length<8 || next!==start) continue;
    const split=Math.floor(path.length/2);
    const simplified=[...simplify(path.slice(0,split+1),0.55).slice(0,-1),...simplify([...path.slice(split),path[0]],0.55).slice(0,-1)];
    if(simplified.length>=3) paths.push(simplified);
  }
  if(!paths.length) throw new Error('Nenhum contorno encontrado. Ajuste o contraste ou escolha outra arte.');
  if(paths.length>450) throw new Error('A imagem tem detalhes demais. Aumente o contraste ou use uma silhueta mais limpa.');
  const coordinateBounds=paths.flat().reduce(([minX,minY,maxX,maxY],[x,y])=>[Math.min(x,minX),Math.min(y,minY),Math.max(x,maxX),Math.max(y,maxY)],[width,height,0,0]);
  const [minX,minY,maxX,maxY]=coordinateBounds;
  const scale=Math.max(maxX-minX,maxY-minY,1);
  const normalized=paths.map(path=>path.map(([x,y])=>[(x-(minX+maxX)/2)/scale+0.5,(y-(minY+maxY)/2)/scale+0.5]));
  return normalized;
}

export function thumbFromPaths(paths) {
  const canvas=document.createElement('canvas');
  canvas.width=150; canvas.height=150;
  const context=canvas.getContext('2d');
  context.fillStyle='#eef8ff';
  context.fillRect(0,0,150,150);
  context.beginPath();
  for(const path of paths) {
    path.forEach(([x,y],i)=>i===0?context.moveTo(22+x*106,22+y*106):context.lineTo(22+x*106,22+y*106));
    context.closePath();
  }
  context.fillStyle='#075a9c';
  context.fill('evenodd');
  return canvas.toDataURL('image/png');
}
