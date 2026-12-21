import {studioHeader,headerStyle,selection,ACCOUNT} from './navegacao.mjs';
// AlphaFest Estúdio 3D — planos, checkout e gerenciamento de assinaturas.
const BASE='https://alphafest.com.br';
const ROOT='/estudio-3d/pagamentos';
const DAY=86400;
const LIFETIME=7*DAY;
const enc=new TextEncoder();
const now=()=>Math.floor(Date.now()/1000);
const json=(v,status=200)=>new Response(JSON.stringify(v),{status,headers:{'content-type':'application/json; charset=utf-8','cache-control':'private, no-store','x-content-type-options':'nosniff'}});
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const hex=a=>Array.from(new Uint8Array(a)).map(x=>x.toString(16).padStart(2,'0')).join('');
const sha=async s=>hex(await crypto.subtle.digest('SHA-256',enc.encode(s)));
const random=()=>hex(crypto.getRandomValues(new Uint8Array(18)));
const randomLetters=(n=8)=>Array.from(crypto.getRandomValues(new Uint8Array(n)),v=>'abcdefghijklmnopqrstuvwxyz'[v%26]).join('');
const https=x=>{try{const u=new URL(x);return u.protocol==='https:'&&(u.hostname==='alphafest.com.br'||u.hostname==='www.alphafest.com.br')}catch{return false}};
const sameOrigin=req=>{const origin=req.headers.get('Origin'),ref=req.headers.get('Referer'),fetchSite=req.headers.get('Sec-Fetch-Site');return https(req.url)&&fetchSite!=='cross-site'&&(!origin||https(origin))&&(!ref||https(ref))&&(!!origin||!!ref||fetchSite==='same-origin')};
function html(title,content,status=200,nonce=''){
 const support='<p class="support"><strong>Suporte:</strong> <a target="_blank" rel="noopener noreferrer" href="https://wa.me/5511974225044">WhatsApp (11) 97422-5044</a></p>';
 const css=`<style>
 *{box-sizing:border-box}
 body{background:#f7fbff;color:#193d61;font:16px/1.55 Inter,Arial,Helvetica,sans-serif;margin:0}
 main{max-width:1180px;margin:auto;padding:32px 20px 44px}
 h1,h2{line-height:1.16;color:#075da7;margin:0}
 h1{font-size:clamp(28px,3.4vw,40px);letter-spacing:-.025em}
 h2{display:flex;align-items:center;gap:10px;font-size:22px}
 h2 svg{color:#0878cf;background:#eaf5ff;border-radius:10px;padding:8px;width:38px;height:38px}
 a{color:#0864ac}
 p{margin:10px 0;color:#405e7b}
 .cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(208px,100%),1fr));gap:16px;margin-top:24px}
 .card{display:flex;flex-direction:column;padding:21px 18px;background:white;border:1px solid #ccdfef;border-radius:16px;box-shadow:0 5px 18px #0057a007;scroll-margin-top:200px}
 .card.selected{border-color:#0a80db;box-shadow:0 0 0 2px #0a80db,0 6px 25px #0057a014}
 .price{font-size:30px;line-height:1.1;font-weight:800;color:#103e67;letter-spacing:-.02em;margin-top:22px}
 .card p{font-size:14px;margin:8px 0 18px;min-height:44px}
 .card ul{padding:14px 0 0;border-top:1px solid #e0ebf5;list-style:none;margin:0 0 20px;font-size:14px}
 .card li{padding-left:21px;position:relative;margin-bottom:8px}
 .card li:before{content:"✓";position:absolute;left:0;color:#0077c9;font-weight:bold}
 .card form,.card>.action{margin-top:auto}
 .action{display:inline-flex;justify-content:center;align-items:center;text-align:center;background:#0671c9;color:white;border:0;border-radius:10px;font:700 14px/1.35 Inter,Arial,Helvetica,sans-serif;min-height:46px;padding:10px 12px;cursor:pointer;text-decoration:none}
 .card .action{width:100%}
 .free-action{background:#eaf4ff;color:#095fad;border:1px solid #cfe3f6}
 .action:hover:not(:disabled){background:#0758a0;color:white}
 .action:disabled{background:#eaf0f6;color:#4b647b;cursor:default}
 .muted{color:#526d88;font-size:14px}
 .support,.notice{padding:14px 17px;border-radius:11px;font-size:15px}
 .support{background:#e6f7ef;color:#175438}
 .support a{color:inherit}
 .notice{background:#eaf4ff;color:#124b77;margin:16px 0}
 footer{margin-top:24px}
 .card h2{font-size:20px;gap:7px}
 .card select{width:100%;padding:9px 4px;border:1px solid #93badd;border-radius:7px;color:inherit;background:#fff;margin:4px 0 10px;font:14px Arial}
 .card label,.card small{font-size:13px;display:block;margin-bottom:6px}
 .card [hidden]{display:none}
 .card h2 svg{flex-shrink:0}
 @media(min-width:1031px) and (max-width:1143px){.cards{grid-template-columns:repeat(3,minmax(0,1fr))}}
 @media(max-width:1030px){.cards{grid-template-columns:repeat(2,minmax(0,1fr))}}
 @media(max-width:620px){main{padding:22px 15px}h2{font-size:20px}.cards{grid-template-columns:1fr;gap:14px;margin-top:18px}.card{padding:18px;scroll-margin-top:127px}.card p{min-height:0;margin-bottom:12px}.price{margin-top:14px;font-size:27px}.card ul{margin-bottom:12px}.card li{margin-bottom:4px}}
 </style>`;
 const body='<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>'+esc(title)+' — Estúdio 3D AlphaFest</title>'+css+headerStyle+'</head><body>'+studioHeader('Planos')+'<main>'+content+'<footer>'+support+'<p class="muted">O acesso é liberado após a confirmação do pagamento pelo provedor.</p></footer></main></body></html>';
 return new Response(body,{status,headers:{'content-type':'text/html; charset=utf-8','cache-control':'private, no-store','content-security-policy':"default-src 'none'; "+(nonce?"script-src 'nonce-"+nonce+"'; ":"")+"img-src 'self'; style-src 'unsafe-inline'; form-action 'self' https://www.mercadopago.com.br https://www.mercadopago.com https://checkout.stripe.com https://billing.stripe.com; base-uri 'none'; frame-ancestors 'none'","referrer-policy":"same-origin"}});
}
function err(title,detail,status=400){return html(title,'<h1>'+esc(title)+'</h1><p>'+esc(detail)+'</p><p><a href="'+ROOT+'/planos/">Voltar aos planos</a></p>',status)}
function redirect(url){return new Response(null,{status:303,headers:{location:url,'cache-control':'no-store','referrer-policy':'no-referrer'}})}
async function account(req,env){
 const cookie=String(req.headers.get('Cookie')||'').match(/(?:^|;\s*)afstudio_session=([a-f0-9]{64})(?:;|$)/);
 if(!cookie)return null;
 return env.STUDIO_DB.prepare("SELECT u.id,u.email,u.display_name,u.stripe_customer_id,e.access_level,e.revoked_at,u.email_verified_at FROM studio_sessions s JOIN studio_users u ON u.id=s.user_id LEFT JOIN studio_entitlements e ON e.user_id=u.id WHERE s.session_hash=? AND s.expires_at>? AND u.email_verified_at IS NOT NULL").bind(await sha(cookie[1]),now()).first();
}
async function configuration(env){
 const [project,c,weekly,recurring,mp]=await Promise.all([
  env.STUDIO_DB.prepare('SELECT checkout_enabled FROM studio_mp_project_config WHERE id=1').first(),
  env.STUDIO_DB.prepare('SELECT checkout_enabled,portal_configuration_id FROM studio_billing_config WHERE id=1').first(),
  env.STUDIO_DB.prepare('SELECT stripe_price_id,active FROM studio_weekly_price WHERE id=1').first(),
  env.STUDIO_DB.prepare('SELECT plan_code,stripe_price_id,active FROM studio_price_map').all(),
  env.STUDIO_DB.prepare("SELECT checkout_enabled,settlement_enabled AS access_enabled FROM studio_mp_merchant_config WHERE application_id='3748340846476421' AND seller_id='188552618'").first()
 ]);
 const options=Object.fromEntries((recurring.results||[]).map(x=>[x.plan_code,x]));
 options.weekly={stripe_price_id:weekly?.stripe_price_id||null,active:weekly?.active||0};
 const mpReady=mp?.checkout_enabled===1&&mp?.access_enabled===1;
 // Use Stripe as the fallback when Mercado Pago public checkout is closed.
 const ready=c?.checkout_enabled===1&&!mpReady;
 return {options,ready,mpReady,projectReady:mpReady&&project?.checkout_enabled===1,mpAccessEnabled:mp?.access_enabled===1,portal:c?.portal_configuration_id||null};
}
function planIcon(code){
 const icons={
  free:'<path d="M12 2 2 7l10 5 10-5-10-5ZM2 12l10 5 10-5M2 17l10 5 10-5"/>',
  project:'<path d="M5 3h10l4 4v14H5zM14 3v5h5M9 13h6M9 17h4"/>',
  weekly:'<path d="M4 4h16v17H4zM8 2v4m8-4v4M4 9h16m-10 5 2 2 4-4"/>',
  monthly:'<path d="M3 11a9 9 0 0 1 15-6l3 3M21 3v5h-5m5 5a9 9 0 0 1-15 6l-3-3m0 5v-5h5"/>',
  annual:'<path d="m12 2 3 6 7 1-5 5 1 7-6-3-6 3 1-7-5-5 7-1Z"/>'
 };
 return '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8">'+icons[code]+'</svg>';
}
// Runs on the member's device. Only the saved ID and SHA-256 artwork fingerprint go to checkout.
function chooseProject(){
 const form=document.getElementById('af-project-form');
 if(!form)return;
 const select=form.querySelector('select'),button=form.querySelector('button'),create=form.querySelector('a');
 let projects=[];
 try{projects=JSON.parse(localStorage.getItem('alphafest-studio-projects-v1')||'[]')}catch{}
 if(!Array.isArray(projects))return;
 const paid=new Set(form.dataset.paid.split(','));
 const eligible=projects.filter(p=>['cortador-carimbo','ejetor-brigadeiro','forma-silicone','miniatura-relevo','etiqueta-lapis','chaveiro-nome','termomoldagem'].includes(p?.content?.generator)&&Array.isArray(p.content.paths)&&p.content.paths.length&&
  /^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/.test(p.id)&&!paid.has(p.id));
 if(!eligible.length)return;
 for(const p of eligible)select.add(new Option(String(p.name||'Sem nome').slice(0,100),p.id));
 select.parentElement.hidden=false;
 create.hidden=true;
 button.hidden=false;
 let generation=0;
 async function update(){
  const attempt=++generation;
  button.disabled=true;
  const item=eligible.find(p=>p.id===select.value);
  if(!item)return;
  const {generator,paths,example}=item.content;
  const bytes=new TextEncoder().encode(JSON.stringify([generator,paths,!!example]));
  const hash=await crypto.subtle.digest('SHA-256',bytes);
  if(attempt!==generation)return;
  form.elements.artwork_hash.value=Array.from(new Uint8Array(hash),v=>v.toString(16).padStart(2,'0')).join('');
  button.disabled=false;
 }
 select.onchange=update;
 window.addEventListener('pageshow',update);
 form.addEventListener('submit',event=>{
  if(button.disabled||!select.value)event.preventDefault();
  else button.disabled=true;
 });
 update();
}
async function planPage(req,env){
 const chosen=selection(req);
 const user=await account(req,env),config=await configuration(env);
 const session=String(req.headers.get('Cookie')||'').match(/(?:^|;\s*)afstudio_session=([a-f0-9]{64})(?:;|$)/)?.[1]||null;
 const csrf=async purpose=>session?sha('afstudio-mp-v1:'+purpose+':'+session):'';
 const checkoutCsrf=user?await csrf('checkout'):'',cancelCsrf=user?await csrf('cancel'):'';

 const nonce=crypto.randomUUID();
 let projects=[],projectOpen=null;
 if(user){
  projects=(await env.STUDIO_DB.prepare('SELECT project_id,ends_at FROM studio_mp_project_access WHERE user_id=? ORDER BY ends_at DESC').bind(user.id).all()).results;
  projectOpen=await env.STUDIO_DB.prepare("SELECT plan,project_id,artwork_hash,provider_order_id,status,expires_at FROM studio_mp_project_orders WHERE user_id=? AND status IN ('pending','created','review') LIMIT 1").bind(user.id).first();
 }
 let pass=null,mpAccess=null,mpSubs=[],mpOpen=null,stripeActive=null,pilot=false;
 if(user)pass=await env.STUDIO_DB.prepare("SELECT MAX(expires_at) AS expires_at FROM studio_weekly_passes WHERE user_id=? AND status='active' AND expires_at>?").bind(user.id,now()).first();
 if(user){
  const details=await Promise.all([env.STUDIO_DB.prepare('SELECT MAX(ends_at) AS ends_at FROM studio_mp_valid_access WHERE user_id=?').bind(user.id).first(),env.STUDIO_DB.prepare("SELECT provider_subscription_id,plan,provider_status,current_period_end FROM studio_mp_subscriptions WHERE user_id=? AND live_mode=1 AND provider_status IN ('pending','authorized','paused')").bind(user.id).all(),env.STUDIO_DB.prepare("SELECT reference,provider_order_id,provider_subscription_id,plan,status,expires_at FROM studio_mp_checkout_intents WHERE user_id=? AND application_id='3748340846476421' AND seller_id='188552618' AND status IN ('pending','created','review') LIMIT 1").bind(user.id).first(),env.STUDIO_DB.prepare("SELECT stripe_subscription_id FROM studio_subscriptions WHERE user_id=? AND status IN ('active','trialing','past_due','unpaid','incomplete') LIMIT 1").bind(user.id).first()]);mpAccess=details[0];mpSubs=details[1].results||[];mpOpen=details[2]||projectOpen;stripeActive=details[3];
 }
 if(user&&config.mpAccessEnabled&&!config.mpReady){
  const invitation=await env.STUDIO_DB.prepare(`
   SELECT plan FROM studio_mp_merchant_pilot
   WHERE application_id='3748340846476421' AND user_id=? AND enabled=1 AND expires_at>unixepoch('now')
  `).bind(user.id).first();
  pilot=invitation?.plan;
 }
 const period=pass?.expires_at?new Date(pass.expires_at*1000).toLocaleString('pt-BR',{timeZone:'America/Sao_Paulo'}):null;
 const lifetime=user?.access_level==='lifetime'&&!user.revoked_at;
 const cards=[
  ['weekly','Semanal','R$ 14,90','Passe por 7 dias, sem renovação automática'],
  ['monthly','Mensal','R$ 39,90','Assinatura com renovação mensal'],
  ['annual','Anual','R$ 399,00','Assinatura com renovação anual']
 ];
 if(config.projectReady||projectOpen||projects.length)cards.unshift(['project','Avulso','R$ 9,90','Um projeto por 24 horas, sem renovação']);
 const freeCard='<article class="card"><h2>'+planIcon('free')+'Grátis</h2><div class="price">R$ 0,00</div><p>Para criar modelos e conferir a prévia em 3D.</p><ul><li>Cortador, carimbo, ejetor, forma para silicone, miniaturas em relevo, enfeites termomoldados, etiquetas para lápis e canetas e chaveiros com nome</li><li>Projetos neste navegador</li></ul><a class="action free-action" href="/estudio-3d/">Usar o editor</a></article>';
 const items=freeCard+cards.map(([plan,label,price,detail])=>{
  const configured=!!config.options[plan]?.stripe_price_id&&config.options[plan]?.active===1;
  const mpForPlan=plan==='project'?config.projectReady:config.mpReady||pilot===plan;
  const resumable=mpForPlan&&mpOpen?.plan===plan&&mpOpen.status==='created'&&mpOpen.expires_at>now()&&!!(mpOpen.provider_order_id||mpOpen.provider_subscription_id)&&mpSubs.every(sub=>sub.provider_status==='pending');
  const blocked=!!(lifetime||mpAccess?.ends_at||period||stripeActive||(!resumable&&(mpSubs.length||mpOpen)));
  const available=mpForPlan||(plan!=='project'&&!pilot&&config.ready&&configured);
  const action=mpForPlan?'/estudio-3d/mercadopago-novo/checkout':ROOT+'/checkout/';
  let button;
  if(blocked||!available){
   const reason=lifetime?'Seu acesso já é vitalício':blocked?'Seu plano ou pagamento está em andamento':'Em preparação';
   button='<button class="action" type="button" disabled>'+reason+'</button>';
  }else if(!user){
   button='<a class="action" href="'+ACCOUNT+'?plano='+plan+'">Entrar para contratar '+label+'</a>';
  }else{
   const csrfField=mpForPlan?'<input type="hidden" name="csrf" value="'+esc(checkoutCsrf)+'">':'';
   const caption=(resumable?'Continuar pagamento':'Contratar '+label)+(mpForPlan?' · Mercado Pago':' · Stripe');
   if(plan==='project'&&!resumable){
    const picker='<small>Salve a arte no editor e use este mesmo navegador.</small><label hidden>Escolha o projeto<select name="project_id" required><option value="">Selecione…</option></select></label><input type="hidden" name="artwork_hash"><a class="action" href="/estudio-3d/">Criar e salvar projeto</a>';
    button='<form method="post" id="af-project-form" data-paid="'+esc(projects.map(p=>p.project_id).join(','))+'" action="'+action+'"><input type="hidden" name="plan" value="project">'+csrfField+picker+'<button class="action" type="submit" hidden disabled>Pagar R$ 9,90 · Mercado Pago</button></form>';
   }else{
   const resume=plan==='project'?'<input type="hidden" name="project_id" value="'+esc(projectOpen.project_id)+'"><input type="hidden" name="artwork_hash" value="'+esc(projectOpen.artwork_hash)+'">':'';
   button='<form method="post" action="'+action+'"><input type="hidden" name="plan" value="'+plan+'">'+csrfField+resume+'<button class="action" type="submit">'+caption+'</button></form>';
   }
  }
  const selected=chosen?.plan===plan&&!blocked&&available;
  const benefits=plan==='project'?'<ul><li>Uma arte salva neste navegador</li><li>Ajustes e novos downloads por 24 h após a aprovação</li><li>STL, ZIP e 3MF</li></ul>':'<ul><li>Recursos do plano Grátis</li><li>Downloads em STL e ZIP</li><li>Projeto completo em 3MF</li></ul>';
  return '<article id="'+plan+'" class="card'+(selected?' selected':'')+'"><h2>'+planIcon(plan)+label+'</h2><div class="price">'+price+'</div><p>'+detail+'</p>'+benefits+button+'</article>';
 }).join('');
 const lifetimeNote=lifetime?'<br><strong>Seu Studio vitalício está ativo.</strong> Você não precisa contratar nenhum plano.':'';
 const lead=user
  ?'<p class="notice">Conta: <strong style="overflow-wrap:anywhere">'+esc(user.email)+'</strong> · <a href="/estudio-3d/conta/sair/">Trocar de conta</a>'+lifetimeNote+'</p>'
  :config.mpReady||config.ready?'<p class="notice">Escolha um plano e entre na sua conta para continuar. Você confirma a compra '+(config.mpReady?'no Mercado Pago':'na Stripe')+'.</p>':'';
 const queryStatus=new URL(req.url).searchParams.get('retorno');
 const statusNote=queryStatus==='mp_pagamento'&&!mpAccess?.ends_at&&(!projects.length||mpOpen)?'<p class="notice">O Mercado Pago está confirmando o pagamento. Consulte o prazo de acesso nesta página ou na sua conta.</p>':queryStatus==='pagamento'?'<p class="notice"><strong>Retorno da Stripe:</strong> seu pagamento será conferido automaticamente. O acesso Studio só será liberado após a confirmação oficial da Stripe. Consulte Minha conta para acompanhar.</p>':queryStatus==='cancelado'?'<p class="notice">A contratação foi interrompida. Confira seu extrato na Stripe se tiver alguma dúvida.</p>':'';
 const weekly=period?'<p class="notice">Seu passe semanal está válido até <strong>'+esc(period)+'</strong> (Brasília).</p>':'';
 const mpPeriod=mpAccess?.ends_at?'<p class="notice">Seu acesso Mercado Pago está válido até <strong>'+esc(new Date(mpAccess.ends_at*1000).toLocaleString('pt-BR',{timeZone:'America/Sao_Paulo'}))+'</strong> (Brasília).</p>':'';
 const mpManage=(config.mpAccessEnabled?mpSubs:[]).map(sub=>'<div class="notice"><strong>Mercado Pago · '+(sub.plan==='monthly'?'Mensal':'Anual')+'</strong><p>Cancelamento interrompe renovações futuras, preservando o período pago.</p><form method="post" action="/estudio-3d/mercadopago-novo/cancelar"><input type="hidden" name="subscription" value="'+esc(sub.provider_subscription_id)+'"><input type="hidden" name="csrf" value="'+esc(cancelCsrf)+'"><button class="action" type="submit">Cancelar renovação automática</button></form></div>').join('');
 const mpCancelled=queryStatus==='mp_cancelado'?'<p class="notice"><strong>Renovação automática cancelada.</strong> O período já pago permanece disponível.</p>':'';
 const stripeManage=stripeActive&&user?.stripe_customer_id
  ?'<form method="post" action="'+ROOT+'/portal/"><button class="action" type="submit">Gerenciar assinatura na Stripe</button></form>':'';
 const waiting=mpOpen&&!mpSubs.length?'<div class="notice"><p>Existe uma contratação Mercado Pago em andamento. Não inicie outra compra.</p>'+'<p>Use o botão do plano quando a opção de continuar estiver disponível. Se o pagamento já foi feito, aguarde a confirmação.</p>'+'</div>':'';
 const trial=cards.find(([plan])=>plan===pilot);
 let note='';
 if(trial&&!mpAccess?.ends_at){
  note='<p class="notice"><strong>Teste privado com cobrança real.</strong> '+trial[1]+' por '+trial[2]+'. '+trial[3]+'. Confira os dados no Mercado Pago antes de pagar.</p>';
 }else if(!config.ready&&!config.mpReady&&!pilot){
  note='<p class="notice"><strong>Assinaturas ainda em homologação.</strong> Os preços estão publicados para consulta.</p>';
 }
 const projectNote=projects.map(p=>'<p class="notice"><strong>Projeto avulso ativo</strong> até '+esc(new Date(p.ends_at*1000).toLocaleString('pt-BR',{timeZone:'America/Sao_Paulo'}))+' (Brasília). Abra a arte comprada em <a href="/estudio-3d/#projetos">Meus projetos</a> neste navegador para ajustar e baixar os arquivos.</p>').join('');
 const script=items.includes('id="af-project-form"')?'<script nonce="'+nonce+'">('+chooseProject.toString()+')()</script>':'';
 return html('Planos Studio','<h1>Planos do Estúdio 3D</h1><p>Crie seus modelos grátis ou escolha um plano Studio para baixar os arquivos de impressão.</p>'+lead+statusNote+projectNote+weekly+mpCancelled+mpPeriod+mpManage+stripeManage+waiting+note+'<div class="cards">'+items+'</div>'+script,200,script?nonce:'');
}
async function stripe(env,path,params=null,key=null){
 const access=env.STRIPE_RESTRICTED_KEY;
 if(!access||!/^rk_live_/.test(access))throw Error('stripe_key_missing');
 const headers={'Authorization':'Bearer '+access,'Accept':'application/json','Stripe-Version':'2026-11-18.endive'};
 if(params)headers['Content-Type']='application/x-www-form-urlencoded';
 if(key)headers['Idempotency-Key']=key;
 const response=await fetch('https://api.stripe.com/v1/'+path,{method:params?'POST':'GET',headers,body:params?new URLSearchParams(params).toString():undefined});
 const data=await response.json().catch(()=>({}));
 if(!response.ok){console.error(JSON.stringify({type:'stripe_api_failure',path:path.split('?')[0],status:response.status,code:data?.error?.code||null}));throw Error('stripe_remote_error')}
 return data;
}
async function createCheckout(req,env){
 if(!sameOrigin(req))return err('Acesso bloqueado','Abra o plano diretamente no Estúdio 3D.',403);
 const u=await account(req,env);if(!u)return err('Entre na sua conta','O pagamento exige um cadastro confirmado.',401);
 if(u.access_level==='lifetime'&&!u.revoked_at)return err('Studio vitalício','Você já possui acesso permanente e não precisa pagar.',200);
 const cfg=await configuration(env);
 if(!cfg.ready)return err('Contratação em preparação','A contratação será liberada após os testes finais.',503);
 const contentType=req.headers.get('Content-Type')||'';
 if(!contentType.includes('application/x-www-form-urlencoded'))return err('Formato inválido','Atualize a página.',415);
 if(Number(req.headers.get('Content-Length')||0)>4096)return err('Dados inválidos','A solicitação excede o limite.',413);
 const f=await req.formData(),plan=String(f.get('plan')||'');
 if(!['weekly','monthly','annual'].includes(plan))return err('Plano inválido','Escolha semanal, mensal ou anual.');
 const price=cfg.options[plan];
 if(!price?.stripe_price_id||price.active!==1)return err('Plano indisponível','Este plano ainda está em preparação.',503);
 const prior=await env.STUDIO_DB.prepare("SELECT stripe_subscription_id FROM studio_subscriptions WHERE user_id=? AND status IN ('active','trialing','past_due','unpaid','incomplete') LIMIT 1").bind(u.id).first();
 if(prior)return err('Você já tem uma assinatura','Abra Minha conta e gerencie seu plano, evitando cobranças duplicadas.',409);
 const mpConflict=await env.STUDIO_DB.prepare("SELECT 1 AS blocked WHERE EXISTS(SELECT 1 FROM studio_mp_project_orders WHERE user_id=? AND status IN ('pending','created','review')) OR EXISTS(SELECT 1 FROM studio_mp_valid_access WHERE user_id=?) OR EXISTS(SELECT 1 FROM studio_mp_checkout_intents WHERE user_id=? AND status IN ('pending','created','review')) OR EXISTS(SELECT 1 FROM studio_mp_subscriptions WHERE user_id=? AND provider_status IN ('authorized','pending','paused'))").bind(u.id,u.id,u.id,u.id).first();
 if(mpConflict)return err('Contratação já existente','Gerencie seu plano Mercado Pago antes de contratar outro.',409);
 const createdCustomer=await (async()=>{
  if(u.stripe_customer_id)return u.stripe_customer_id;
  const customer=await stripe(env,'customers',{'email':u.email,'name':u.display_name||'','metadata[studio_user_id]':u.id},'afstudio-customer-'+u.id);
  if(!customer?.id)return null;
  const change=await env.STUDIO_DB.prepare('UPDATE studio_users SET stripe_customer_id=? WHERE id=? AND stripe_customer_id IS NULL').bind(customer.id,u.id).run();
  if(change.meta?.changes!==1){const row=await env.STUDIO_DB.prepare('SELECT stripe_customer_id FROM studio_users WHERE id=?').bind(u.id).first();return row?.stripe_customer_id||customer.id}
  return customer.id;
 })();
 if(!createdCustomer)return err('Checkout indisponível','Não foi possível preparar sua conta de pagamento.',503);
 const mode=plan==='weekly'?'payment':'subscription';
 const suffix=random();
 const data={
  'mode':mode,'customer':createdCustomer,
  'client_reference_id':u.id,'line_items[0][price]':price.stripe_price_id,'line_items[0][quantity]':'1',
  'metadata[studio_user_id]':u.id,'metadata[studio_plan]':plan,
  'success_url':BASE+ROOT+'/planos/?retorno=pagamento',
  'cancel_url':BASE+ROOT+'/planos/?retorno=cancelado',
  'integration_identifier':'alphafeststudio'+randomLetters(8)
 };
 if(mode==='payment')data['payment_intent_data[metadata][studio_plan]']='weekly';
 const sess=await stripe(env,'checkout/sessions',data,'afstudio-checkout-'+u.id+'-'+plan+'-'+suffix);
 if(!sess?.id||!sess?.url)return err('Checkout indisponível','Não foi possível gerar o link de pagamento.',503);
 await env.STUDIO_DB.prepare('INSERT INTO studio_checkout_sessions(session_id,user_id,customer_id,plan_code,stripe_price_id,mode) VALUES(?,?,?,?,?,?)').bind(sess.id,u.id,createdCustomer,plan,price.stripe_price_id,mode).run();
 return redirect(sess.url);
}
async function manage(req,env){
 if(!sameOrigin(req))return err('Acesso bloqueado','Abra o portal por Minha conta.',403);
 const u=await account(req,env);if(!u)return err('Entre na sua conta','O gerenciamento exige login.',401);
 if(!u.stripe_customer_id)return err('Nenhuma assinatura','Sua conta ainda não possui assinatura.',200);
 const cfg=await configuration(env);
 if(!env.STRIPE_RESTRICTED_KEY)return err('Portal indisponível','O portal ainda não está configurado.',503);
 const params={customer:u.stripe_customer_id,return_url:BASE+ROOT+'/planos/'};
 if(cfg.portal)params.configuration=cfg.portal;
 const p=await stripe(env,'billing_portal/sessions',params);
 if(!p?.url)return err('Portal indisponível','Não foi possível abrir o portal.',503);
 return redirect(p.url);
}
function sigs(header){
 const tokens=String(header||'').split(',').map(x=>x.trim().split('='));
 const t=tokens.find(x=>x[0]==='t')?.[1]||'';
 const values=tokens.filter(x=>x[0]==='v1'&&/^[a-f0-9]{64}$/.test(x[1]||'')).map(x=>x[1]);
 return {t,values};
}
async function validSignature(raw,signature,secret){
 const item=sigs(signature),ts=Number(item.t);
 if(!Number.isSafeInteger(ts)||Math.abs(now()-ts)>300||!item.values.length)return false;
 const key=await crypto.subtle.importKey('raw',enc.encode(secret),{name:'HMAC',hash:'SHA-256'},false,['sign']);
 const actual=hex(await crypto.subtle.sign('HMAC',key,enc.encode(item.t+'.'+raw)));
 return item.values.some(sig=>{let n=0;for(let i=0;i<64;i++)n|=sig.charCodeAt(i)^actual.charCodeAt(i);return n===0});
}
function subscriptionFromInvoice(o){
 const p=o?.parent?.subscription_details?.subscription||o?.subscription||o?.lines?.data?.[0]?.parent?.subscription_item_details?.subscription;
 return typeof p==='string'?p:p?.id||null;
}
async function logEvent(env,eventId,type){
 await env.STUDIO_DB.prepare('INSERT OR IGNORE INTO studio_stripe_events(stripe_event_id,event_type) VALUES(?,?)').bind(eventId,type).run();
}
async function syncSubscription(env,id,evt){
 if(!id||!/^sub_[a-zA-Z0-9]+$/.test(id))return false;
 const subscription=await stripe(env,'subscriptions/'+encodeURIComponent(id));
 const customer=typeof subscription.customer==='string'?subscription.customer:subscription.customer?.id;
 const u=await env.STUDIO_DB.prepare('SELECT id FROM studio_users WHERE stripe_customer_id=?').bind(customer).first();
 if(!u)return false;
 const price=subscription.items?.data?.[0]?.price?.id||null;
 const known=await env.STUDIO_DB.prepare('SELECT plan_code FROM studio_price_map WHERE stripe_price_id=?').bind(price).first();
 if(!known)return false;
 const seconds=subscription.items?.data?.[0]?.current_period_end||subscription.current_period_end||0;
 const end=seconds?new Date(seconds*1000).toISOString():null;
 await env.STUDIO_DB.batch([
  env.STUDIO_DB.prepare('INSERT INTO studio_subscriptions(stripe_subscription_id,user_id,stripe_customer_id,stripe_price_id,status,current_period_end,cancel_at_period_end,updated_at) VALUES(?,?,?,?,?,?,?,CURRENT_TIMESTAMP) ON CONFLICT(stripe_subscription_id) DO UPDATE SET stripe_price_id=excluded.stripe_price_id,status=excluded.status,current_period_end=excluded.current_period_end,cancel_at_period_end=excluded.cancel_at_period_end,updated_at=CURRENT_TIMESTAMP').bind(subscription.id,u.id,customer,price,subscription.status||'unknown',end,subscription.cancel_at_period_end?1:0),
  env.STUDIO_DB.prepare('INSERT OR IGNORE INTO studio_stripe_events(stripe_event_id,event_type) VALUES(?,?)').bind(evt.id,evt.type)
 ]);
 return true;
}
async function syncCheckout(env,o,evt){
 const saved=await env.STUDIO_DB.prepare('SELECT * FROM studio_checkout_sessions WHERE session_id=?').bind(o.id).first();
 if(!saved)return false;
 const actual=o; // Signed Stripe webhook object, already HMAC-verified by webhook()
 if(actual.id!==saved.session_id||actual.object!=='checkout.session'||actual.livemode!==evt.livemode||actual.customer!==saved.customer_id||actual.mode!==saved.mode||actual.client_reference_id!==saved.user_id||actual.metadata?.studio_user_id!==saved.user_id||actual.metadata?.studio_plan!==saved.plan_code)return false;
 const paid=actual.payment_status==='paid'||(saved.plan_code!=='weekly'&&actual.payment_status==='no_payment_required');
 if(!paid){
  await env.STUDIO_DB.prepare('UPDATE studio_checkout_sessions SET payment_status=? WHERE session_id=?').bind(String(actual.payment_status||'unpaid'),o.id).run();
  return true;
 }
 if(saved.plan_code==='weekly'){
  if(actual.currency!=='brl'||actual.amount_total!==1490)return false;
  const price=await env.STUDIO_DB.prepare('SELECT stripe_price_id FROM studio_weekly_price WHERE id=1').first();
  if(!price?.stripe_price_id||price.stripe_price_id!==saved.stripe_price_id)return false;
  const info=await env.STUDIO_DB.prepare("SELECT MAX(expires_at) AS max_exp FROM studio_weekly_passes WHERE user_id=? AND status='active' AND expires_at>?").bind(saved.user_id,now()).first();
  const start=Math.max(now(),info?.max_exp||0);
  const intent=typeof actual.payment_intent==='string'?actual.payment_intent:actual.payment_intent?.id||null;
  if(!intent||!/^pi_[a-zA-Z0-9]+$/.test(intent))return false;
  await env.STUDIO_DB.batch([
   env.STUDIO_DB.prepare("INSERT OR IGNORE INTO studio_weekly_passes(checkout_session_id,user_id,payment_intent_id,stripe_customer_id,stripe_price_id,status,activated_at,expires_at) VALUES(?,?,?,?,?,'active',?,?)").bind(saved.session_id,saved.user_id,intent,saved.customer_id,saved.stripe_price_id,start,start+LIFETIME),
   env.STUDIO_DB.prepare("UPDATE studio_checkout_sessions SET payment_status='paid',completed_at=CURRENT_TIMESTAMP WHERE session_id=?").bind(saved.session_id),
   env.STUDIO_DB.prepare('INSERT OR IGNORE INTO studio_stripe_events(stripe_event_id,event_type) VALUES(?,?)').bind(evt.id,evt.type)
  ]);
 }else{
  const id=typeof actual.subscription==='string'?actual.subscription:actual.subscription?.id||null;
  if(!id)return false;
  const linked=await syncSubscription(env,id,evt);
  if(!linked)return false;
  await env.STUDIO_DB.prepare("UPDATE studio_checkout_sessions SET payment_status='paid',completed_at=CURRENT_TIMESTAMP WHERE session_id=?").bind(saved.session_id).run();
 }
 return true;
}
async function recordRisk(env,evt){
 const charge=evt.data?.object||{};
 const intent=typeof charge.payment_intent==='string'?charge.payment_intent:charge.payment_intent?.id||null;
 if(typeof intent==='string'){
  const pass=await env.STUDIO_DB.prepare('SELECT checkout_session_id,user_id FROM studio_weekly_passes WHERE payment_intent_id=?').bind(intent).first();
  if(pass){
   if(evt.type==='charge.refunded'||evt.type==='charge.dispute.created'){
    await env.STUDIO_DB.prepare("UPDATE studio_weekly_passes SET status=?,updated_at=CURRENT_TIMESTAMP WHERE checkout_session_id=?").bind(evt.type==='charge.refunded'?'refunded':'disputed',pass.checkout_session_id).run();
   }
   await env.STUDIO_DB.prepare('INSERT OR IGNORE INTO studio_billing_risk_events(stripe_event_id,type,resource_id,user_id) VALUES(?,?,?,?)').bind(evt.id,evt.type,intent,pass.user_id).run();
   return true;
  }
 }
 await env.STUDIO_DB.prepare('INSERT OR IGNORE INTO studio_billing_risk_events(stripe_event_id,type,resource_id) VALUES(?,?,?)').bind(evt.id,evt.type,typeof intent==='string'?intent:null).run();
 return false;
}
async function webhook(req,env){
 if(!env.STRIPE_WEBHOOK_SECRET||!env.STRIPE_RESTRICTED_KEY)return json({error:'Webhook não preparado'},503);
 if(Number(req.headers.get('Content-Length')||0)>262144)return json({error:'Evento muito grande'},413);
 const raw=await req.text();
 if(raw.length>262144)return json({error:'Evento muito grande'},413);
 if(!(await validSignature(raw,req.headers.get('Stripe-Signature'),env.STRIPE_WEBHOOK_SECRET)))return json({error:'Assinatura inválida'},400);
 let evt;try{evt=JSON.parse(raw)}catch{return json({error:'Evento inválido'},400)}
 if(evt.livemode!==true||!evt.id||!evt.type)return json({error:'Ambiente inválido'},400);
 const seen=await env.STUDIO_DB.prepare('SELECT stripe_event_id FROM studio_stripe_events WHERE stripe_event_id=?').bind(evt.id).first();
 if(seen)return json({ok:true,duplicate:true});
 const obj=evt.data?.object||{};
 if(['checkout.session.completed','checkout.session.async_payment_succeeded'].includes(evt.type)){
  const processed=await syncCheckout(env,obj,evt);
  if(!processed&&obj?.metadata?.studio_user_id&&['weekly','monthly','annual'].includes(obj?.metadata?.studio_plan))return json({error:'Sincronização pendente; a Stripe tentará novamente'},503);
 }else if(['checkout.session.async_payment_failed','checkout.session.expired'].includes(evt.type)){
  await env.STUDIO_DB.prepare("UPDATE studio_checkout_sessions SET payment_status=? WHERE session_id=?").bind(evt.type.includes('failed')?'failed':'expired',obj.id||'').run();
 }else if(evt.type.startsWith('customer.subscription.')){
  await syncSubscription(env,obj.id,evt);
 }else if(['invoice.paid','invoice.payment_failed','invoice.payment_succeeded'].includes(evt.type)){
  const subscription=subscriptionFromInvoice(obj);if(subscription)await syncSubscription(env,subscription,evt);
 }else if(['charge.refunded','charge.dispute.created','radar.early_fraud_warning.created'].includes(evt.type)){
  await recordRisk(env,evt);
 }
 await logEvent(env,evt.id,evt.type);
 return json({ok:true});
}
export default {async fetch(req,env){
 try{
  const path=new URL(req.url).pathname;
  if((path===ROOT||path===ROOT+'/planos/'||path===ROOT+'/planos')&&req.method==='GET')return await planPage(req,env);
  if(path===ROOT+'/health'&&req.method==='GET'){
   const conf=await configuration(env);
   const plans=conf.projectReady?{project:{configured:true,enabled:true}}:{};
   for(const plan of ['weekly','monthly','annual']){
    const stripe=conf.options[plan];
    const configured=conf.mpReady||!!stripe?.stripe_price_id;
    const enabled=conf.mpReady||(conf.ready&&configured&&stripe?.active===1);
    plans[plan]={configured,enabled};
   }
   return json({ok:true,billingLive:conf.ready||conf.mpReady,mercadoPagoReady:conf.mpReady,plans});
  }
  if(path===ROOT+'/checkout/'&&req.method==='POST')return await createCheckout(req,env);
  if(path===ROOT+'/portal/'&&req.method==='POST')return await manage(req,env);
  if(path===ROOT+'/webhook'&&req.method==='POST')return await webhook(req,env);
  return json({error:'Não encontrado'},404);
 }catch(error){console.error(JSON.stringify({type:'studio_billing_error',name:error?.name||'unknown',message:String(error?.message||'').slice(0,100)}));return json({error:'Serviço temporariamente indisponível'},503)}
}};
