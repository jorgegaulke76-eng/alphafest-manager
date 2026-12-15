import React, { useEffect, useRef, useState } from 'react';
import {
  ArrowDownToLine, Bookmark, Check, ChevronDown, Circle, CloudUpload, Download,
  Expand, FlipVertical, Flower, Heart, ImagePlus, Layers3, LoaderCircle, LockKeyhole, Minus, Plus, RectangleHorizontal, RotateCcw,
  Scan, SlidersHorizontal, Sparkles, Square, TriangleAlert, X
} from 'lucide-react';
import { zipSync } from 'fflate';
import { binarySTL } from './mesh.js';
import { exampleArt, readArt, thumbFromPaths, traceArt } from './art.js';
import { Viewport } from './Viewport.jsx';
import { pullHandleDimensions, rectangleDimensions, stampBorderDimensions } from './generators.js';

export function NumberField({label,unit='mm',value,min,max,step=0.1,onChange,help}){
  return <label className="field">
    <span>{label}</span>
    <span className="number-input">
      <input type="number" aria-label={label} value={value} min={min} max={max} step={step} required
        onChange={e=>onChange(e.target.value===''?'':Number(e.target.value))}/>
      <span aria-hidden="true">{unit}</span>
    </span>
    {help&&<small className="field-hint">{help}</small>}
  </label>;
}

export function SelectField({label,value,options,onChange}){
  return <label className="field"><span>{label}</span><span className="select-input">
    <select value={value} onChange={e=>onChange(e.target.value)}>
      {options.map(([id,text])=><option key={id} value={id}>{text}</option>)}
    </select><ChevronDown size={15} aria-hidden="true"/>
  </span></label>;
}

export function Toggle({label,enabled,onChange,help}){
  return <label className="toggle-row"><span>{label}{help&&<small>{help}</small>}</span>
    <input className="toggle" type="checkbox" role="switch" checked={enabled} onChange={e=>onChange(e.target.checked)}/>
  </label>;
}

const formOptions=[
  ['circulo','Redondo',Circle],['quadrado','Quadrado',Square],['retangulo','Retangular',RectangleHorizontal],
  ['silhueta','Silhueta',Scan],['flor','Flor',Flower],['coracao','Coração',Heart]
];
const sizeOptions=[
  ['longest','Maior lado interno'],
  ['internal-width','Largura interna'],['internal-height','Altura interna'],
  ['external-width','Largura externa na ponta'],['external-height','Altura externa na ponta']
];
const millimeters=new Intl.NumberFormat('pt-BR',{maximumFractionDigits:1});
const safeFilename=(title)=>title.normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9]+/gi,'-').replace(/^-+|-+$/g,'').toLowerCase() || 'meu-kit';
function saveBlob(bytes,filename,mime){
  const url=URL.createObjectURL(new Blob([bytes],{type:mime}));
  const link=document.createElement('a');
  link.href=url;link.download=filename;
  document.body.appendChild(link);link.click();link.remove();
  setTimeout(()=>URL.revokeObjectURL(url),15000);
}

export function Editor({generator, art, setArt, settings, setSettings, result, pending, modelError,
  generate, dirty, openSave, projectName, notify, canExport=false, openPlans, embedded=false}){
  const [tab,setTab]=useState('medidas');
  const [view,setView]=useState('kit');
  const [threshold,setThreshold]=useState(145);
  const [negative,setNegative]=useState(false);
  const [reading,setReading]=useState(false);
  const [artError,setArtError]=useState('');
  const [inputError,setInputError]=useState('');
  const [drag,setDrag]=useState(false);
  const [downloads,setDownloads]=useState(false);
  const [expanded,setExpanded]=useState(false);
  const [showBack,setShowBack]=useState(false);
  const file=useRef(null);
  const form=useRef(null);
  const controls=useRef(null);
  const request=useRef(0);
  const edit=(key)=>(value)=>{setInputError('');setSettings(old=>({...old,[key]:value}));};
  const thumb=art.thumbnail || thumbFromPaths(art.paths);
  const activePart=result?.parts.find(part=>part.id===view);
  const activeView=activePart?view:'kit';
  const rectangle=settings.form==='retangulo';
  const hasEngraving=activePart?Boolean(activePart.engravingDepth):result?.parts.some(part=>part.engravingDepth);
  const underside=Boolean(showBack&&hasEngraving);
  const partCount=result?.parts.length ?? generator.parts.length;
  const previewTabs=[['kit','Conjunto'],...(result?.parts.map(part=>[part.id,part.label]) ?? generator.parts.map(part=>[part.id,part.name]))];
  const validResult=Boolean(result?.parts.length && !dirty && !pending && !modelError);
  const previewMatchesBorder=result && result.stampBorder===Boolean(settings.stampBorder) &&
    result.removeArtRim===Boolean(settings.removeArtRim);

  function apply(nextSettings){
    const field=Array.from(form.current.elements).find(element=>element.willValidate && !element.validity.valid &&
      (nextSettings.stampBorder || !element.closest('[data-stamp-border]')));
    if(field){
      const region=field.closest('.fields');
      if(region){
        setTab(region.dataset.section);
        requestAnimationFrame(()=>field.reportValidity());
      }
      setInputError('Revise as medidas indicadas para gerar as peças.');
      return;
    }
    if(nextSettings.tip>nextSettings.wall || nextSettings.chamfer>nextSettings.wallHeight-0.8){
      setTab('peca');
      setInputError(nextSettings.tip>nextSettings.wall?'A ponta precisa ser igual ou mais fina que a lâmina.':'Reduza o chanfro para manter a base do cortador.');
      return;
    }
    setInputError('');
    generate(nextSettings);
  }
  function submit(event){
    event.preventDefault();
    apply(settings);
  }
  function changeStampOutline(key,value){
    const nextSettings={...settings,[key]:value};
    setSettings(()=>nextSettings);
    if(!reading&&!artError)apply(nextSettings);
  }
  async function importImage(selected){
    if(!selected)return;
    const action=++request.current;
    setReading(true);setArtError('');
    try{
      const loaded=await readArt(selected);
      const paths=traceArt(loaded.pixels,145,false);
      if(action!==request.current)return;
      setArt({...loaded,paths});setThreshold(145);setNegative(false);
    }catch(error){if(action===request.current)setArtError(error.message);}
    finally{if(action===request.current)setReading(false);}
  }
  function adjustImage(level,invert){
    setThreshold(level);setNegative(invert);
    if(!art.pixels)return;
    try{
      const paths=traceArt(art.pixels,level,invert);
      setArt({...art,paths});setArtError('');
    }catch(error){setArtError(error.message);}
  }
  function resetArt(){
    ++request.current;setReading(false);setArt(exampleArt);setArtError('');setThreshold(145);setNegative(false);
  }
  function download(part=null){
    if(!validResult||!canExport)return;
    const name=safeFilename(projectName || art.name);
    if(part){
      const item=result.parts.find(p=>p.id===part);
      saveBlob(binarySTL(item),name+'-'+part+'.stl','model/stl');
    }else{
      const entries=Object.fromEntries(result.parts.map(p=>[name+'-'+p.id+'.stl',binarySTL(p)]));
      saveBlob(zipSync(entries,{level:4}),name+'-modelos.zip','application/zip');
    }
    setDownloads(false);
    notify(part?'STL preparado para baixar.':`Os ${partCount} STLs estão no ZIP.`);
  }
  useEffect(()=>{
    if(!expanded && !downloads)return;
    const close=(event)=>{if(event.key==='Escape'){setExpanded(false);setDownloads(false);}};
    window.addEventListener('keydown',close);
    return ()=>window.removeEventListener('keydown',close);
  },[expanded,downloads]);
  const number=(key,label,min,max,step,help)=>(
    <NumberField label={label} value={settings[key]} min={min} max={max} step={step} onChange={edit(key)} help={help}/>
  );
  const sizedField=(key,label,dimensions,help)=>number(key,label,dimensions[key].min,dimensions[key].max,0.1,help);

  return <>
    {!embedded&&<section className="hero" aria-labelledby="hero-title">
      <img src={import.meta.env.BASE_URL+'studio-kit.webp'} className="hero-image" alt="Cortador, carimbo botânico e biscoito estampado" />
      <div className="hero-content">
        <span className="hero-tag"><Layers3 size={14}/> Estúdio de impressão 3D</span>
        <h1 id="hero-title">Da sua arte ao molde.</h1>
        <p>Crie cortadores e carimbos sob medida, prontos para imprimir em 3D.</p>
      </div>
    </section>}

    <div className="workspace-title">
      <div className="workspace-title-main"><div className="tool-icon"><Layers3 size={22}/></div>
        <div><h2>{generator.title}</h2><p>{projectName || generator.description}</p></div>
      </div>
      <button className="button outline save-button" type="button" onClick={openSave}><Bookmark size={17}/> Salvar projeto</button>
    </div>

    <div className="editor-grid">
      <form className="panel editor-panel" ref={form} noValidate onSubmit={submit}>
        <section className="art-section">
          <div className="panel-heading"><h3>Sua arte</h3>
            {art.example?<span className="minor-label">Exemplo</span>:
              <button className="text-button" type="button" onClick={resetArt}>Usar exemplo</button>}
          </div>
          <div className={'art-upload'+(drag?' is-dragging':'')} onDragOver={e=>{e.preventDefault();setDrag(true);}}
            onDragLeave={()=>setDrag(false)} onDrop={e=>{e.preventDefault();setDrag(false);importImage(e.dataTransfer.files[0]);}}>
            <input ref={file} className="sr-only" type="file" aria-label="Enviar imagem"
              accept=".png,.jpg,.jpeg,.webp,.svg,.gif" onChange={e=>{importImage(e.target.files[0]);e.target.value='';}} />
            <button className="art-button" type="button" disabled={reading} onClick={()=>file.current.click()}>
              <img src={thumb} alt="" />
              <span className="art-title"><strong>{reading?'Lendo a arte…':art.name}</strong><small>{art.example?'Clique ou arraste uma imagem':'Clique para trocar a imagem'}</small></span>
              {reading?<LoaderCircle size={19} className="spin"/>:<CloudUpload size={20}/>}
            </button>
          </div>
          <div className="art-formats">PNG, JPG, SVG, WebP ou GIF · até 10 MB</div>
          {artError&&<p className="form-error" role="alert">{artError}</p>}
        </section>
        <div className="settings-tabs" aria-label="Ajustes">
          <button type="button" className={tab==='medidas'?'selected':''} onClick={()=>setTab('medidas')}>Essencial</button>
          <button type="button" className={tab==='peca'?'selected':''} onClick={()=>setTab('peca')}>Peças</button>
          <button type="button" className={tab==='imagem'?'selected':''} onClick={()=>setTab('imagem')}>Imagem</button>
        </div>
        <div className="settings-content">
          <div className="fields" data-section="medidas" hidden={tab!=='medidas'}>
            <fieldset className="shape-fieldset">
              <legend>Formato do molde</legend>
              <div className="shape-grid">{formOptions.map(([id,name,Icon])=>
                <button key={id} type="button" aria-pressed={settings.form===id} className={settings.form===id?'selected':''} onClick={()=>edit('form')(id)}>
                  <Icon size={19}/><span>{name}</span></button>)}</div>
            </fieldset>
            <div className="field-grid">
              {rectangle?<>
                {sizedField('rectWidth','Largura interna',rectangleDimensions)}
                {sizedField('rectHeight','Altura interna',rectangleDimensions)}
              </>:<>
                {number('size','Tamanho',20,180,1)}
                {number('wallHeight','Altura da parede',5,24,0.1)}
              </>}
            </div>
            {rectangle?number('wallHeight','Altura da parede',5,24,0.1):
              <SelectField label="Referência do tamanho" value={settings.reference} options={sizeOptions} onChange={edit('reference')}/>}
            <div className="field-grid">
              {number('clearance','Folga de encaixe por lado',0.2,2.5,0.05)}
            </div>
            <Toggle label="Adicionar puxador" help="Imprima à parte e cole na borda do cortador." enabled={settings.pullHandle} onChange={value=>{if(!value&&view==='puxador')setView('kit');edit('pullHandle')(value);}}/>
            {settings.pullHandle&&<div className="field-grid">
              {sizedField('pullHandleDiameter','Diâmetro do puxador',pullHandleDimensions)}
              {sizedField('pullHandleHeight','Altura do puxador',pullHandleDimensions)}
            </div>}
          </div>
          <div className="fields" data-section="peca" hidden={tab!=='peca'}>
            <h4>Cortador</h4>
            <div className="field-grid">
              {number('wall','Espessura da lâmina',0.5,3,0.05)}
              {number('tip','Ponta da lâmina',0.25,1.2,0.05)}
              {number('chamfer','Altura do chanfro',0,5,0.1)}
            </div>
            <div className="field-grid margin-fields">
              {number('grip','Largura da aba externa',0,8,0.1,'Use 0 mm para remover a aba.')}
              {settings.grip>0&&number('gripHeight','Altura da aba externa',0.6,8,0.1)}
            </div>
            <h4>Carimbo</h4>
            <div className="field-grid margin-fields">
              {number('stampBase','Altura da base',1.2,12,0.1)}
              {number('relief','Altura da estampa (imagem)',0.4,8,0.1,settings.recessed?'Profundidade do desenho cavado.':'Altura do desenho acima da base.')}
            </div>
            {number('inset','Largura da margem do carimbo',0.8,20,0.1,settings.stampBorder?'Do desenho à parte interna da borda.':'Do desenho à borda externa da base.')}
            <Toggle label="Remover aro da imagem" help="Retira o aro que veio desenhado na arte." enabled={settings.removeArtRim} onChange={value=>changeStampOutline('removeArtRim',value)}/>
            <Toggle label="Adicionar borda ao carimbo" help="Cria um aro junto à borda da base." enabled={settings.stampBorder} onChange={value=>changeStampOutline('stampBorder',value)}/>
            <div className="field-grid margin-fields" hidden={!settings.stampBorder} data-stamp-border>
              {sizedField('stampBorderWidth','Largura do aro',stampBorderDimensions,'Espessura do contorno vista de cima.')}
              {sizedField('stampBorderHeight','Altura do aro',stampBorderDimensions,settings.recessed?'Profundidade do aro cavado.':'Altura do aro acima da base.')}
            </div>
            <Toggle label="Estampa cavada" help="O desenho fica em relevo no doce." enabled={settings.recessed} onChange={edit('recessed')}/>
            <h4>Nome AlphaFest</h4>
            <Toggle label="Gravar na aba do cortador" help="Na face oposta à lâmina." enabled={settings.brandCutter} onChange={edit('brandCutter')}/>
            <Toggle label="Gravar no verso do carimbo" help="Na face oposta à estampa." enabled={settings.brandStamp} onChange={edit('brandStamp')}/>
          </div>
          <div className="fields" data-section="imagem" hidden={tab!=='imagem'}>
            <Toggle label="Espelhar o carimbo" help="Mantém o texto legível na marca." enabled={settings.mirror} onChange={edit('mirror')}/>
            <div className="field-grid">
              {number('stroke','Espessura do traço',-1.5,2,0.05)}
              {number('smoothing','Simplificação',0,0.5,0.01)}
            </div>
            <p className="field-hint">Um ajuste positivo engrossa o traço. Um negativo afina.</p>
            {art.pixels&&<>
              <label className="range-field"><span>Contraste da arte <output>{threshold}</output></span>
                <input type="range" min="20" max="235" value={threshold} onChange={e=>adjustImage(Number(e.target.value),negative)}/>
              </label>
              <Toggle label="Inverter traço e fundo" enabled={negative} onChange={value=>adjustImage(threshold,value)}/>
            </>}
          </div>
          {inputError&&<p className="form-error settings-error" role="alert">{inputError}</p>}
        </div>
        <div className="editor-actions">
          <button className="button primary generate" disabled={pending || reading || Boolean(artError)} type="submit">
            {pending?<LoaderCircle size={17} className="spin"/>:<Sparkles size={17}/>}
            {pending?'Gerando modelos…':'Gerar modelos'}
          </button>
          <button type="button" className="icon-button bordered" title="Restaurar ajustes" aria-label="Restaurar ajustes" onClick={()=>{setInputError('');setSettings(()=>({...generator.defaults}));}}><RotateCcw size={17}/></button>
        </div>
      </form>

      <section className={'panel preview-panel'+(expanded?' preview-expanded':'')} aria-labelledby="preview-title">
        <div className="preview-header">
          <div className="panel-heading"><h3 id="preview-title">Prévia 3D</h3>
            {expanded&&<button className="icon-button" type="button" aria-label="Fechar tela ampliada" onClick={()=>setExpanded(false)}><X size={21}/></button>}
          </div>
          <div className="preview-tabs" aria-label="Peça para visualizar">
            {previewTabs.map(([id,name])=>
              <button type="button" key={id} aria-pressed={activeView===id} className={activeView===id?'selected':''} onClick={()=>setView(id)}>{name}</button>)}
          </div>
        </div>
        <div className="model-stage">
          <Viewport parts={previewMatchesBorder?result.parts:null} view={activeView} controls={controls} busy={pending} underside={underside}/>
          <div className="stage-label"><span/>{activePart?.label || (partCount===3?'Cortador, carimbo e puxador':'Cortador e carimbo')}</div>
          {!previewMatchesBorder&&<div className="stage-empty" role="status">
            {pending?<LoaderCircle className="spin" size={25}/>:<ImagePlus size={30}/>}
            <span>{pending?'Preparando a prévia…':'Gere os modelos para visualizar.'}</span>
          </div>}
          <div className="stage-controls">
            {hasEngraving&&<button type="button" title="Ver verso" aria-label="Ver verso" aria-pressed={underside} onClick={()=>setShowBack(!showBack)}><FlipVertical size={17}/></button>}
            <button type="button" title="Ampliar prévia" aria-label="Ampliar prévia" onClick={()=>setExpanded(!expanded)}><Expand size={17}/></button>
            <button type="button" title="Aproximar" aria-label="Aproximar" onClick={()=>controls.current?.zoom(1.2)}><Plus size={18}/></button>
            <button type="button" title="Afastar" aria-label="Afastar" onClick={()=>controls.current?.zoom(1/1.2)}><Minus size={18}/></button>
            <button type="button" title="Restaurar câmera" aria-label="Restaurar câmera" onClick={()=>controls.current?.reset()}><RotateCcw size={16}/></button>
          </div>
        </div>
        {(modelError || result?.warnings.length>0 || dirty&&result)&&<div className={'preview-note'+(modelError?' is-error':'')} role={modelError?'alert':'status'}>
          <TriangleAlert size={16}/><span>{modelError || (dirty?'Gere novamente para aplicar os ajustes.':result.warnings.join(' '))}</span>
        </div>}
        <div className="preview-footer">
          <div className="preview-info">
            {validResult?<><span className="check-chip"><Check size={15}/></span><div><strong>{activePart?activePart.label:`${partCount} peças prontas`}</strong><small>
              {activePart?[activePart.width,activePart.depth,activePart.height].map(n=>millimeters.format(n)).join(' × ')+' mm':canExport?'Arquivos STL em milímetros':'Prévia dos modelos em milímetros'}
            </small></div></>:<><SlidersHorizontal size={20}/><div><strong>{pending?'Geração em andamento':'Ajustes do projeto'}</strong><small>{pending?'Montando a geometria':'Aplique as medidas para atualizar a prévia'}</small></div></>}
          </div>
          {canExport?<div className="download-wrap">
            <button disabled={!validResult} className="button outline download-main" onClick={()=>setDownloads(!downloads)} aria-expanded={downloads} type="button">
              <Download size={17}/> Baixar arquivos <ChevronDown size={15}/>
            </button>
            {downloads&&validResult&&<div className="download-menu">
              <button type="button" onClick={()=>download()}><ArrowDownToLine size={16}/> {partCount===2?'Ambos os STLs em ZIP':'Todos os STLs em ZIP'}</button>
              {result.parts.map(part=><button key={part.id} type="button" onClick={()=>download(part.id)}><Download size={16}/> {part.label} · STL</button>)}
            </div>}
          </div>:<button className="button outline download-main" type="button" onClick={openPlans}>
            <LockKeyhole size={16}/> Downloads no Studio
          </button>}
        </div>
      </section>
    </div>
  </>;
}
