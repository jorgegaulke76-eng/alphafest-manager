import {thermoStudio} from './termo.mjs';
import {glyphs,notices} from './fontes.mjs';
import {studioModelWorker,studioProducts} from './ejetor.mjs';
import {browserRequest,channel,identify} from './metricas.mjs';
import {header,headerStyle,PLANS} from './navegacao.mjs';
async function studioCanExport(request,env,includeProjects=false){
 try {
  const cookie=request.headers.get('Cookie')||'';
  const m=cookie.match(/(?:^|;\s*)afstudio_session=([a-f0-9]{64})(?:;|$)/);
  if(!m)return false;
  const input=new TextEncoder().encode(m[1]);
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',input))).map(v=>v.toString(16).padStart(2,'0')).join('');
  const sql="SELECT CASE WHEN (e.access_level='lifetime' AND e.revoked_at IS NULL) OR EXISTS(SELECT 1 FROM studio_subscriptions sub JOIN studio_price_map prices ON sub.stripe_price_id=prices.stripe_price_id AND prices.active=1 WHERE sub.user_id=u.id AND sub.status IN ('active','trialing') AND sub.current_period_end IS NOT NULL AND strftime('%s',sub.current_period_end)>strftime('%s','now')) OR EXISTS(SELECT 1 FROM studio_weekly_passes wp WHERE wp.user_id=u.id AND wp.status='active' AND wp.expires_at>strftime('%s','now')) OR EXISTS(SELECT 1 FROM studio_mp_valid_access mp WHERE mp.user_id=u.id) THEN 1 ELSE 0 END AS can_export,u.id FROM studio_sessions ss JOIN studio_users u ON u.id=ss.user_id LEFT JOIN studio_entitlements e ON e.user_id=u.id WHERE ss.session_hash=? AND ss.expires_at>? AND u.email_verified_at IS NOT NULL LIMIT 1";
  const row=await env.STUDIO_DB.prepare(sql).bind(hash,Math.floor(Date.now()/1000)).first();
  if(row?.can_export===1)return true;
  if(!row||!includeProjects)return false;
  const grants=await env.STUDIO_DB.prepare('SELECT project_id,artwork_hash,ends_at FROM studio_mp_project_access WHERE user_id=?').bind(row.id).all();
  return grants.results.length?grants.results:false;
 } catch(error) {
  console.error('studio-export-entitlement-error',error?.name||'unknown');
  return false;
 }
}

// Ensaio privado. A permissão de exportação continua sendo verificada separadamente.
async function thermoAdmin(request,env){
 const session=(request.headers.get('Cookie')||'').match(/(?:^|;\s*)afstudio_session=([a-f0-9]{64})(?:;|$)/);
 if(!session)return false;
 try{
  const bytes=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(session[1]));
  const key=Array.from(new Uint8Array(bytes),v=>v.toString(16).padStart(2,'0')).join('');
  return !!await env.STUDIO_DB.prepare(`SELECT 1 FROM studio_sessions s
   JOIN studio_admins a ON a.user_id=s.user_id JOIN studio_users u ON u.id=s.user_id
   WHERE s.session_hash=? AND s.expires_at>unixepoch() AND u.email_verified_at IS NOT NULL`).bind(key).first();
 }catch{return false}
}

async function studioLogMemberVisit(request,env,day){
 try{
  const m=(request.headers.get('Cookie')||'').match(/(?:^|;\s*)afstudio_session=([a-f0-9]{64})(?:;|$)/);
  if(!m)return;
  const input=new TextEncoder().encode(m[1]);
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',input))).map(v=>v.toString(16).padStart(2,'0')).join('');
  const row=await env.STUDIO_DB.prepare("SELECT u.id,CASE WHEN e.access_level='lifetime' AND e.revoked_at IS NULL THEN 'lifetime' WHEN EXISTS(SELECT 1 FROM studio_subscriptions sub JOIN studio_price_map price ON price.stripe_price_id=sub.stripe_price_id AND price.active=1 WHERE sub.user_id=u.id AND sub.status IN ('active','trialing') AND sub.current_period_end IS NOT NULL AND unixepoch(sub.current_period_end)>unixepoch('now')) OR EXISTS(SELECT 1 FROM studio_weekly_passes w WHERE w.user_id=u.id AND w.status='active' AND w.expires_at>unixepoch('now')) OR EXISTS(SELECT 1 FROM studio_mp_valid_access mp WHERE mp.user_id=u.id) OR EXISTS(SELECT 1 FROM studio_mp_project_access WHERE user_id=u.id) THEN 'paid' ELSE 'free' END AS segment FROM studio_sessions ss JOIN studio_users u ON ss.user_id=u.id LEFT JOIN studio_entitlements e ON e.user_id=u.id WHERE ss.session_hash=? AND ss.expires_at>unixepoch('now') AND u.email_verified_at IS NOT NULL LIMIT 1").bind(hash).first();
  if(!row)return;
  await env.STUDIO_DB.batch([
   env.STUDIO_DB.prepare("INSERT INTO studio_visit_segments(day,segment,total) VALUES(?,?,1) ON CONFLICT(day,segment) DO UPDATE SET total=total+1").bind(day,row.segment),
   env.STUDIO_DB.prepare("INSERT INTO studio_daily_members(day,user_id,segment) VALUES(?,?,?) ON CONFLICT(day,user_id) DO UPDATE SET segment=CASE WHEN excluded.segment='lifetime' THEN 'lifetime' WHEN excluded.segment='paid' THEN 'paid' ELSE studio_daily_members.segment END").bind(day,row.id,row.segment)
  ]);
 }catch(err){console.error('studio-member-analytics-error',err?.name||'unknown')}
}

function afStudioPilotTransform(src){const a="py(rx(ct),gt+\"-\"+j+\".stl\",\"model/stl\")",b="const ct=Object.fromEntries(u.parts.map(zt=>[gt+\"-\"+zt.id+\".stl\",rx(zt)]));py(XM(ct,{level:4}),gt+\"-modelos.zip\",\"application/zip\")",c='function py(o,e,i){';if(src.split(a).length!==2||src.split(b).length!==2||src.split(c).length!==2)return null;return src.replace(c,"async function afStudioServerExport(parts,filename,mime){try{const data={kind:mime===\"model/stl\"?\"stl\":\"zip\",filename:filename,parts:parts.map(function(p){return{id:p.id,label:p.label,positions:Array.from(p.positions),indices:Array.from(p.indices)}})};const r=await fetch(\"/estudio-3d/api/export/file\",{method:\"POST\",credentials:\"same-origin\",headers:{\"Content-Type\":\"application/json\"},body:JSON.stringify(data)});if(!r.ok){const info=await r.json().catch(function(){return{}});throw Error(info.error||\"Falha na autorização ou na geração do arquivo\")}const buf=await r.arrayBuffer();py(buf,filename,mime)}catch(err){console.error(\"afstudio-server-export-failed\",err?.name||\"unknown\");window.alert(\"Não foi possível exportar: \"+String(err?.message||\"tente novamente\").slice(0,120))}}"+c).replace(a,'afStudioServerExport([ct],gt+"-"+j+".stl","model/stl")').replace(b,'afStudioServerExport(u.parts,gt+"-modelos.zip","application/zip")')}
// Leave the editor and project routes alone. The tab is generated from an array,
// so replacing just calls with a literal "/planos" misses its pushState handler.
export function connectPlanButtons(source){
  const route='function xt(F){hp()!==F&&window.history.pushState';
  const href='href:pp(F)';
  const event='onClick:Tt=>{Tt.preventDefault(),xt(F)}';
  const destination=JSON.stringify(PLANS);
  if(![route,href,event].every(marker=>source.split(marker).length===2))
    console.error('studio-plan-router-version-mismatch');
  return source
    .replace(route,'function xt(F){if(F==="/planos")return window.location.assign('+destination+');hp()!==F&&window.history.pushState')
    .replace(href,'href:F==="/planos"?'+destination+':pp(F)')
    .replace(event,'onClick:F==="/planos"?void 0:Tt=>{Tt.preventDefault(),xt(F)}');
}

// Keep the catalogue and its navigation on the canonical homepage.
function searchSite(request){
 const from=new URL(request.url),dest=new URL('/',from);
 const term=(from.searchParams.get('busca')||'').trim().slice(0,120);
 if(term)dest.searchParams.set('busca',term);
 dest.hash='produtos';
 return new Response(null,{status:302,headers:{location:dest.href,'cache-control':'private, no-store','referrer-policy':'no-referrer'}});
}
// This hook runs in the existing React editor. Settings can change without changing the artwork.
function useProjectAccess(i){
 const [approved,setApproved]=Qt.useState(null);
 const grant=afGrantFor(i.project?.id);
 const art=Qt.useMemo(()=>JSON.stringify([i.generator,i.art.paths,!!i.art.example]),[i.generator,i.art.paths,i.art.example]);
 Qt.useEffect(()=>{
  let disposed=false,timer;
  setApproved(null);
  if(grant){
   timer=setTimeout(()=>setApproved(null),Math.max(1,grant.ends_at*1000-Date.now()));
   crypto.subtle.digest('SHA-256',new TextEncoder().encode(art)).then(bytes=>{
    const hash=Array.from(new Uint8Array(bytes),v=>v.toString(16).padStart(2,'0')).join('');
    if(!disposed&&hash===grant.artwork_hash)setApproved({grant,art});
   });
  }
  return ()=>{disposed=true;clearTimeout(timer)};
 },[art,grant]);
 const ok=!!grant&&approved?.grant===grant&&approved.art===art&&grant.ends_at*1000>Date.now();
 afProject=ok?{id:i.project.id,generator:i.generator,paths:i.art.paths,example:!!i.art.example}:null;
 return ok;
}
function projectEditor(src,grants){
 const hooks='G.current=i;const $=xy(i)';
 const stl='const data={kind:mime';
 const model='JSON.stringify({kind:"3mf"';
 const save='async function H(F,Z){';
 const remove='async function ft(F){';
 const label='p.cloud?"Na sua conta":"Neste navegador"';
 if(![hooks,stl,model,save,remove,label].every(marker=>src.split(marker).length===2))return null;
 const startup='const afGrants='+JSON.stringify(grants)+';let afProject=null;const afGrantFor=id=>afGrants.find(g=>g.project_id===id&&g.ends_at*1000>Date.now());';
 return startup+useProjectAccess.toString()+src
  .replace(hooks,'G.current=i;const afValid=useProjectAccess(i);const $=xy(i)')
  .replace(stl,'const data={project:afProject,kind:mime')
  .replace(model,'JSON.stringify({project:afProject,kind:"3mf"')
  .replace(label,'afGrantFor(p.id)?"Avulso ativo":'+label)
  .replace(save,save+'if(afGrantFor(i.project?.id)&&!afValid)throw Error("Para preservar a arte comprada, crie outro projeto para uma nova arte.");')
  .replace(remove,remove+'if(afGrantFor(F.id))throw Error("Este projeto tem um passe ativo. Aguarde o término para excluir.");');
}
function addProtected3mf(source){
  const menu='className:"download-menu"},w.createElement("button",';
  const download='function py(o,e,i){';
  if(source.split(menu).length!==2||source.split(download).length!==2){
    console.error('studio-3mf-editor-version-mismatch');
    return source;
  }
  const button='className:"download-menu"},w.createElement("button",{type:"button",onClick:()=>{$(false);afDownload3mf(u.parts)}},"Baixar projeto em 3MF"),w.createElement("button",';
  // This code runs inside the existing editor bundle and uses its download helper.
  const client=`async function afDownload3mf(parts){
    const filename="projeto-alpha-fest.3mf";
    try{
      const response=await fetch("/estudio-3d/api/export/file",{
        method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({kind:"3mf",filename,inks:parts[0]?.inks,parts:parts.map(({positions,indices})=>({positions:Array.from(positions),indices:Array.from(indices)}))})
      });
      if(!response.ok){
        const error=await response.json().catch(()=>({}));
        throw Error(error.error||"Tente novamente.");
      }
      py(await response.arrayBuffer(),filename,"model/3mf");
    }catch(error){window.alert("Não foi possível baixar o 3MF. "+String(error.message||"").slice(0,120))}
  }`;
  return source.replace(menu,button).replace(download,client+download);
}
export default {
  async fetch(request, env, ctx) {
    const {pathname}=new URL(request.url);
    if(request.method==='GET'&&pathname==='/estudio-3d/buscar/')return searchSite(request);
    if(request.method==='GET'&&['/estudio-3d/planos','/estudio-3d/planos/'].includes(pathname))
      return Response.redirect(new URL(PLANS,request.url),302);
    if(request.method==='GET'&&pathname==='/estudio-3d/fontes-lapis.txt')
      return new Response(notices,{headers:{'content-type':'text/plain; charset=utf-8','cache-control':'public, max-age=86400'}});
    if(request.method==='GET'&&['/estudio-3d/fontes-lapis-v1.js','/estudio-3d/fontes-lapis-v2.js'].includes(pathname))
      return new Response('export const glyphs='+JSON.stringify(glyphs)+';\n/* '+notices.replaceAll('*/','* /')+' */',{
        headers:{'content-type':'application/javascript; charset=utf-8','cache-control':'public, max-age=604800','x-content-type-options':'nosniff'}});
    const thermoModel=pathname==='/estudio-3d/modelos-termo-v1.js';
    if(thermoModel&&!await thermoAdmin(request,env))return new Response('Teste privado',{status:403,headers:{'cache-control':'private, no-store'}});
    if((thermoModel||['/estudio-3d/modelos-ejetor-v1.js','/estudio-3d/modelos-estudio-v2.js','/estudio-3d/modelos-estudio-v3.js','/estudio-3d/modelos-estudio-v4.js','/estudio-3d/modelos-estudio-v5.js','/estudio-3d/modelos-estudio-v6.js','/estudio-3d/modelos-estudio-v7.js','/estudio-3d/modelos-estudio-v8.js'].includes(pathname))&&request.method==='GET'){
      const asset=await env.ASSETS.fetch(new Request(new URL('/assets/estudio-3d/model-worker-WywWKGfq.js',request.url)));
      if(!asset.ok)return new Response('Modelo indisponível',{status:503});
      const code=await asset.text();
      const bundle=studioModelWorker(code,thermoModel);
      if(!bundle)console.error('studio-model-worker-version-mismatch');
      return new Response(bundle||code,{headers:{
       'content-type':'application/javascript; charset=utf-8','cache-control':thermoModel?'private, no-store':'public, max-age=300',
       'x-content-type-options':'nosniff'
      }});
    }
    if(pathname.startsWith('/assets/estudio-3d/')) {
      const found=await env.ASSETS.fetch(request);
      const asset=found.status===404?await env.MAIN_SITE.fetch(request):found;
      if(pathname==='/assets/estudio-3d/estudio-BCrS_WZV.js'&&request.method==='GET'&&asset.ok){
        const code=await asset.text();
        const needle='canExport:z?.plan==="studio"';
        const count=code.split(needle).length-1;
        if(count!==1){
          console.error('studio-public-editor-access-mismatch',count);
          return new Response('Editor indisponível',{status:503,headers:{'content-type':'text/plain; charset=utf-8','cache-control':'no-store'}});
        }
        const headers=new Headers(asset.headers);
        headers.set('Content-Type','application/javascript; charset=utf-8');
        headers.set('Cache-Control','private, no-store, max-age=0');
        headers.delete('ETag');
        headers.delete('Content-Encoding');
        headers.delete('Content-Length');
        return new Response(connectPlanButtons(code.replace(needle,'canExport:false')),{status:asset.status,headers});
      }
      return asset;
    }
    if(pathname==='/estudio-3d/editor-BCrS_WZV.js' && request.method==='GET') {
      const originUrl=new URL('/assets/estudio-3d/estudio-BCrS_WZV.js',request.url);
      const asset=await env.ASSETS.fetch(new Request(originUrl.toString()));
      if(!asset.ok)return new Response('Módulo do editor indisponível',{status:503,headers:{'content-type':'text/plain; charset=utf-8','cache-control':'no-store'}});
      const src=await asset.text();
      const marker='canExport:z?.plan==="studio"';
      const matched=src.split(marker).length-1;
      const access=await studioCanExport(request,env,true);
      const authorized=access===true,scoped=Array.isArray(access);
      const pilot=new URL(request.url).searchParams.get('af_export')==='server';
      if(pilot&&!authorized)return new Response('Acesso ao teste de exportação restrito',{status:403,headers:{'cache-control':'no-store','content-type':'text/plain; charset=utf-8'}});
      if(matched!==1)console.error('studio-export-module-version-mismatch',matched);
      if(matched!==1)return new Response('Versão do editor indisponível',{status:503,headers:{'content-type':'text/plain; charset=utf-8','cache-control':'no-store'}});
      let output=connectPlanButtons(src.replace(marker,authorized?'canExport:true':scoped?'canExport:afValid&&!Y&&!d':'canExport:false'));
      if(pilot||scoped){output=afStudioPilotTransform(output);if(!output)return new Response('Teste de exportação indisponível',{status:503,headers:{'cache-control':'no-store'}});}
      if(authorized||scoped)output=addProtected3mf(output);
      if(scoped){
        output=projectEditor(output,access);
        if(!output)return new Response('Versão do editor indisponível',{status:503,headers:{'cache-control':'no-store'}});
      }
      output=studioProducts(measureModels(output));
      if(new URL(request.url).searchParams.get('termo')==='1'&&await thermoAdmin(request,env))
        output=thermoStudio(output);
      const headers=new Headers(asset.headers);
      headers.set('Content-Type','application/javascript; charset=utf-8');
      headers.set('Cache-Control','private, no-store, max-age=0');
      headers.set('Vary','Cookie');
      headers.set('X-AFStudio-Gate',matched!==1?'unmatched':authorized?'studio':scoped?'project':'free');
      headers.delete('Content-Length');
      headers.delete('Content-Encoding');
      headers.delete('ETag');
      return new Response(output,{status:asset.status,headers});
    }
    const original=await env.MAIN_SITE.fetch(request);
    if(pathname==='/estudio-3d'||pathname.startsWith('/estudio-3d/')) {
      const page=original.status===404 ? await env.ASSETS.fetch(request) : original;
      const isLanding=pathname==='/estudio-3d'||pathname==='/estudio-3d/';
      const serverPilot=new URL(request.url).searchParams.get('af_export')==='server'&&(await studioCanExport(request,env));
      const wantsThermo=isLanding&&new URL(request.url).searchParams.get('produto')==='termomoldagem';
      const privateThermo=wantsThermo&&await thermoAdmin(request,env);
      const thermoNote=!wantsThermo?'':privateThermo?
       '<p class="afstudio-support"><strong>Termomoldagem · teste privado</strong> Abra os projetos de enfeites por este mesmo link. Faça uma impressão de prova antes de produzir em série.</p>':
       '<p class="afstudio-support">Para testar a termomoldagem, entre com a conta administradora e volte a este link. <a href="/estudio-3d/conta/">Minha conta</a></p>';
      const moduleLink=privateThermo?'/estudio-3d/editor-BCrS_WZV.js?termo=1&access=20261221termochaveiro':serverPilot?'/estudio-3d/editor-BCrS_WZV.js?af_export=server&access=20261221chaveiro-pilot':'/estudio-3d/editor-BCrS_WZV.js?access=20261221chaveiro';
      if(!isLanding||request.method!=='GET'||!page.ok||
        !page.headers.get('content-type')?.includes('text/html')) return page;
      if(ctx&&browserRequest(request)){
        const day=new Date().toLocaleDateString('en-CA',{timeZone:'America/Sao_Paulo'});
        ctx.waitUntil(env.STUDIO_DB.prepare("INSERT INTO studio_usage_daily(day,event_type,total) VALUES(?,'studio_visit',1) ON CONFLICT(day,event_type) DO UPDATE SET total=total+1").bind(day).run().catch(err=>console.error('studio-usage-log-error',err?.name||'unknown')));
        ctx.waitUntil(studioLogMemberVisit(request,env,day));
      }
      const supportHTML="<div class=\"afstudio-support\" role=\"note\"><span><a href=\"/estudio-3d/central/ajuda/\">Perguntas e dúvidas</a></span><a target=\"_blank\" rel=\"noopener noreferrer\" href=\"https://wa.me/5511974225044?text=Ol%C3%A1%2C%20preciso%20de%20ajuda%20com%20o%20Est%C3%BAdio%203D%20AlphaFest.\" aria-label=\"Falar com suporte do Estúdio 3D no WhatsApp (11) 97422-5044\">Suporte WhatsApp: (11) 97422-5044</a></div>";
      const strip="<section class=\"afstudio-login-strip\" aria-label=\"Conta, plano, data e horário do Estúdio 3D\">\n  <div class=\"afstudio-session-main\">\n    <span id=\"afstudio-session-dot\" class=\"afstudio-session-dot afstudio-pending\" aria-hidden=\"true\"></span>\n    <div class=\"afstudio-session-copy\">\n      <strong id=\"afstudio-session-status\" role=\"status\" aria-live=\"polite\">Verificando acesso...</strong>\n      <span id=\"afstudio-session-email\">Consultando sua sessão no Estúdio.</span>\n      <small id=\"afstudio-session-plan\"></small>\n      <small id=\"afstudio-session-start\"></small>\n    </div>\n  </div>\n  <div class=\"afstudio-clock\" aria-label=\"Data e hora atual, horário de Brasília\">\n    <span class=\"afstudio-clock-label\">Data e hora</span>\n    <strong id=\"afstudio-today\">--/--/----</strong>\n    <span id=\"afstudio-now\">--:--</span>\n    <small>Horário de Brasília (SP)</small>\n  </div>\n  <div class=\"afstudio-account-actions\"><a class=\"afstudio-login-btn afstudio-plans-btn\" href=\"/estudio-3d/pagamentos/planos/\">Ver planos</a><a id=\"afstudio-account-action\" class=\"afstudio-login-btn\" href=\"/estudio-3d/conta/\">Entrar</a><a id=\"afstudio-signup-action\" class=\"afstudio-login-btn afstudio-signup-btn\" href=\"/estudio-3d/conta/cadastro/\" hidden>Criar conta grátis</a><a id=\"afstudio-logout-action\" class=\"afstudio-logout-btn\" href=\"/estudio-3d/conta/sair/\" hidden>Sair da conta</a></div>\n</section>";
      const supportCSS="<style>.afstudio-support{display:flex;align-items:center;gap:12px;justify-content:space-between;flex-wrap:wrap;padding:7px 12px;margin:-10px 0 16px;border-radius:9px;background:#edf8f1;border:1px solid #cbead7;font:600 13px system-ui,Arial;color:#24563b}.afstudio-support a{color:#086a3e;font-weight:800;text-decoration:underline;text-underline-offset:2px}.afstudio-support a:focus-visible{outline:3px solid #e8c15c;outline-offset:3px}@media(max-width:650px){.afstudio-support{flex-direction:column;align-items:flex-start;gap:5px}}</style>";
      const style="<style>\n.afstudio-account-actions .afstudio-plans-btn{background:#e4f2ff;color:#0759a8!important;box-shadow:inset 0 0 0 1px #c4e2ff}\n.afstudio-login-strip{box-sizing:border-box;width:100%;display:flex;align-items:center;justify-content:space-between;gap:18px;margin:10px auto 22px;padding:15px 18px;border:1px solid #d2e7fa;background:linear-gradient(115deg,#f0f8ff,#fff);border-radius:14px}\n.afstudio-session-main{flex:1;min-width:190px;display:flex;gap:11px;align-items:flex-start}\n.afstudio-session-dot{flex:none;width:11px;height:11px;margin-top:5px;border-radius:50%;background:#e49c2f;box-shadow:0 0 0 4px rgba(228,156,47,.12)}\n.afstudio-session-dot.afstudio-online{background:#1aaf62;box-shadow:0 0 0 4px rgba(26,175,98,.12)}\n.afstudio-session-dot.afstudio-offline{background:#8195a9;box-shadow:0 0 0 4px rgba(129,149,169,.13)}\n.afstudio-session-dot.afstudio-error{background:#dd684f;box-shadow:0 0 0 4px rgba(221,104,79,.12)}\n.afstudio-session-copy{display:flex;flex-direction:column;gap:3px;min-width:0;font-size:13px;color:#526985}\n.afstudio-session-copy strong{font-size:15px;color:#174b7d}\n#afstudio-session-email{font-weight:600;overflow-wrap:anywhere}\n.afstudio-session-copy small:empty{display:none}\n.afstudio-session-copy small{color:#647991;font-size:12px}\n.afstudio-clock{display:flex;flex-direction:column;gap:3px;align-items:flex-start;border-left:1px solid #d5e7f6;padding:0 18px;min-width:190px;color:#54718d}\n.afstudio-clock-label{font-size:11px;font-weight:750;letter-spacing:.025em;text-transform:uppercase}\n#afstudio-today{font-size:13px;color:#194776;text-transform:capitalize}\n#afstudio-now{font-size:22px;line-height:1.1;font-weight:850;color:#0b67c6;font-variant-numeric:tabular-nums}\n.afstudio-clock small{font-size:11px;color:#617b97}\n.afstudio-login-btn{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:10px 18px;border-radius:10px;background:#0b67c6;color:#fff!important;font-weight:800;text-decoration:none;white-space:nowrap;box-shadow:0 6px 16px rgba(11,103,198,.15)}\n.afstudio-login-btn:hover{background:#084f99}\n.afstudio-login-btn:focus-visible,.afstudio-nav-access:focus-visible{outline:3px solid #f5c94a;outline-offset:3px}\n@media(max-width:740px){.afstudio-login-strip{flex-wrap:wrap;padding:14px 15px;gap:15px}.afstudio-clock{min-width:125px;padding:0 0 0 12px}.afstudio-login-btn{width:100%}}\n@media(max-width:450px){.afstudio-session-main{flex-basis:100%}.afstudio-clock{border:0;padding:0}.afstudio-login-btn{width:100%}}\n\n.afstudio-account-actions{display:flex;align-items:center;justify-content:flex-end;gap:8px;flex-wrap:wrap}\n.afstudio-account-actions .afstudio-login-btn,.afstudio-logout-btn{box-sizing:border-box}\n.afstudio-logout-btn{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:10px 14px;border:1px solid #a8bfd3;border-radius:10px;background:#fff;color:#405e77!important;font-weight:800;text-decoration:none;white-space:nowrap}\n.afstudio-logout-btn:hover{background:#e8f1fa}\n.afstudio-logout-btn:focus-visible{outline:3px solid #f5c94a;outline-offset:3px}\n.afstudio-logout-btn[hidden]{display:none!important}\n@media(max-width:740px){.afstudio-account-actions{width:100%;justify-content:stretch}.afstudio-account-actions .afstudio-login-btn,.afstudio-logout-btn{flex:1;width:auto}}\n\n.afstudio-signup-btn{background:#07549e}\n.afstudio-signup-btn[hidden]{display:none!important}\n</style>";
      const statusScript="<script>\n(function(){\n  var api='/estudio-3d/api/session';\n  var tz='America/Sao_Paulo';\n  var clockDate=new Intl.DateTimeFormat('pt-BR',{timeZone:tz,weekday:'long',day:'2-digit',month:'2-digit',year:'numeric'});\n  var clockHour=new Intl.DateTimeFormat('pt-BR',{timeZone:tz,hour:'2-digit',minute:'2-digit',hour12:false});\n  var startedFormat=new Intl.DateTimeFormat('pt-BR',{timeZone:tz,day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit',hour12:false});\n  var checking=false;\n  function node(id){return document.getElementById(id)}\n  function show(id,value){var el=node(id);if(el)el.textContent=value}\n  function showLogout(visible){var el=node('afstudio-logout-action');if(el)el.hidden=!visible;var signup=node('afstudio-signup-action');if(signup)signup.hidden=visible}\n  function updateClock(){\n    var now=new Date();\n    show('afstudio-today',clockDate.format(now));\n    show('afstudio-now',clockHour.format(now));\n  }\n  function setStatus(state){var el=node('afstudio-session-dot');if(el)el.className='afstudio-session-dot afstudio-'+state}\n  function startedAt(value){\n    if(!value)return '';\n    var d=new Date(value.replace(' ','T')+'Z');\n    return isNaN(d.getTime())?'':'Sessão iniciada: '+startedFormat.format(d).replace(',',' às');\n  }\n  async function refresh(){\n    if(checking)return;\n    checking=true;\n    try{\n      var response=await fetch(api,{method:'GET',credentials:'same-origin',cache:'no-store',headers:{'Accept':'application/json'}});\n      if(!response.ok)throw new Error('Sessão indisponível');\n      var data=await response.json();\n      var account=data&&data.account;\n      if(account&&typeof account.email==='string'&&account.email){\n        setStatus('online');show('afstudio-session-status','Conectado');\n        show('afstudio-session-email',account.email);\n        show('afstudio-session-plan',account.lifetime?'Plano: Studio vitalício':account.plan==='studio'?'Plano: Studio':account.projectUntil?'Avulso ativo · Abra Meus projetos':'Plano: Grátis');\n        show('afstudio-session-start',startedAt(account.sessionStartedAt));\n        show('afstudio-account-action','Minha conta');showLogout(true);\n      }else{\n        setStatus('offline');show('afstudio-session-status','Não conectado');\n        show('afstudio-session-email','Entre para consultar sua conta e o seu plano.');\n        show('afstudio-session-plan','');show('afstudio-session-start','');\n        show('afstudio-account-action','Entrar');showLogout(false);\n      }\n      var nav=document.querySelector('.afstudio-nav-access');\n      if(nav)nav.textContent=account?'Minha conta':'Entrar';\n    }catch(error){\n      setStatus('error');show('afstudio-session-status','Não foi possível verificar o acesso');\n      show('afstudio-session-email','Abra Minha conta para entrar ou conferir sua sessão.');\n      show('afstudio-session-plan','');show('afstudio-session-start','');\n      show('afstudio-account-action','Entrar');showLogout(false);\n    }finally{\n      checking=false;\n      var label=node('afstudio-session-status');if(label)label.dataset.ready='true';\n    }\n  }\n  function start(){\n    if(!node('afstudio-session-status'))return;\n    updateClock();refresh();\n    setInterval(updateClock,15000);\n    document.addEventListener('visibilitychange',function(){if(!document.hidden){updateClock();refresh()}});\n    window.addEventListener('focus',refresh);\n    window.addEventListener('pageshow',function(e){if(e.persisted)refresh()});\n  }\n  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start,{once:true});\n  else start();\n})();\n</script>";
      const analyticsScript="<script>(function(){const endpoint='/estudio-3d/central/evento/';document.addEventListener('click',function(e){const btn=e.target&&e.target.closest&&e.target.closest('button');if(!btn||btn.disabled)return;const t=String(btn.textContent||'').replace(/\\s+/g,' ').trim().toLowerCase();let event=null;if(t.includes('gerar modelos'))event='generate_click';else if(btn.closest('.download-menu')){if(t.includes('zip'))event='export_zip_click';else if(t.includes('stl'))event='export_stl_click'}if(!event)return;const data=new URLSearchParams({event});try{if(navigator.sendBeacon)navigator.sendBeacon(endpoint,data);else fetch(endpoint,{method:'POST',credentials:'same-origin',body:data,keepalive:true}).catch(()=>{})}catch(_){}},true)})();</script>";
      const unifiedPlansScript=`<script>(function(){
        const target=${JSON.stringify(PLANS)};
        const isPlans=hash=>['#planos','#/planos','#planos/','#/planos/'].includes(hash.toLowerCase().split('?')[0]);
        function sync(){if(isPlans(location.hash))location.replace(target)}
        sync();
        for(const type of ['pageshow','popstate','hashchange'])window.addEventListener(type,sync);
        document.addEventListener('click',function(event){
          const a=event.target.closest?.('a[href]');
          if(!a||event.button!==0||event.ctrlKey||event.metaKey||event.altKey||event.shiftKey)return;
          if(a.origin===location.origin&&['/estudio-3d','/estudio-3d/'].includes(a.pathname)&&isPlans(a.hash)){
            event.preventDefault();event.stopImmediatePropagation();location.assign(target);
          }
        },true);
      })();</script>`;
      const personalizedHeaders=new Headers(page.headers);
      personalizedHeaders.set('Cache-Control','private, no-store, max-age=0');
      personalizedHeaders.set('Vary','Cookie');
      const metrics=identify(request,personalizedHeaders)?'<script>('+measurePage.toString()+')('+JSON.stringify(channel(request))+');</script>':'';
      const personalizedPage=new Response(page.body,{status:page.status,headers:personalizedHeaders});
      return new HTMLRewriter()
        .on('header.header',{element(el){el.replace(header,{html:true});}})
        .on('nav.site-nav',{element(el){el.remove();}})
        .on('.af-estudio-head p',{element(el){el.setInnerContent('Crie cortadores com carimbo, ejetores de brigadeiro, formas para silicone, miniaturas em relevo, etiquetas para lápis e canetas e chaveiros com nome. Ajuste as medidas e confira as peças em 3D. Com o <a href="'+PLANS+'">plano Studio</a>, baixe os arquivos em STL, ZIP e 3MF.',{html:true});}})
        .on('#alphafest-studio-root',{element(el){el.before(strip+supportHTML+thermoNote+(serverPilot?'<p style="padding:9px 14px;background:#e7f6ff;color:#06508c;border-radius:9px"><strong>Teste de exportação no servidor:</strong> use STL ou ZIP normalmente e confira o arquivo. Esta prévia não altera o editor padrão.</p>':''),{html:true});}})
        .on('head',{element(el){el.append(headerStyle+style+supportCSS+unifiedPlansScript+statusScript+analyticsScript+metrics,{html:true});}})
        .on('script[src="/assets/estudio-3d/estudio-BCrS_WZV.js"]',{element(el){el.setAttribute('src',moduleLink);}})
        .transform(personalizedPage);
    }
    if(request.method!=='GET'||!original.ok||
      !original.headers.get('content-type')?.includes('text/html')) return original;
    let linked=false;
    return new HTMLRewriter()
      .on('.site-nav-in a[href="/estudio-3d/"]', {element(){linked=true;}})
      .on('.site-nav-in', {element(nav){
        nav.onEndTag(end=>{
          if(!linked) end.before('<a href="/estudio-3d/">Estúdio 3D</a>',{html:true});
        });
      }})
      .transform(original);
  }
};

function measurePage(source){
 if(navigator.webdriver||navigator.globalPrivacyControl||navigator.doNotTrack==='1'||!crypto.randomUUID)return;
 let queue=Promise.resolve();
 function send(event,project){
  const body=new URLSearchParams({event,source,id:crypto.randomUUID()});
  if(project)body.set('project',project);
  queue=queue.then(()=>fetch('/estudio-3d/central/evento/',{
   method:'POST',body,credentials:'same-origin',referrerPolicy:'no-referrer',keepalive:true
  })).catch(()=>{});
 }
 function ready(){
  if(document.visibilityState!=='visible')return;
  document.removeEventListener('visibilitychange',ready);
  send('open');
  function engage(e){
   if(!e.isTrusted)return;
   for(const type of ['pointerdown','keydown'])document.removeEventListener(type,engage,true);
   send('engaged');
  }
  for(const type of ['pointerdown','keydown'])document.addEventListener(type,engage,true);
  document.addEventListener('af-model-ok',e=>send('generated',e.detail));
 }
 document.addEventListener('af-editor-ready',()=>{
  document.addEventListener('visibilitychange',ready);
  ready();
 },{once:true});
}

// As prévias de abertura e reabertura também usam o Worker. Marque só o pedido manual
// que efetivamente terminou. As chaves de rascunho existem apenas nesta página.
function trackModels(){
 const drawings=new WeakMap(),saved=new Map();
 let pending;
 function keyFor(model){
  const art=model.art,id=model.project?.id;
  const key=(id&&saved.get(id))||drawings.get(art)||crypto.randomUUID();
  drawings.set(art,key);
  if(id)saved.set(id,key);
  return key;
 }
 return {
  start(id,model){try{pending={id,key:keyFor(model)}}catch{}},
  save(model,id){try{saved.set(id,keyFor(model))}catch{}},
  finish(result){
   if(pending?.id!==result.id||!result.parts?.length)return;
   const detail=pending.key;
   pending=null;
   document.dispatchEvent(new CustomEvent('af-model-ok',{detail}));
  }
 };
}

export function measureModels(src){
 const patches=[
  ['function wt(F=G.current){','function wt(F=G.current,afManual=false){'],
  ['const Z=++at.current;','const Z=++at.current;if(afManual)afTracker.start(Z,F);'],
  ['generate:F=>wt({...i,settings:F})','generate:F=>wt({...i,settings:F},true)'],
  ['_t.error?m(_t.error):u(_t)','_t.error?m(_t.error):(u(_t),afTracker.finish(_t))'],
  ['r(Pt=>({...Pt,project:St}))','afTracker.save(i,St.id),r(Pt=>({...Pt,project:St}))'],
  ['Qt.useEffect(()=>{const F=()=>e(_y(hp()));','Qt.useEffect(()=>{document.dispatchEvent(new Event("af-editor-ready"));const F=()=>e(_y(hp()));']
 ];
 if(!patches.every(([marker])=>src.split(marker).length===2))return src;
 for(const [marker,code] of patches)src=src.replace(marker,()=>code);
 return 'const afTracker=('+trackModels.toString()+')();\n'+src;
}
