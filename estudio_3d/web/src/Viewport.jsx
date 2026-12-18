import React, { useEffect, useRef } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const colors={cortador:0x1688d6,carimbo:0x71c2ed,puxador:0x146396};
function grooveShade(part,triangle) {
  const {indices,positions,engravingDepth}=part;
  const top=Math.max(positions[3*indices[triangle]+2],positions[3*indices[triangle+1]+2],positions[3*indices[triangle+2]+2]);
  return top>0.001 && top<=engravingDepth+0.001 ? 0.62 : 1;
}

function viewParts(parts,view) {
  if(!parts) return [];
  const visible=view==='kit'?parts:parts.filter(p=>p.id===view);
  const gap=12;
  const totalWidth=visible.reduce((sum,part)=>sum+part.width,0)+Math.max(0,visible.length-1)*gap;
  let left=-totalWidth/2;
  return visible.map(part=>{
    const x=left+part.width/2;
    left+=part.width+gap;
    return {...part,color:colors[part.id],x};
  });
}

function flatRenderer(host,parts,control,underside) {
  const canvas=document.createElement('canvas');
  canvas.className='software-model';
  host.appendChild(canvas);
  const cx=canvas.getContext('2d');
  const defaultTilt=underside?-1.18:0.74;
  const defaultAzimuth=underside?Math.PI:-1.09;
  let azimuth=defaultAzimuth, tilt=defaultTilt, zoom=1, drag;
  const spread=Math.max(60,...parts.map(p=>(Math.abs(p.x)+p.width/2)*2),...parts.map(p=>p.depth*1.6));
  const draw=()=>{
    const width=host.clientWidth,height=host.clientHeight,dpr=Math.min(devicePixelRatio||1,1.6);
    if(!width||!height||!cx) return;
    canvas.width=width*dpr; canvas.height=height*dpr; cx.scale(dpr,dpr);
    const unit=Math.min(width/spread*0.93,height/spread*1.4)*zoom;
    const cs=Math.cos(azimuth),sn=Math.sin(azimuth), co=Math.cos(tilt),si=Math.sin(tilt);
    const project=(x,y,z)=>{
      const row=y*cs-x*sn;
      return [width/2+(x*cs+y*sn)*unit,height*0.51-(row*si+z*co)*unit,row*co-z*si];
    };
    cx.strokeStyle='#dceaf5';cx.lineWidth=1;
    if(!underside){
      for(let i=-120;i<=120;i+=10) {
        const a=project(i,-120,0), b=project(i,120,0), c=project(-120,i,0),d=project(120,i,0);
        cx.beginPath();cx.moveTo(a[0],a[1]);cx.lineTo(b[0],b[1]);cx.moveTo(c[0],c[1]);cx.lineTo(d[0],d[1]);cx.stroke();
      }
    }
    const faces=[];
    for(const part of parts) {
      const points=[];
      for(let i=0;i<part.positions.length;i+=3) points.push(project(part.positions[i]+part.x,part.positions[i+1],part.positions[i+2]));
      for(let i=0;i<part.indices.length;i+=3) {
        const [a,b,c]=[points[part.indices[i]],points[part.indices[i+1]],points[part.indices[i+2]]];
        const cross=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
        if(cross>=0) continue;
        const nz=(b[0]-a[0])*(c[2]-a[2])-(b[2]-a[2])*(c[0]-a[0]);
        const shade=underside&&part.engravingDepth?grooveShade(part,i):1;
        const factor=shade*(0.79+0.39*Math.abs(cross)/Math.max(1e-6,Math.hypot(cross,nz)));
        const rgb=[(part.color>>16)&255,(part.color>>8)&255,part.color&255];
        faces.push({a,b,c,depth:(a[2]+b[2]+c[2])/3,color:'rgb('+rgb.map(v=>Math.min(255,v*factor)).join(',')+')'});
      }
    }
    faces.sort((a,b)=>b.depth-a.depth);
    cx.lineWidth=0.5;
    for(const {a,b,c,color} of faces) {
      cx.fillStyle=color;cx.strokeStyle=color;cx.beginPath();cx.moveTo(a[0],a[1]);cx.lineTo(b[0],b[1]);cx.lineTo(c[0],c[1]);cx.closePath();cx.fill();cx.stroke();
    }
  };
  const start=(event)=>{drag=[event.clientX,event.clientY];canvas.setPointerCapture(event.pointerId);};
  const move=(event)=>{
    if(!drag) return;
    azimuth+=(event.clientX-drag[0])*0.01;
    tilt=Math.min(underside?-0.16:1.51,Math.max(underside?-1.51:0.16,tilt+(event.clientY-drag[1])*0.008));
    drag=[event.clientX,event.clientY];
    draw();
  };
  const end=()=>{drag=null;};
  const zoomBy=(factor)=>{zoom=Math.min(3,Math.max(0.45,zoom*factor));draw();};
  const scroll=(event)=>{if(!event.ctrlKey) return;event.preventDefault();zoomBy(event.deltaY>0?0.91:1.1);};
  canvas.addEventListener('pointerdown',start);
  canvas.addEventListener('pointermove',move);
  canvas.addEventListener('pointerup',end);
  canvas.addEventListener('pointercancel',end);
  canvas.addEventListener('wheel',scroll,{passive:false});
  control.current={reset:()=>{azimuth=defaultAzimuth;tilt=defaultTilt;zoom=1;draw();},zoom:zoomBy};
  const observer=new ResizeObserver(draw);
  observer.observe(host);
  draw();
  return ()=>{observer.disconnect();canvas.remove();};
}

export function Viewport({parts, view, controls, busy, underside=false}) {
  const container=useRef(null);
  useEffect(()=>{
    const host=container.current;
    const models=viewParts(parts,view);
    if(!host || !models.length) return;
    let renderer;
    try { renderer=new THREE.WebGLRenderer({antialias:true,alpha:true}); }
    catch { return flatRenderer(host,models,controls,underside); }

    const scene=new THREE.Scene();
    const fullWidth=Math.max(...models.map(p=>(Math.abs(p.x)+p.width/2)*2));
    const fullDepth=Math.max(...models.map(p=>p.depth));
    const stage=Math.max(fullWidth,fullDepth*1.6,45);
    const camera=new THREE.OrthographicCamera(-stage,stage,stage,-stage,0.1,1500);
    camera.up.set(0,0,1);
    if(underside) camera.position.set(0,stage*0.32,-stage);
    else camera.position.set(stage*0.44,-stage*0.76,stage*0.75);
    const initialPosition=camera.position.clone();
    const orbit=new OrbitControls(camera,renderer.domElement);
    orbit.target.set(0,0,3);
    orbit.enableDamping=true;
    orbit.enablePan=false;
    orbit.enableZoom=false;
    orbit.maxPolarAngle=underside?Math.PI-0.07:Math.PI*0.49;
    orbit.minPolarAngle=underside?Math.PI*0.51:0.07;
    orbit.update();
    renderer.setClearColor(0x000000,0);
    renderer.setPixelRatio(Math.min(devicePixelRatio||1,1.8));
    host.appendChild(renderer.domElement);
    const grid=new THREE.GridHelper(Math.max(stage*2.35,180),Math.ceil(stage*2.35/10),0xc9deef,0xe4eff8);
    grid.rotation.x=Math.PI/2;
    grid.position.z=-0.07;
    grid.material.transparent=true;
    grid.material.opacity=0.67;
    grid.visible=!underside;
    scene.add(grid,new THREE.HemisphereLight(0xfefbff,0x9fb9c7,2.45),new THREE.AmbientLight(0xffffff,0.35));
    const key=new THREE.DirectionalLight(0xfff9ff,2.5);
    key.position.set(-50,-60,underside?-120:120);
    const fill=new THREE.DirectionalLight(0xe5e5ff,1.1);
    fill.position.set(45,65,35);
    scene.add(key,fill);
    const shadows=document.createElement('canvas'); shadows.width=64; shadows.height=64;
    const ctx=shadows.getContext('2d');
    const shade=ctx.createRadialGradient(32,32,10,32,32,32);
    shade.addColorStop(0,'rgba(63,43,88,.34)'); shade.addColorStop(1,'rgba(63,43,88,0)');
    ctx.fillStyle=shade;ctx.fillRect(0,0,64,64);
    const texture=new THREE.CanvasTexture(shadows);
    const disposable=[];
    for(const part of models) {
      const geometry=new THREE.BufferGeometry();
      geometry.setAttribute('position',new THREE.BufferAttribute(part.positions,3));
      geometry.setIndex(new THREE.BufferAttribute(part.indices,1));
      const flat=geometry.toNonIndexed();
      geometry.dispose();flat.computeVertexNormals();
      const showEngraving=Boolean(underside&&part.engravingDepth);
      if(showEngraving) {
        // Realça as faces internas do rebaixo na prévia, sem alterar a malha.
        const tones=new Float32Array(part.indices.length*3);
        for(let i=0;i<part.indices.length;i+=3) tones.fill(grooveShade(part,i),i*3,i*3+9);
        flat.setAttribute('color',new THREE.BufferAttribute(tones,3));
      }
      const material=new THREE.MeshStandardMaterial({color:part.color,roughness:0.64,metalness:0.02,vertexColors:showEngraving});
      const mesh=new THREE.Mesh(flat,material);
      mesh.position.x=part.x;
      scene.add(mesh);
      const plane=new THREE.PlaneGeometry(part.width*1.42,part.depth*1.42);
      const planeMaterial=new THREE.MeshBasicMaterial({map:texture,transparent:true,depthWrite:false});
      const shadow=new THREE.Mesh(plane,planeMaterial);
      shadow.position.set(part.x+2,1,-0.04);
      shadow.visible=!underside;
      scene.add(shadow);
      disposable.push(flat,material,plane,planeMaterial);
    }
    const resize=()=>{
      const w=host.clientWidth, h=host.clientHeight;
      if(!w||!h) return;
      const ratio=w/h,framing=Math.max(stage*0.46,stage*0.61/ratio);
      camera.left=-framing*ratio;camera.right=framing*ratio;
      camera.top=framing;camera.bottom=-framing;camera.updateProjectionMatrix();
      renderer.setSize(w,h);
    };
    const observer=new ResizeObserver(resize);observer.observe(host);resize();
    const zoom=(factor)=>{camera.zoom=THREE.MathUtils.clamp(camera.zoom*factor,0.55,3.1);camera.updateProjectionMatrix();};
    controls.current={zoom,reset:()=>{
      camera.position.copy(initialPosition);camera.zoom=1;camera.updateProjectionMatrix();
      orbit.target.set(0,0,3);orbit.update();
    }};
    renderer.setAnimationLoop(()=>{orbit.update();renderer.render(scene,camera);});
    return ()=>{
      controls.current=null;
      observer.disconnect();orbit.dispose();renderer.setAnimationLoop(null);
      disposable.forEach(item=>item.dispose());
      texture.dispose();grid.geometry.dispose();grid.material.dispose();renderer.dispose();renderer.forceContextLoss();
      renderer.domElement.remove();
    };
  },[parts,view,controls,underside]);
  return <div className="model-stage-content" aria-label="Prévia das peças em três dimensões" aria-busy={busy} ref={container}/>;
}
