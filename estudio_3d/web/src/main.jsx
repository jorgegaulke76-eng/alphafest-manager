import React, { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import {
  ArrowDownToLine, ArrowRight, Bookmark, Check, ChevronRight, CircleHelp, Cloud, CreditCard,
  FolderOpen, Layers3, LayoutGrid, LoaderCircle, LogOut, Plus, Sparkles, UserRound, X
} from 'lucide-react';
import { Editor } from './Editor.jsx';
import { exampleArt, thumbFromPaths } from './art.js';
import { defaultGenerator, generators } from './generators.js';
import studioCSS from './style.css?inline';
import siteCSS from './site.css?inline';

const hostElement=document.getElementById('alphafest-studio-root');
const integrated=Boolean(hostElement);
const apiPath=integrated?hostElement.dataset.apiPath || '':'/api';
const routeHashes={'/':'','/projetos':'#projetos','/planos':'#planos',...(apiPath?{'/conta':'#conta'}:{})};
const currentLocation=()=>integrated
  ? Object.keys(routeHashes).find(path=>routeHashes[path]===window.location.hash) || '/'
  : window.location.pathname;
const pageHref=(path)=>integrated?location.pathname+(routeHashes[path] || ''):path;
const libraryKey='alphafest-studio-projects-v1';
const routes=[
  ['/', 'Editor 3D', LayoutGrid],['/projetos','Meus projetos',FolderOpen],['/planos','Planos',CreditCard]
];
const formatter=new Intl.NumberFormat('pt-BR',{style:'currency',currency:'BRL'});
const money=(cents)=>formatter.format(cents/100);
const selectedPath=(value)=>routes.some(([path])=>path===value)||value==='/conta'?value:'/';
const newDraft=()=>({generator:defaultGenerator.id,settings:{...defaultGenerator.defaults},art:exampleArt,project:null});
const readProjects=()=>{
  try{ const entries=JSON.parse(localStorage.getItem(libraryKey)||'[]');return Array.isArray(entries)?entries:[]; }
  catch{return [];}
};
async function api(path,method='GET',body) {
  if(!apiPath)throw new Error('As contas do Estúdio ainda estão em preparação.');
  const response=await fetch(apiPath+path,{
    method,headers:method==='GET'?{}:{'Content-Type':'application/json','X-Studio-Request':'1'},
    ...(body===undefined?{}:{body:JSON.stringify(body)})
  });
  const data=await response.json().catch(()=>({}));
  if(!response.ok) throw new Error(data.error || 'Não foi possível conectar ao estúdio.');
  return data;
}
const modelKeyFor=(draft)=>JSON.stringify([draft.generator,draft.settings,draft.art.paths,draft.art.example===true]);

function Dialog({title,onClose,children}){
  const modal=useRef(null);
  useEffect(()=>{
    modal.current.showModal();
    return ()=>modal.current?.close();
  },[]);
  return <dialog className="dialog" ref={modal} onCancel={e=>{e.preventDefault();onClose();}}
    onClick={e=>{if(e.target===e.currentTarget)onClose();}}>
    <div className="dialog-body">
      <div className="panel-heading"><h2>{title}</h2>
        <button className="icon-button" type="button" aria-label="Fechar" onClick={onClose}><X size={21}/></button>
      </div>{children}
    </div>
  </dialog>;
}

function SignIn({initial,onClose,onSuccess,onForgot}){
  const [mode,setMode]=useState(initial);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState('');
  async function submit(e){
    e.preventDefault();setBusy(true);setError('');
    const inputs=Object.fromEntries(new FormData(e.currentTarget));
    try{
      const result=await api('/account/'+mode,'POST',inputs);
      onSuccess(result.account);
    }catch(err){setError(err.message);}
    finally{setBusy(false);}
  }
  return <Dialog title={mode==='register'?'Criar conta':'Entrar no estúdio'} onClose={onClose}>
    <form className="dialog-form" onSubmit={submit}>
      {mode==='register'&&<label className="field"><span>Nome</span><input name="name" autoComplete="name" required maxLength={80} minLength={2}/></label>}
      <label className="field"><span>E-mail</span><input name="email" type="email" autoComplete="email" required maxLength={254}/></label>
      <label className="field"><span>Senha</span><input name="password" type="password" minLength={mode==='register'?10:1}
        autoComplete={mode==='register'?'new-password':'current-password'} required maxLength={128}/></label>
      {mode==='register'&&<p className="field-hint">Use pelo menos 10 caracteres.</p>}
      {error&&<p className="form-error" role="alert">{error}</p>}
      <button type="submit" className="button primary" disabled={busy}>{busy&&<LoaderCircle size={17} className="spin"/>}{mode==='register'?'Criar conta':'Entrar'}</button>
      {mode==='login'&&<button className="text-button" type="button" onClick={onForgot}>Esqueci minha senha</button>}
      <button className="text-button" type="button" onClick={()=>{setMode(mode==='register'?'login':'register');setError('');}}>
        {mode==='register'?'Já tenho conta':'Criar uma conta'}
      </button>
    </form>
  </Dialog>;
}

function PasswordRecovery({token,onClose,onDone}){
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState('');
  const [message,setMessage]=useState('');
  async function submit(e){
    e.preventDefault();setBusy(true);setError('');
    const inputs=Object.fromEntries(new FormData(e.currentTarget));
    try{
      if(token){
        await api('/account/reset-password','POST',{token,password:inputs.password});
        onDone();setMessage('Senha redefinida. Entre com a nova senha.');
      }else{
        const response=await api('/account/forgot-password','POST',{email:inputs.email});
        setMessage(response.message);
      }
    }catch(err){setError(err.message);}
    finally{setBusy(false);}
  }
  return <Dialog title={token?'Redefinir senha':'Recuperar senha'} onClose={onClose}>
    {message?<div className="dialog-form"><p role="status">{message}</p><button className="button primary" type="button" onClick={onClose}>Voltar ao login</button></div>:
    <form className="dialog-form" onSubmit={submit}>
      {token?<label className="field"><span>Nova senha</span><input name="password" type="password" autoComplete="new-password" minLength={10} maxLength={128} required/></label>:
      <label className="field"><span>E-mail cadastrado</span><input name="email" type="email" autoComplete="email" maxLength={254} required/></label>}
      {token&&<p className="field-hint">Use pelo menos 10 caracteres.</p>}
      {error&&<p className="form-error" role="alert">{error}</p>}
      <button type="submit" className="button primary" disabled={busy}>{busy&&<LoaderCircle size={17} className="spin"/>}{token?'Salvar nova senha':'Enviar link de recuperação'}</button>
    </form>}
  </Dialog>;
}

function SaveDialog({draft,account,onClose,onSave}){
  const [name,setName]=useState(draft.project?.name || draft.art.name);
  const [destination,setDestination]=useState(draft.project?.cloud?'cloud':'local');
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState('');
  async function submit(e){
    e.preventDefault();setBusy(true);setError('');
    try{await onSave(name.trim(),destination);}
    catch(err){setError(err.message);}
    finally{setBusy(false);}
  }
  return <Dialog title="Salvar projeto" onClose={onClose}>
    <form className="dialog-form" onSubmit={submit}>
      <label className="field"><span>Nome do projeto</span><input value={name} maxLength={80} required onChange={e=>setName(e.target.value)} autoFocus/></label>
      {account?.plan==='studio'?
        <label className="field"><span>Onde salvar</span><select value={destination} onChange={e=>setDestination(e.target.value)}><option value="local">Neste navegador</option><option value="cloud">Na minha conta</option></select></label>:
        <p className="field-hint">A arte e os ajustes serão salvos neste navegador.</p>}
      {error&&<p className="form-error" role="alert">{error}</p>}
      <button className="button primary" type="submit" disabled={!name.trim() || busy}>{busy?<LoaderCircle size={17} className="spin"/>:<Bookmark size={17}/>} Salvar projeto</button>
    </form>
  </Dialog>;
}

function Projects({local,cloud,busy,problem,newProject,openProject,removeProject}){
  const all=[...local,...cloud].sort((a,b)=>b.updated.localeCompare(a.updated));
  return <>
    <div className="page-heading"><div><h1>Meus projetos</h1><p>Reabra uma arte com as mesmas medidas e ajustes de impressão.</p></div>
      <button type="button" className="button primary" onClick={newProject}><Plus size={19}/> Novo projeto</button>
    </div>
    {problem&&<p className="form-error" role="alert">{problem}</p>}
    {busy&&<p className="loading-line"><LoaderCircle size={17} className="spin"/> Buscando seus projetos na conta…</p>}
    {all.length===0&&!busy&&<div className="empty-panel panel"><span className="tool-icon"><FolderOpen size={25}/></span>
      <h2>Seus projetos aparecem aqui</h2><p>Salve uma arte no editor para voltar a ela quando precisar.</p>
      <button type="button" className="button primary" onClick={newProject}>Abrir editor <ArrowRight size={17}/></button>
    </div>}
    <div className="project-grid">{all.map(project=><article className="panel project-card" key={project.id}>
      <div className="project-thumb"><img alt="" src={thumbFromPaths(project.content.paths)}/></div>
      <div className="project-body"><span className="minor-label">{project.cloud?'Na sua conta':'Neste navegador'}</span>
        <h2>{project.name}</h2><p>{generators[project.content.generator]?.title || 'Projeto 3D'} · {project.content.settings.form==='retangulo'
          ? `${project.content.settings.rectWidth} × ${project.content.settings.rectHeight} mm`
          : `${project.content.settings.size} mm`}</p>
        <div className="project-actions"><button type="button" className="button outline" onClick={()=>openProject(project)}>Abrir projeto</button>
          <button type="button" className="text-button delete-button" onClick={()=>removeProject(project)}>Excluir</button></div>
      </div>
    </article>)}</div>
  </>;
}

function Plans({billing,account,signUp,checkout,navigate}){
  const [cadence,setCadence]=useState('month');
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState('');
  const sample=billing?.enabled!==true;
  const amount=billing?.amounts?.[cadence] ?? (cadence==='year'?39900:3990);
  async function choose(){
    setError('');
    if(!account){signUp();return;}
    setBusy(true);
    try{ await checkout(cadence); }
    catch(err){setError(err.message);}
    finally{setBusy(false);}
  }
  return <>
    <div className="page-heading plan-heading"><div><h1>Planos do Estúdio</h1>
      <p>Crie seus moldes e escolha como quer guardar seus projetos.</p></div></div>
    <div className="plan-period preview-tabs" aria-label="Periodicidade">
      <button type="button" className={cadence==='month'?'selected':''} aria-pressed={cadence==='month'} onClick={()=>setCadence('month')}>Mensal</button>
      <button type="button" className={cadence==='year'?'selected':''} aria-pressed={cadence==='year'} onClick={()=>setCadence('year')}>Anual</button>
    </div>
    {sample&&<p className="billing-note">O plano Grátis já está disponível. A assinatura do Studio está em preparação.</p>}
    <div className="plans-grid">
      <article className="panel plan-card">
        <span className="tool-icon"><Layers3 size={23}/></span><h2>Grátis</h2>
        <p>Para criar seus modelos e conferir a prévia em 3D.</p>
        <div className="price"><strong>{money(0)}</strong><span>/ mês</span></div>
        <ul>{['Gerador Cortador + Carimbo','Prévia para conferir cada peça','Projetos salvos neste navegador'].map(item=><li key={item}><Check size={17}/>{item}</li>)}</ul>
        <button type="button" className="button outline" onClick={()=>navigate('/')}>Usar o editor <ArrowRight size={16}/></button>
      </article>
      <article className="panel plan-card studio-plan">
        <span className="tool-icon"><Sparkles size={23}/></span><h2>Studio</h2>
        <p>Para baixar arquivos de impressão e guardar seus projetos na conta.</p>
        <div className="price"><strong>{money(amount)}</strong><span>/ {cadence==='month'?'mês':'ano'}</span></div>
        <ul>{['Tudo do plano Grátis','STLs individuais e download em ZIP','Até 100 projetos na conta','Sincronização entre dispositivos','Gerenciamento online da assinatura'].map(item=><li key={item}><Check size={17}/>{item}</li>)}</ul>
        {sample?<button type="button" className="button primary" disabled>Em preparação</button>:
          account?.plan==='studio'?<button type="button" className="button outline" onClick={()=>navigate('/conta')}>Gerenciar assinatura</button>:
          <button type="button" disabled={busy} className="button primary" onClick={choose}>{busy?<LoaderCircle className="spin" size={17}/>:<CreditCard size={17}/>} Assinar Studio</button>}
        {error&&<p className="form-error" role="alert">{error}</p>}
      </article>
    </div>
  </>;
}

function Account({account,auth,signOut,portal,navigate}){
  const [error,setError]=useState('');
  const [busy,setBusy]=useState(false);
  if(!account) return <div className="empty-panel panel account-empty"><span className="tool-icon"><UserRound size={23}/></span>
    <h1>Sua conta</h1><p>Entre para acessar sua assinatura e seus projetos na conta.</p>
    <button className="button primary" onClick={()=>auth('login')}>Entrar</button><button className="text-button" onClick={()=>auth('register')}>Criar conta</button>
  </div>;
  async function run(action){
    setBusy(true);setError('');
    try{await action();}catch(err){setError(err.message);}finally{setBusy(false);}
  }
  return <>
    <div className="page-heading"><div><h1>Sua conta</h1><p>Perfil e assinatura do Estúdio AlphaFest.</p></div></div>
    <section className="panel account-card">
      <div className="workspace-title-main"><span className="tool-icon"><UserRound size={21}/></span>
        <div><h2>{account.name}</h2><p>{account.email}</p></div></div>
      <div className="account-plan"><span>Plano atual</span><strong>{account.plan==='studio'?'Studio':'Grátis'}</strong></div>
      {new URLSearchParams(window.location.search).get('assinatura')==='processando'&&account.plan!=='studio'&&
        <p className="field-hint">Aguardando a confirmação do pagamento. Atualize em alguns instantes.</p>}
      <div className="account-actions">
        {account.billingAccount?<button className="button primary" disabled={busy} onClick={()=>run(portal)}><CreditCard size={17}/> Gerenciar assinatura</button>:
          <button className="button outline" type="button" onClick={()=>navigate('/planos')}>Ver planos</button>}
        <button className="button outline" disabled={busy} onClick={()=>run(signOut)}><LogOut size={17}/> Sair</button>
      </div>
      {error&&<p className="form-error" role="alert">{error}</p>}
    </section>
  </>;
}

function App(){
  const [page,setPage]=useState(selectedPath(currentLocation()));
  const [draft,setDraft]=useState(newDraft);
  const [result,setResult]=useState(null);
  const [pending,setPending]=useState(true);
  const [modelError,setModelError]=useState('');
  const [local,setLocal]=useState(readProjects);
  const [cloud,setCloud]=useState([]);
  const [projectLoading,setProjectLoading]=useState(false);
  const [projectError,setProjectError]=useState('');
  const [account,setAccount]=useState(null);
  const [billing,setBilling]=useState(null);
  const [auth,setAuth]=useState('');
  const [recovery,setRecovery]=useState(()=>{
    const token=new URLSearchParams(window.location.search).get('redefinir');
    if(!token)return null;
    const url=new URL(window.location.href);
    url.searchParams.delete('redefinir');
    window.history.replaceState({},'',url.pathname+url.search+url.hash);
    return {token};
  });
  const [modal,setModal]=useState(null);
  const [toast,setToast]=useState('');
  const worker=useRef(null);
  const latest=useRef(0);
  const timer=useRef(null);
  const notifyTimer=useRef(null);
  const activeDraft=useRef(draft);
  activeDraft.current=draft;
  const stateKey=modelKeyFor(draft);
  const dirty=result?.key!==stateKey;

  function notify(message){
    window.clearTimeout(notifyTimer.current);
    setToast(message);
    notifyTimer.current=window.setTimeout(()=>setToast(''),3600);
  }
  function navigate(path){
    if(currentLocation()!==path)window.history.pushState({},'',pageHref(path));
    setPage(path);
    if(integrated) hostElement.scrollIntoView({block:'start'});
    else window.scrollTo(0,0);
  }
  function generate(next=activeDraft.current){
    if(!worker.current)return;
    const id=++latest.current;
    window.clearTimeout(timer.current);
    setModelError('');setPending(true);
    worker.current.postMessage({id,generator:next.generator,paths:next.art.paths,example:next.art.example===true,settings:next.settings,key:modelKeyFor(next)});
    timer.current=window.setTimeout(()=>{
      latest.current++;
      setPending(false);setModelError('O desenho demorou para processar. Simplifique a arte e tente novamente.');
    },25000);
  }

  useEffect(()=>{
    const pop=()=>setPage(selectedPath(currentLocation()));
    window.addEventListener('popstate',pop);
    const task=new Worker(new URL('./model-worker.js',import.meta.url),{type:'module'});
    worker.current=task;
    task.onmessage=({data})=>{
      if(data.id!==latest.current)return;
      window.clearTimeout(timer.current);
      if(data.error)setModelError(data.error);
      else setResult(data);
      setPending(false);
    };
    task.onerror=()=>{
      window.clearTimeout(timer.current);setPending(false);
      setModelError('O gerador não pôde iniciar. Recarregue a página para tentar novamente.');
    };
    generate(activeDraft.current);
    return ()=>{
      window.removeEventListener('popstate',pop);
      window.clearTimeout(timer.current);window.clearTimeout(notifyTimer.current);
      task.terminate();worker.current=null;
    };
  },[]);
  useEffect(()=>{if(apiPath)api('/session').then(data=>setAccount(data.account)).catch(()=>{});},[]);
  useEffect(()=>{
    if(!apiPath||page!=='planos')return;
    api('/billing/plans').then(setBilling).catch(()=>setBilling({enabled:false}));
  },[page]);
  useEffect(()=>{
    if(page!=='projetos' || !account){setCloud([]);setProjectLoading(false);return;}
    let current=true;
    setProjectLoading(true);setProjectError('');
    api('/projects').then(response=>{if(current)setCloud(response.projects.map(v=>({...v,cloud:true})));})
      .catch(error=>{if(current)setProjectError(error.message);})
      .finally(()=>{if(current)setProjectLoading(false);});
    return ()=>{current=false;};
  },[page,account]);

  function newProject(){
    const next=newDraft();
    setDraft(next);generate(next);navigate('/');
  }
  function openProject(project){
    const content=project.content;
    const generator=generators[content.generator];
    if(!generator){notify('Este gerador ainda não está disponível.');return;}
    const settings={...generator.defaults,...content.settings};
    if(content.settings.stampBorder && content.settings.stampBorderHeight===undefined) {
      settings.stampBorderHeight=settings.relief;
    }
    const next={
      generator:generator.id,settings,
      art:{name:content.artName,paths:content.paths,example:content.example},project
    };
    setDraft(next);generate(next);navigate('/');
  }
  async function saveProject(name,destination){
    const cloudSave=destination==='cloud';
    const sameStore=draft.project && Boolean(draft.project.cloud)===cloudSave;
    const content={
      generator:draft.generator,settings:draft.settings,artName:draft.art.name,paths:draft.art.paths,example:draft.art.example===true
    };
    let project;
    if(cloudSave){
      const item=await api('/projects','POST',{id:sameStore?draft.project.id:undefined,name,content});
      project={...item,content,cloud:true};
    }else{
      const id=sameStore?draft.project.id:crypto.randomUUID();
      project={id,name,content,updated:new Date().toISOString(),cloud:false};
      const updated=[project,...local.filter(item=>item.id!==id)];
      try{localStorage.setItem(libraryKey,JSON.stringify(updated));}
      catch{throw new Error('O armazenamento do navegador está cheio. Exclua um projeto ou salve na sua conta.');}
      setLocal(updated);
    }
    setDraft(previous=>({...previous,project}));setModal(null);notify('Projeto salvo.');
  }
  async function removeProject(project){
    if(project.cloud){
      await api('/projects/'+project.id,'DELETE');setCloud(list=>list.filter(item=>item.id!==project.id));
    }else{
      const updated=local.filter(item=>item.id!==project.id);
      localStorage.setItem(libraryKey,JSON.stringify(updated));setLocal(updated);
    }
    if(draft.project?.id===project.id)setDraft(previous=>({...previous,project:null}));
    setModal(null);notify('Projeto excluído.');
  }

  return <div className={'app-shell'+(integrated?' studio-integrated':'')}>
    <aside className="sidebar">
      <a className="brand" href={pageHref('/')} onClick={e=>{e.preventDefault();navigate('/');}} aria-label="AlphaFest Studio 3D">
        <span className="brand-mark"><Layers3 size={23} strokeWidth={2.15}/></span>
        <span><strong>AlphaFest</strong><small>STUDIO 3D</small></span>
      </a>
      <nav aria-label="Navegação principal">
        {routes.map(([path,label,Icon])=>
          <a className={page===path?'active':''} key={path} href={pageHref(path)} aria-label={label} aria-current={page===path?'page':undefined}
            onClick={e=>{e.preventDefault();navigate(path);}}><Icon size={19}/><span>{label}</span>{page===path&&<ChevronRight className="nav-chevron" size={15}/>}</a>
        )}
      </nav>
      {integrated?<div className="integrated-actions">
        {apiPath&&<button type="button" className="button outline account-link" onClick={()=>account?navigate('/conta'):setAuth('login')}><UserRound size={16}/>{account?'Minha conta':'Entrar'}</button>}
        <button type="button" className="sidebar-help integrated-help" aria-label="Como usar" onClick={()=>setModal({type:'help'})}><CircleHelp size={18}/> Como usar</button>
      </div>:<div className="sidebar-bottom">
        <div className="sidebar-plan"><div className="sidebar-plan-icon"><Sparkles size={17}/></div>
          <div><strong>Plano {account?.plan==='studio'?'Studio':'Grátis'}</strong><button type="button" className="text-button" onClick={()=>navigate('/planos')}>Ver planos <ArrowRight size={13}/></button></div>
        </div>
        <button type="button" className="sidebar-help" onClick={()=>setModal({type:'help'})}><CircleHelp size={18}/> Como usar</button>
      </div>}
    </aside>
    <div className="main-shell">
      {!integrated&&<header className="topbar">
        <div className="topbar-label"><span>Estúdio</span><ChevronRight size={14}/><strong>{routes.find(([path])=>path===page)?.[1] || 'Conta'}</strong></div>
        <button type="button" className="button outline account-link" onClick={()=>account?navigate('/conta'):setAuth('login')}><UserRound size={17}/>{account?'Minha conta':'Entrar'}</button>
      </header>}
      <div className="main-content">
        {page==='/'&&<Editor generator={generators[draft.generator]} settings={draft.settings}
          setSettings={update=>setDraft(old=>({...old,settings:update(old.settings)}))}
          art={draft.art} setArt={art=>setDraft(old=>({...old,art}))} result={result} pending={pending} embedded={integrated}
          modelError={modelError} dirty={dirty} generate={settings=>generate({...draft,settings})}
          openSave={()=>setModal({type:'save'})} projectName={draft.project?.name} notify={notify}
          canExport={account?.plan==='studio'} openPlans={()=>navigate('/planos')}/>}
        {page==='/projetos'&&<Projects local={local} cloud={cloud} busy={projectLoading} problem={projectError} newProject={newProject} openProject={openProject} removeProject={project=>setModal({type:'delete',project})}/>}
        {page==='/planos'&&<Plans billing={billing} account={account} signUp={()=>setAuth('register')} checkout={async cadence=>{window.location.assign((await api('/billing/checkout','POST',{cadence})).url);}} navigate={navigate}/>}
        {page==='/conta'&&<Account account={account} auth={setAuth} signOut={async()=>{await api('/account/logout','POST',{});setAccount(null);navigate('/');notify('Sessão encerrada.');}}
          portal={async()=>{window.location.assign((await api('/billing/portal','POST',{})).url);}} navigate={navigate}/>}
        {!integrated&&<footer className="main-footer">AlphaFest Studio 3D</footer>}
      </div>
    </div>
    {auth&&<SignIn initial={auth} onClose={()=>setAuth('')} onSuccess={member=>{setAccount(member);setAuth('');notify('Você entrou no estúdio.');}} onForgot={()=>{setAuth('');setRecovery({token:null});}}/>}
    {recovery&&<PasswordRecovery token={recovery.token} onClose={()=>{setRecovery(null);setAuth('login');}} onDone={()=>{setAccount(null);}}/>}
    {modal?.type==='save'&&<SaveDialog draft={draft} account={account} onClose={()=>setModal(null)} onSave={saveProject}/>}
    {modal?.type==='delete'&&<Dialog title="Excluir projeto" onClose={()=>setModal(null)}>
      <p>Excluir “{modal.project.name}” da sua biblioteca?</p>
      <div className="dialog-actions"><button type="button" className="button outline" onClick={()=>setModal(null)}>Cancelar</button>
        <button type="button" className="button danger" onClick={()=>removeProject(modal.project).catch(error=>notify(error.message))}>Excluir projeto</button></div>
    </Dialog>}
    {modal?.type==='help'&&<Dialog title="Do desenho ao molde" onClose={()=>setModal(null)}>
      <ol className="help-list"><li>Envie uma arte ou comece pelo exemplo.</li><li>Escolha o formato, o tamanho e a folga do carimbo.</li><li>Gere o conjunto e gire a prévia para conferir as peças.</li><li>Com o plano Studio, baixe os STLs e importe no seu fatiador em milímetros.</li></ol>
      <p className="field-hint"><Cloud size={15}/> Os projetos grátis são salvos neste navegador.</p>
      {integrated&&<p><a className="text-button" href="/assets/estudio-3d/licencas.txt">Licenças do editor</a></p>}
    </Dialog>}
    {toast&&<div className="toast" role="status"><Check size={18}/>{toast}</div>}
  </div>;
}

const documentRoot=hostElement ? hostElement.attachShadow({mode:'open'}) : document.head;
const style=document.createElement('style');
style.textContent=integrated ? studioCSS.replace(':root {',':host {')+'\n'+siteCSS : studioCSS;
documentRoot.append(style);
const target=integrated?document.createElement('div'):document.getElementById('root');
if(integrated)documentRoot.append(target);
createRoot(target).render(<App/>);
