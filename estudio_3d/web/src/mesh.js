import { pullHandleDimensions, rectangleDimensions, stampBorderDimensions } from './generators.js';
import { alphaFestWordmark } from './wordmark.js';

const limit = (value, min, max) => Math.min(max, Math.max(min, value));
const dimension = (value, {initial,min,max}) => Number.isFinite(value)?limit(value,min,max):initial;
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

function rimPath(points) {
  const ordered=[...points,points[0]];
  const xs=points.map(point=>point[0]);
  const front=[(Math.min(...xs)+Math.max(...xs))/2,Math.min(...points.map(point=>point[1]))];
  const lengths=[0];
  let anchor=0, closest=Infinity;
  for(let i=1;i<ordered.length;i++) {
    const [x,y]=ordered[i-1], [nx,ny]=ordered[i];
    const dx=nx-x, dy=ny-y, length=Math.hypot(dx,dy);
    const along=length?limit(((front[0]-x)*dx+(front[1]-y)*dy)/length**2,0,1):0;
    const distance=Math.hypot(front[0]-x-dx*along,front[1]-y-dy*along);
    if(distance<closest) {
      closest=distance;
      anchor=lengths[i-1]+length*along;
    }
    lengths.push(lengths[i-1]+length);
  }
  const perimeter=lengths.at(-1);
  return {
    perimeter,
    at(distance) {
      const at=((distance+anchor)%perimeter+perimeter)%perimeter;
      let start=0, end=lengths.length-1;
      while(end-start>1) {
        const middle=Math.floor((start+end)/2);
        if(lengths[middle]<=at) start=middle;
        else end=middle;
      }
      const [x,y]=ordered[start], [nx,ny]=ordered[end];
      const ratio=(at-lengths[start])/(lengths[end]-lengths[start]);
      return [x+(nx-x)*ratio,y+(ny-y)*ratio];
    }
  };
}

function followRim(polygons, rim, center) {
  return polygons.map(polygon=>polygon.flatMap(([x,y],index)=>{
    const [nx,ny]=polygon[(index+1)%polygon.length];
    const count=Math.max(1,Math.ceil(Math.hypot(nx-x,ny-y)/0.7));
    return Array.from({length:count},(_,i)=>{
      const distance=center+x+(nx-x)*i/count;
      const offset=y+(ny-y)*i/count;
      const [cx,cy]=rim.at(distance);
      const [ax,ay]=rim.at(distance-0.25), [bx,by]=rim.at(distance+0.25);
      const tangent=Math.hypot(bx-ax,by-ay)||1;
      return [cx-(by-ay)*offset/tangent,cy+(bx-ax)*offset/tangent];
    });
  }));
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

function removeArtworkRim(drawing, {own,section,offset,subtract}) {
  const parts=drawing.decompose();
  parts.forEach(own);
  let contour, outerPath, envelopeArea=0;
  for(const component of parts) {
    for(const path of component.toPolygons()) {
      const enclosedArea=area(path);
      if(enclosedArea>envelopeArea) {
        contour=component;
        outerPath=path;
        envelopeArea=enclosedArea;
      }
    }
  }
  if(!contour) return drawing;
  const envelope=section([outerPath]);
  const holes=subtract(envelope,contour);
  if(holes.area()<envelopeArea*0.28) return drawing;
  const details=subtract(drawing,contour);
  const enclosedDetails=own(details.intersect(holes));
  if(holes.area()>envelopeArea*0.5 && enclosedDetails.area()>envelopeArea*0.005) return details;

  // Num aro ligado ao desenho, recorta só a faixa periférica de uma elipse reconhecível.
  const {min,max}=envelope.bounds();
  const width=max[0]-min[0], height=max[1]-min[1];
  const isOval=outerPath.every(([x,y])=>Math.abs(Math.hypot(
    (2*x-min[0]-max[0])/width,(2*y-min[1]-max[1])/height
  )-1)<0.09);
  if(!isOval) return drawing;
  const span=Math.min(width,height), step=span/160;
  let previous=envelope, nearSolid=false;
  for(let i=1;i<=24;i++) {
    const interior=offset(envelope,-i*step);
    const band=subtract(previous,interior);
    const solidPortion=1-own(holes.intersect(band)).area()/band.area();
    if(solidPortion>0.85) nearSolid=true;
    if(nearSolid && solidPortion<0.25) {
      const innerDesign=own(contour.intersect(interior));
      if(innerDesign.area()+enclosedDetails.area()<envelopeArea*0.005) return drawing;
      return own(details.add(innerDesign));
    }
    previous=interior;
  }
  return drawing;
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
  const rectangle=(width,height,x=0,y=0)=>{
    const shape=own(CrossSection.square([width,height],true));
    return (x||y)?own(shape.translate([x,y])):shape;
  };
  const adjustSection=(source,target)=>{
    const art=source.bounds(), fit=target.bounds();
    let factor=Math.min(
      (fit.max[0]-fit.min[0])/(art.max[0]-art.min[0]),
      (fit.max[1]-fit.min[1])/(art.max[1]-art.min[1])
    );
    const midpoint=[(fit.min[0]+fit.max[0])/2,(fit.min[1]+fit.max[1])/2];
    let clipped;
    for(let attempt=0;attempt<18;attempt++) {
      const drawing=own(scale(source,factor).translate(midpoint));
      clipped=own(drawing.intersect(target));
      if (clipped.area()>=drawing.area()*0.997) return {shape:clipped,fits:true};
      factor*=0.92;
    }
    return {shape:clipped,fits:false};
  };
  try {
    const artPaths=paths.map(path=>{
      const model=path.map(([x,y])=>[x-0.5,0.5-y]);
      return example && area(model)<0 ? model.reverse() : model;
    });
    const drawing=center(section(artPaths,example ? 'NonZero' : 'EvenOdd'));
    if (drawing.isEmpty()) throw new Error('A arte não tem áreas preenchidas suficientes para a estampa.');

    const bladeTip=Math.min(s.wall,s.tip);
    let profile;
    if (s.form==='retangulo') {
      const width=dimension(s.rectWidth,rectangleDimensions.rectWidth);
      const height=dimension(s.rectHeight,rectangleDimensions.rectHeight);
      const radius=2;
      profile=offset(rectangle(width-2*radius,height-2*radius),radius);
    } else {
      if (s.form==='silhueta') {
        const outlines=drawing.toPolygons().filter(path=>area(path)>0);
        const outer=section(outlines,'NonZero');
        profile=offset(outlines.length>1 ? own(outer.hull()) : outer,0.06);
      } else {
        profile=section([profilePoints(s.form)]);
      }
      profile=center(profile);
      const {min,max}=profile.bounds();
      const width=max[0]-min[0], height=max[1]-min[1];
      const refSpan=s.reference.endsWith('width') ? width : s.reference.endsWith('height') ? height : Math.max(width,height);
      const innerSize=s.size-(s.reference.startsWith('external')?2*bladeTip:0);
      profile=scale(profile,innerSize/refSpan);
    }
    const opening=simplify(profile,Math.max(0.006,s.smoothing));
    const stampProfile=simplify(offset(opening,-s.clearance),0.008);
    if (stampProfile.isEmpty()) throw new Error('A folga é grande demais para este tamanho.');

    const thickRing=subtract(offset(opening,s.wall),opening);
    const chamfer=limit(s.chamfer,0,s.wallHeight-0.8);
    const pieces=[extrude(thickRing,s.wallHeight-chamfer)];
    const wordmark=s.brandCutter || s.brandStamp
      ? center(section(alphaFestWordmark.map(path=>path.map(([x,y])=>[1-x,1-y]))))
      : null;
    if (s.grip>0) {
      const rimRing=subtract(offset(opening,s.wall+s.grip),opening);
      pieces.push(extrude(rimRing,Math.min(s.gripHeight,s.wallHeight-chamfer)));
    }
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
    let cutter=own(Manifold.union(pieces));
    let smallCutterName=false, cutterEngravingDepth=0;
    if (s.brandCutter) {
      const fullWidth=s.wall+s.grip;
      const letterHeight=Math.min(4.5,fullWidth-0.8);
      if (!s.grip || letterHeight<1.5) throw new Error('Para gravar AlphaFest, aumente a largura da aba ou desative a gravação do cortador.');
      const spine=offset(opening,fullWidth/2).toPolygons().find(path=>area(path)>0);
      if (!spine) throw new Error('O contorno da aba não comportou a gravação.');
      const rim=rimPath(spine);
      const safeRing=subtract(offset(opening,fullWidth-0.25),offset(opening,0.25));
      const nameBounds=wordmark.bounds();
      const scaleFactor=letterHeight/(nameBounds.max[1]-nameBounds.min[1]);
      const flatName=simplify(scale(wordmark,scaleFactor),0.025);
      const glyphs=flatName.toPolygons();
      let engraving;
      for(const fraction of [0,0.06,0.94,0.25,0.5,0.75]) {
        const curved=section(followRim(glyphs,rim,fraction*rim.perimeter));
        const clipped=own(curved.intersect(safeRing));
        if(clipped.area()>=curved.area()*0.995 && clipped.area()>=flatName.area()*0.85) {
          engraving=clipped;
          break;
        }
      }
      if(!engraving) throw new Error('O contorno da aba não comportou a gravação. Aumente a alça ou escolha outro formato para gravar.');
      cutterEngravingDepth=Math.min(0.45,s.gripHeight/3,(s.wallHeight-chamfer)/3);
      cutter=subtract(cutter,extrude(engraving,cutterEngravingDepth+0.02,-0.02));
      smallCutterName=(nameBounds.max[0]-nameBounds.min[0])*scaleFactor<16;
    }
    const borderSetback=0.35;
    const borderWidth=dimension(s.stampBorderWidth,stampBorderDimensions.stampBorderWidth);
    const innerBorder=s.stampBorder?offset(stampProfile,-(borderSetback+borderWidth)):stampProfile;
    const available=simplify(offset(innerBorder,-s.inset),0.008);
    if (available.isEmpty()) throw new Error(s.stampBorder
      ? 'O aro e a margem ocupam toda a área do desenho. Reduza a largura do aro ou a margem.'
      : 'A margem da estampa é grande demais. Reduza a margem ou aumente a peça.');
    const fittedArt=adjustSection(drawing,available).shape;
    let relief=s.removeArtRim?removeArtworkRim(fittedArt,{own,section,offset,subtract}):fittedArt;
    const artworkRimUnchanged=s.removeArtRim && relief===fittedArt;
    if(s.stroke!==0) relief=own(offset(relief,s.stroke).intersect(available));
    relief=simplify(relief,Math.max(0.006,s.smoothing));
    if(relief.isEmpty() || relief.area()<0.05) throw new Error('A estampa ficou pequena demais. Aumente a peça ou reduza o afinamento.');
    const stampDetails=[{profile:relief,height:s.relief}];
    if(s.stampBorder) {
      const border=subtract(offset(stampProfile,-borderSetback),innerBorder);
      const borderHeight=dimension(s.stampBorderHeight??s.relief,stampBorderDimensions.stampBorderHeight);
      stampDetails.push({profile:border,height:borderHeight});
    }

    let stamp;
    if(s.recessed) {
      const faceHeight=s.stampBase+Math.max(...stampDetails.map(detail=>detail.height));
      const base=extrude(stampProfile,faceHeight);
      const grooves=stampDetails.map(({profile,height})=>extrude(profile,height+0.04,faceHeight-height));
      stamp=subtract(base,own(Manifold.union(grooves)));
    } else {
      const base=extrude(stampProfile,s.stampBase);
      const embosses=stampDetails.map(({profile,height})=>extrude(profile,height+0.026,s.stampBase-0.026));
      stamp=own(Manifold.union([base,...embosses]));
    }
    if(s.mirror) stamp=own(stamp.mirror([1,0,0]));
    let smallStampName=false, stampEngravingDepth=0;
    if (s.brandStamp) {
      const rear=s.mirror?own(stampProfile.mirror([1,0])):stampProfile;
      const rearSafe=offset(rear,-1.2);
      if (rearSafe.isEmpty()) throw new Error('Aumente o tamanho do carimbo para gravar AlphaFest no verso.');
      const {min,max}=rearSafe.bounds();
      const nameArea=own(rearSafe.intersect(rectangle(24,7,(min[0]+max[0])/2,(min[1]+max[1])/2)));
      if (nameArea.isEmpty()) throw new Error('Aumente o tamanho do carimbo para gravar AlphaFest no verso.');
      const engraving=adjustSection(wordmark,nameArea);
      if (!engraving.fits || engraving.shape.isEmpty()) throw new Error('O verso não comportou a gravação. Aumente o carimbo ou escolha outro formato.');
      stampEngravingDepth=Math.min(0.45,s.stampBase/4);
      stamp=subtract(stamp,extrude(engraving.shape,stampEngravingDepth+0.02,-0.02));
      const nameBounds=engraving.shape.bounds();
      smallStampName=nameBounds.max[0]-nameBounds.min[0]<16;
    }

    const parts=[
      {...geometryData(cutter,'Cortador','cortador',own),engravingDepth:cutterEngravingDepth},
      {...geometryData(stamp,'Carimbo','carimbo',own),engravingDepth:stampEngravingDepth}
    ];
    if (s.pullHandle) {
      const diameter=dimension(s.pullHandleDiameter,pullHandleDimensions.pullHandleDiameter);
      const height=dimension(s.pullHandleHeight,pullHandleDimensions.pullHandleHeight);
      const verticalScale=height/8;
      const halfWidth=diameter/2;
      const taper=Math.min(halfWidth/6,verticalScale);
      // A largura do chanfro acompanha a altura nas versões baixas e largas.
      const outline=[
        [0,0],[5.5,0],[5.5,1.1],[4.4,2.2],[3.7,3.1],[3.7,3.8],
        [4.85,5],[6,6.2],[6,7],[5,8],[0,8]
      ].map(([radius,z])=>[radius===0?0:halfWidth-(6-radius)*taper,z*verticalScale]);
      parts.push(geometryData(own(section([outline]).revolve(72)),'Puxador','puxador',own));
    }

    return { parts, warnings:[
      ...(artworkRimUnchanged?['O editor não identificou um aro fechado que pudesse separar do desenho.']:[]),
      ...(smallCutterName || smallStampName ? ['A gravação AlphaFest ficou estreita. Confira a leitura no fatiador.'] : []),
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
