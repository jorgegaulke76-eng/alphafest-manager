const limit = (value, min, max) => Math.min(max, Math.max(min, value));
const area = (path) => path.reduce((total, [x,y], i) => {
  const [a,b] = path[(i+1)%path.length];
  return total + x*b-a*y;
},0)/2;

function profilePoints(form) {
  return Array.from({length:160}, (_,i) => {
    const angle=2*Math.PI*i/160;
    if (form==='coracao') {
      return [16*Math.sin(angle)**3/32,(13*Math.cos(angle)-5*Math.cos(2*angle)-2*Math.cos(3*angle)-Math.cos(4*angle))/32];
    }
    if (form==='quadrado') {
      const shape=(p)=>Math.sign(p)*Math.abs(p)**0.32*0.5;
      return [shape(Math.cos(angle)),shape(Math.sin(angle))];
    }
    const radius=form==='flor' ? 0.47+0.029*Math.cos(8*angle) : 0.5;
    return [radius*Math.cos(angle),radius*Math.sin(angle)];
  });
}

function geometryData(solid, label, id, own) {
  if (solid.isEmpty() || solid.status()!=='NoError') throw new Error('A geometria de '+label.toLowerCase()+' não pôde ser fechada.');
  const components=solid.decompose();
  components.forEach(own);
  if (components.length!==1) throw new Error('O modelo gerou peças soltas. Aumente a espessura ou use um formato de contorno mais simples.');
  const mesh=solid.getMesh();
  const positions=new Float32Array(mesh.vertProperties.length/mesh.numProp*3);
  for (let i=0;i<positions.length/3;i++) {
    positions.set(mesh.vertProperties.subarray(i*mesh.numProp,i*mesh.numProp+3),i*3);
  }
  const {min,max}=solid.boundingBox();
  return { id,label,positions,indices:new Uint32Array(mesh.triVerts),width:max[0]-min[0],depth:max[1]-min[1],height:max[2]-min[2] };
}

export function createCutterKit({CrossSection,Manifold}, {settings:s,paths,example=false}) {
  const things=[];
  const own=(value)=>{things.push(value); return value;};
  const section=(paths, fill='EvenOdd')=>own(new CrossSection(paths,fill));
  const offset=(shape, amount)=>own(shape.offset(amount,'Round',2,28));
  const subtract=(a,b)=>own(a.subtract(b));
  const simplify=(shape,amount)=>own(shape.simplify(amount));
  const scale=(shape,amount)=>own(shape.scale(amount));
  const center=(shape)=>{
    const {min,max}=shape.bounds();
    return own(shape.translate([-(min[0]+max[0])/2,-(min[1]+max[1])/2]));
  };
  const extrude=(shape,height,z=0)=>{
    const layer=own(shape.extrude(height));
    return z ? own(layer.translate([0,0,z])) : layer;
  };
  try {
    const artPaths=paths.map(path=>{
      const model=path.map(([x,y])=>[x-0.5,0.5-y]);
      return example && area(model)<0 ? model.reverse() : model;
    });
    const drawing=center(section(artPaths,example ? 'NonZero' : 'EvenOdd'));
    if (drawing.isEmpty()) throw new Error('A arte não tem áreas preenchidas suficientes para a estampa.');

    let rawProfile;
    if (s.form==='silhueta') {
      const outlines=drawing.toPolygons().filter(path=>area(path)>0);
      const outer=section(outlines,'NonZero');
      rawProfile=outlines.length>1 ? own(outer.hull()) : outer;
      rawProfile=offset(rawProfile,0.06);
    } else {
      rawProfile=section([profilePoints(s.form)]);
    }
    rawProfile=center(rawProfile);
    const {min,max}=rawProfile.bounds();
    const width=max[0]-min[0], height=max[1]-min[1];
    const bladeTip=Math.min(s.wall,s.tip);
    const refSpan=s.reference.endsWith('width') ? width : s.reference.endsWith('height') ? height : Math.max(width,height);
    const outsideReference=s.reference.startsWith('external');
    const innerSize=s.size-(outsideReference?2*bladeTip:0);
    const opening=simplify(scale(rawProfile,innerSize/refSpan),Math.max(0.006,s.smoothing));
    const stampProfile=simplify(offset(opening,-s.clearance),0.008);
    if (stampProfile.isEmpty()) throw new Error('A folga é grande demais para este tamanho.');

    const thickRing=subtract(offset(opening,s.wall),opening);
    const rimRing=subtract(offset(opening,s.wall+s.grip),opening);
    const chamfer=limit(s.chamfer,0,s.wallHeight-0.8);
    const pieces=[extrude(thickRing,s.wallHeight-chamfer)];
    if (s.grip>0) pieces.push(extrude(rimRing,Math.min(s.gripHeight,s.wallHeight-chamfer)));
    if (chamfer>0) {
      const steps=limit(Math.ceil(chamfer/0.18),3,20);
      const layerHeight=chamfer/steps;
      for(let i=0;i<steps;i++) {
        const thickness=s.wall+(bladeTip-s.wall)*(i+1)/steps;
        const ring=subtract(offset(opening,thickness),opening);
        const z=s.wallHeight-chamfer+i*layerHeight;
        pieces.push(extrude(ring,layerHeight+0.018,z-0.018));
      }
    }
    const cutter=own(Manifold.union(pieces));
    const available=simplify(offset(stampProfile,-s.inset),0.008);
    if (available.isEmpty()) throw new Error('A margem da estampa é grande demais. Reduza a margem ou aumente a peça.');
    const artBounds=drawing.bounds(), fitBounds=available.bounds();
    let factor=Math.min(
      (fitBounds.max[0]-fitBounds.min[0])/(artBounds.max[0]-artBounds.min[0]),
      (fitBounds.max[1]-fitBounds.min[1])/(artBounds.max[1]-artBounds.min[1])
    );
    const centerOfFit=[(fitBounds.min[0]+fitBounds.max[0])/2,(fitBounds.min[1]+fitBounds.max[1])/2];
    let relief;
    for(let attempt=0;attempt<18;attempt++) {
      const drawn=own(scale(drawing,factor).translate(centerOfFit));
      const inside=own(drawn.intersect(available));
      relief=inside;
      if (inside.area()>=drawn.area()*0.997) break;
      factor*=0.92;
    }
    if(s.stroke!==0) relief=own(offset(relief,s.stroke).intersect(available));
    relief=simplify(relief,Math.max(0.006,s.smoothing));
    if(relief.isEmpty() || relief.area()<0.05) throw new Error('A estampa ficou pequena demais. Aumente a peça ou reduza o afinamento.');

    let stamp;
    if(s.recessed) {
      const base=extrude(stampProfile,s.stampBase+s.relief);
      const groove=extrude(relief,s.relief+0.04,s.stampBase);
      stamp=own(base.subtract(groove));
    } else {
      const base=extrude(stampProfile,s.stampBase);
      const emboss=extrude(relief,s.relief+0.026,s.stampBase-0.026);
      stamp=own(base.add(emboss));
    }
    if(s.mirror) stamp=own(stamp.mirror([1,0,0]));

    const parts=[
      geometryData(cutter,'Cortador','cortador',own),geometryData(stamp,'Carimbo','carimbo',own)
    ];
    if (s.pullHandle) {
      // Perfil radial em milímetros, com base plana e transições inclinadas.
      const profile=section([[
        [0,0],[5.5,0],[5.5,1.1],[4.4,2.2],[3.7,3.1],[3.7,3.8],
        [4.85,5],[6,6.2],[6,7],[5,8],[0,8]
      ]]);
      parts.push(geometryData(own(profile.revolve(72)),'Puxador','puxador',own));
    }

    return { parts, warnings:[
      ...(s.chamfer>0 && bladeTip<0.4 ? ['A ponta tem menos de 0,4 mm. Confira se o fatiador consegue gerar essa linha.'] : []),
      ...(s.form==='silhueta' && drawing.toPolygons().filter(path=>area(path)>0).length>1 ? ['A silhueta envolve as partes separadas do desenho em um único contorno.'] : [])
    ] };
  } finally {
    things.reverse().forEach((value)=>value.delete());
  }
}

export function binarySTL(model) {
  const {positions,indices,label}=model;
  const stl=new ArrayBuffer(84+indices.length/3*50);
  const data=new DataView(stl);
  new Uint8Array(stl,0,80).set(new TextEncoder().encode('AlphaFest Studio 3D | '+label+' | mm'));
  data.setUint32(80,indices.length/3,true);
  for(let i=0;i<indices.length;i+=3) {
    const a=indices[i]*3,b=indices[i+1]*3,c=indices[i+2]*3,at=84+i/3*50;
    const ab=[positions[b]-positions[a],positions[b+1]-positions[a+1],positions[b+2]-positions[a+2]];
    const ac=[positions[c]-positions[a],positions[c+1]-positions[a+1],positions[c+2]-positions[a+2]];
    const n=[ab[1]*ac[2]-ab[2]*ac[1],ab[2]*ac[0]-ab[0]*ac[2],ab[0]*ac[1]-ab[1]*ac[0]];
    const length=Math.hypot(...n)||1;
    for(let k=0;k<3;k++) {
      data.setFloat32(at+k*4,n[k]/length,true);
      data.setFloat32(at+12+k*4,positions[a+k],true);
      data.setFloat32(at+24+k*4,positions[b+k],true);
      data.setFloat32(at+36+k*4,positions[c+k],true);
    }
  }
  return new Uint8Array(stl);
}
