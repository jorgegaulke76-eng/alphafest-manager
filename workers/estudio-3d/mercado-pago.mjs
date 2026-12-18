import {linkChannel} from './metricas.mjs';
/* AlphaFest Estúdio 3D: checkout e conciliação da conta de produção do Mercado Pago. */
const ROOT="/estudio-3d/mercadopago-novo";
const APP="3748340846476421", SELLER="188552618";
const HOST="https://alphafest.com.br";
const ENC=new TextEncoder();
const now=()=>Math.floor(Date.now()/1000);
const hex=b=>Array.from(new Uint8Array(b)).map(x=>x.toString(16).padStart(2,"0")).join("");
const hash=async s=>hex(await crypto.subtle.digest("SHA-256",ENC.encode(s)));
const sessionCookie=req=>(req.headers.get("cookie")||"").match(/(?:^|;\s*)afstudio_session=([a-f0-9]{64})(?:;|$)/)?.[1]||null;
const formCsrf=async(req,purpose)=>{const session=sessionCookie(req);return session?hash("afstudio-mp-v1:"+purpose+":"+session):null;};
function safeFormOrigin(req){
 const origin=req.headers.get("origin"),site=req.headers.get("sec-fetch-site");
 if(site==="cross-site"||site==="same-site")return false;
 return origin===HOST||((origin===null||origin==="null")&&site==="same-origin");
}
async function validFormCsrf(req,token,purpose){
 if(!/^[a-f0-9]{64}$/.test(token||""))return false;
 const expected=await formCsrf(req,purpose);if(!expected)return false;
 let diff=0;for(let i=0;i<64;i++)diff|=expected.charCodeAt(i)^token.charCodeAt(i);return diff===0;
}
const numeric=v=>/^\d{1,20}$/.test(String(v??""));
const resource=v=>/^[A-Za-z0-9_-]{1,100}$/.test(String(v??""));
const QA_IDS=new Set(["3947671968","3947671970","3943843961","3943843963","219378039"]);
const TOPICS=new Set(["order","orders","orders_v2","subscription_preapproval","subscription_authorized_payment","subscription_preapproval_plan","payment"]);
const json=(v,status=200)=>Response.json(v,{status,headers:{"cache-control":"no-store","x-content-type-options":"nosniff","referrer-policy":"no-referrer","x-robots-tag":"noindex, nofollow"}});
const config=async env=>await env.STUDIO_DB.prepare("SELECT checkout_enabled,settlement_enabled AS access_enabled FROM studio_mp_merchant_config WHERE application_id=? AND seller_id=?").bind(APP,SELLER).first();
const pilotFor=(db,userId,plan)=>db.prepare(`
 SELECT 1 FROM studio_mp_merchant_pilot
 WHERE application_id=? AND user_id=? AND plan=? AND enabled=1 AND expires_at>unixepoch('now')
`).bind(APP,userId,plan).first();
const cred=env=>typeof env.MP_PRODUCTION_ACCESS_TOKEN==="string"&&env.MP_PRODUCTION_ACCESS_TOKEN.trim().startsWith("APP_USR-")&&typeof env.MP_PRODUCTION_WEBHOOK_SECRET==="string"&&env.MP_PRODUCTION_WEBHOOK_SECRET.trim().length>=16&&env.MP_PRODUCTION_APP_ID===APP&&env.MP_PRODUCTION_SELLER_ID===SELLER;
async function boundedText(req,maxBytes){
 if(!req.body)return "";
 const reader=req.body.getReader(),decoder=new TextDecoder();
 let size=0,result="";
 for(;;){
  const {done,value}=await reader.read();
  if(done)return result+decoder.decode();
  size+=value.byteLength;
  if(size>maxBytes){await reader.cancel().catch(()=>{});return null;}
  result+=decoder.decode(value,{stream:true});
 }
}
async function admin(req,env){
 const m=(req.headers.get("Cookie")||"").match(/(?:^|;\s*)afstudio_session=([a-f0-9]{64})(?:;|$)/);
 if(!m)return null;
 return env.STUDIO_DB.prepare("SELECT u.id FROM studio_sessions s JOIN studio_users u ON u.id=s.user_id JOIN studio_admins a ON a.user_id=u.id WHERE s.session_hash=? AND s.expires_at>? AND u.email_verified_at IS NOT NULL").bind(await hash(m[1]),now()).first();
}
async function api(env,path){
 if(!/^\/(users\/me|v1\/orders\/[A-Za-z0-9_-]+|preapproval\/[A-Za-z0-9_-]+|authorized_payments\/[0-9]+|v1\/payments\/[0-9]+)$/.test(path))throw Error("invalid_path");
 const abort=new AbortController(),timer=setTimeout(()=>abort.abort(),8500);
 const initial="https://api.mercadopago.com"+path;
 const options={method:"GET",headers:{authorization:"Bearer "+env.MP_PRODUCTION_ACCESS_TOKEN.trim(),accept:"application/json"},redirect:"manual",signal:abort.signal};
 try{
  let response=await fetch(initial,options);
  if([301,302,303,307,308].includes(response.status)){
   let target;try{target=new URL(response.headers.get("location")||"",initial)}catch{}
   if(!target||target.origin!=="https://api.mercadopago.com"||target.username||target.password||target.href===initial||(target.pathname!==path&&target.pathname!==path+"/"))return {ok:false,status:response.status,reason:"provider_redirect_rejected",data:{}};
   response=await fetch(target.href,options);
   if([301,302,303,307,308].includes(response.status))return {ok:false,status:response.status,reason:"provider_redirect_repeated",data:{}};
  }
  const data=await response.json().catch(()=>null);
  return {ok:response.ok&&!!data,status:response.status,reason:!data?"invalid_provider_response":response.ok?null:"provider_http_error",data:data||{}};
 }catch(e){return {ok:false,status:null,reason:abort.signal.aborted?"provider_timeout":"provider_connection_error",data:{}}}
 finally{clearTimeout(timer);}
}
function validSeller(u){
 return String(u?.id)===SELLER&&!QA_IDS.has(String(u.id))&&u.site_id==="MLB"&&!u.tags?.includes?.("test_user")&&!String(u.email||"").toLowerCase().endsWith("@testuser.com");
}
async function signature(req,secret,id){
 const requestId=req.headers.get("x-request-id")||"",signature=req.headers.get("x-signature")||"";
 const v=Object.fromEntries(signature.split(",").map(x=>x.trim().split("=")));
 if(!requestId||requestId.length>200||/[;\r\n]/.test(requestId)||!/^\d{10,13}$/.test(v.ts||"")||!/^[a-f0-9]{64}$/i.test(v.v1||""))return false;
 const timestamp=Number(v.ts);if(Math.abs(Date.now()-(timestamp<1e12?timestamp*1000:timestamp))>600000)return false;
 const key=await crypto.subtle.importKey("raw",ENC.encode(secret),{name:"HMAC",hash:"SHA-256"},false,["verify"]);
 const sig=Uint8Array.from(v.v1.match(/../g),x=>parseInt(x,16));
 for(const canonical of new Set([id.toLowerCase(),id]))if(await crypto.subtle.verify("HMAC",key,sig,ENC.encode("id:"+canonical+";request-id:"+requestId+";ts:"+v.ts+";")))return true;
 return false;
}
function validNotice(b,id,topic,app,seller){
 if(!b||!TOPICS.has(topic)||String(b.data?.id)!==id)return false;
 if(b.live_mode!==true&&!(b.live_mode==null&&topic.startsWith("subscription_")))return false;
 if(b.type&&b.type!==topic&&!(["order","orders","orders_v2"].includes(b.type)&&["order","orders","orders_v2"].includes(topic)))return false;
 if(b.application_id!=null&&String(b.application_id)!==String(app))return false;
 if(b.user_id!=null&&String(b.user_id)!==String(seller))return false;
 if(id.startsWith("ORDTST")||QA_IDS.has(String(b.user_id)))return false;
 return true;
}
async function webhook(req,env,url){
 if(!cred(env))return json({error:"production_credentials_required"},503);
 const id=url.searchParams.get("data.id"),topic=url.searchParams.get("type");
 if(!resource(id)||!TOPICS.has(topic))return json({error:"invalid_notice"},400);
 if(!await signature(req,env.MP_PRODUCTION_WEBHOOK_SECRET.trim(),id))return json({error:"invalid_signature"},401);
 if(Number(req.headers.get("content-length")||0)>16384)return json({error:"request_too_large"},413);
 const raw=await boundedText(req,16384);if(raw===null)return json({error:"request_too_large"},413);
 let b;try{b=JSON.parse(raw)}catch{return json({error:"invalid_json"},400)}
 // A valid signature doesn't by itself identify a real payment; the provider's
 // verified production profile and application are required even for ingress.
 const me=await api(env,"/users/me");
 if(!me.ok||!validSeller(me.data))return json({error:"seller_not_verified"},503);
 // Discard test dashboard notifications, without recording access or payment.
 if(b?.live_mode===false)return json({received:true,environment:"test_ignored",access_granted:false});
 const synthetic=(topic==="payment"&&id==="999999999999999")||(["order","orders","orders_v2"].includes(topic)&&id==="ORDTST999999999999999999999999");
 if(synthetic&&String(b?.data?.id)===id&&(!b.application_id||String(b.application_id)===APP))return json({received:true,environment:"production_staging",simulation:true,access_granted:false});
 if(!validNotice(b,id,topic,env.MP_PRODUCTION_APP_ID,me.data.id))return json({error:"unverified_notice"},422);
 const cfg=await config(env);
 if(cfg?.access_enabled!==1)return json({error:"settlement_not_released"},503);
 // Save only event metadata; no personal details or provider payload.
 const eventKey=await hash(APP+"|"+topic+"|"+id+"|"+String(b.id||"")+"|"+String(b.action||"")+"|"+String(b.date_created||""));
 await env.STUDIO_DB.prepare("INSERT INTO studio_mp_webhook_events(event_key,event_type,provider_resource_id,processing_status) VALUES(?,?,?,'received') ON CONFLICT(event_key) DO NOTHING").bind(eventKey,topic,id).run();

 let state;try{state=await settleEvent(env,topic,id,String(me.data.id));}catch{state="failed";}
 await env.STUDIO_DB.prepare("UPDATE studio_mp_webhook_events SET processing_status=?,processed_at=CURRENT_TIMESTAMP WHERE event_key=?").bind(state,eventKey).run();
 if(state==="failed")return json({received:true,settlement:"retry_required"},503);
 return json({received:true,environment:"production",settlement:state});
}
async function diagnostic(req,env){
 if(!await admin(req,env))return json({error:"admin_login_required"},403);
 const c=await config(env);
 const result={environment:"production",checkout_enabled:c?.checkout_enabled===1&&c?.access_enabled===1&&cred(env),checkout_configured:c?.checkout_enabled===1,access_configured:c?.access_enabled===1,access_token_configured:!!env.MP_PRODUCTION_ACCESS_TOKEN,webhook_secret_configured:!!env.MP_PRODUCTION_WEBHOOK_SECRET,application_configured:env.MP_PRODUCTION_APP_ID===APP,merchant_pinned:env.MP_PRODUCTION_SELLER_ID===SELLER,verified_seller:false,settlement_implemented:true,settlement_ready:false};
 const pending=await env.STUDIO_DB.prepare("SELECT COUNT(*) AS total, SUM(CASE WHEN provider_order_id IS NULL AND provider_subscription_id IS NULL THEN 1 ELSE 0 END) AS missing_provider_id, SUM(CASE WHEN expires_at<unixepoch('now') THEN 1 ELSE 0 END) AS expired FROM studio_mp_checkout_intents WHERE application_id=? AND seller_id=? AND status IN ('pending','created','review')").bind(APP,SELLER).first();
 result.pending_checkout_audit={total:pending?.total||0,missing_provider_id:pending?.missing_provider_id||0,expired:pending?.expired||0};
 result.credential_format_valid=cred(env);
 if(result.credential_format_valid){
  const me=await api(env,"/users/me");
  result.provider_http=me.status;
  result.verified_seller=!!(me.ok&&validSeller(me.data));
  result.provider_result=me.reason||(result.verified_seller?"verified":"seller_identity_not_confirmed");
  if(result.verified_seller){result.seller_id=String(me.data.id);result.merchant_pin_matches=result.seller_id===env.MP_PRODUCTION_SELLER_ID;result.settlement_ready=c?.access_enabled===1;}
 }
 return json(result);
}
async function inspectPendingOrder(req,env){
 if(!await admin(req,env))return json({error:"admin_login_required"},403);
 const row=await env.STUDIO_DB.prepare("SELECT provider_order_id,plan,status,created_at,expires_at FROM studio_mp_checkout_intents WHERE application_id=? AND seller_id=? AND status IN ('pending','created','review') ORDER BY created_at DESC LIMIT 1").bind(APP,SELLER).first();
 if(!row)return json({pending:false});
 const result={pending:true,plan:row.plan,local_status:row.status,expired_locally:row.expires_at<now(),has_provider_order:!!row.provider_order_id};
 if(row.plan!=='weekly'||!row.provider_order_id)return json({...result,provider_status:"manual_review_required"});
 if(!cred(env))return json({...result,provider_status:"credentials_unavailable"},503);
 const me=await api(env,"/users/me");if(!me.ok||!validSeller(me.data))return json({...result,provider_status:"seller_unverified"},503);
 const remote=await api(env,"/v1/orders/"+row.provider_order_id);
 if(!remote.ok)return json({...result,provider_status:"lookup_failed",provider_http:remote.status},503);
 const o=remote.data;
 const valid=String(o?.id)===row.provider_order_id&&String(o?.user_id??o?.collector_id??'')===SELLER&&o?.currency==='BRL';
 return json({...result,provider_status:valid?String(o.status||'unknown'):'identity_mismatch',provider_status_detail:valid?String(o.status_detail||'unknown'):'unknown',provider_verified:valid});
}
const PLANS=Object.freeze({project:{cents:990,label:"Projeto avulso por 24 horas",months:0},weekly:{cents:1490,label:"Passe semanal",months:0},monthly:{cents:3990,label:"Assinatura mensal",months:1},annual:{cents:39900,label:"Assinatura anual",months:12}});
const cents=v=>/^\d{1,9}(?:\.\d{1,2})?$/.test(String(v))?Math.round(Number(v)*100):null;
const realOrder=id=>/^ORD[A-Z0-9]{8,100}$/.test(String(id??""))&&!String(id).startsWith("ORDTST");
const payableOrder=o=>["created","action_required"].includes(o.status)&&
 !(o.transactions?.payments||[]).some(payment=>["processed","processing","in_process","pending"].includes(payment.status));
const planReturn=()=>checkoutRedirect(HOST+"/estudio-3d/pagamentos/planos/?retorno=mp_pagamento");
const orderCheckout=o=>safeCheckout(o.checkout_url||"https://www.mercadopago.com.br/checkout/v1/redirect?order_id="+o.id,o.id,"weekly");
const amt=p=>(p.cents/100).toFixed(2);
const safeCheckout=(raw,id,plan)=>{
 try{
  const u=new URL(raw);if(u.username||u.password||u.hash)return null;
  if(u.origin!=="https://www.mercadopago.com.br"&&(plan==="weekly"||u.origin!=="https://www.mercadopago.com"))return null;
  const weekly=plan==="weekly";
  if(weekly?(u.pathname!=="/checkout/v1/redirect"||u.searchParams.get("order_id")!==id):(u.pathname!=="/subscriptions/checkout"||u.searchParams.get("preapproval_id")!==id))return null;
  return u.href;
 }catch{return null}
};
function orderIdentity(o,row,seller){
 return String(seller)===SELLER&&String(row.application_id)===APP&&["weekly","project"].includes(row.plan)&&realOrder(o?.id)&&o?.external_reference===row.reference&&String(o.integration_data?.application_id)===String(row.application_id)&&o.currency==="BRL"&&cents(o.total_amount)===row.expected_amount_cents&&o.live_mode!==false&&String(row.seller_id)===String(seller)&&String(o.user_id??o.collector_id??"")===String(seller)&&(!o.collector_id||String(o.collector_id)===String(seller));
}
function subscriptionIdentity(o,row,seller){
 const p=PLANS[row.plan],a=o?.auto_recurring;
 return String(seller)===SELLER&&String(row.application_id)===APP&&!!p&&p.months>0&&resource(o?.id)&&o.external_reference===row.reference&&String(o.application_id)===String(row.application_id)&&String(o.collector_id)===String(seller)&&String(row.seller_id)===String(seller)&&o.live_mode!==false&&a?.currency_id==="BRL"&&Number(a.frequency)===p.months&&a.frequency_type==="months"&&cents(a.transaction_amount)===p.cents;
}
function payloadFor(plan,email,ref){
 const s=PLANS[plan],label="AlphaFest Estúdio 3D - "+s.label;
 if(!s.months)return {type:"online",processing_mode:"manual",total_amount:amt(s),description:label,external_reference:ref,items:[{title:label,unit_price:amt(s),quantity:1}],config:{online:{success_url:HOST+ROOT+"/retorno",failure_url:HOST+ROOT+"/retorno",pending_url:HOST+ROOT+"/retorno",auto_return:"approved"}}};
 return {reason:label,payer_email:email,external_reference:ref,status:"pending",auto_recurring:{frequency:s.months,frequency_type:"months",transaction_amount:s.cents/100,currency_id:"BRL"},back_url:HOST+ROOT+"/retorno"};
}
// Preserve method, payload and idempotency key across only same-API canonical redirects.
async function providerRequest(env,url,opts){
 const initial=new URL(url);if(initial.origin!=="https://api.mercadopago.com")throw Error("provider_host");
 const options={...opts,redirect:"manual"};
 let r=await fetch(initial.href,options);
 if([301,302,303,307,308].includes(r.status)){
  let next;try{next=new URL(r.headers.get("location")||"",initial.href)}catch{}
  const canon=p=>p.replace(/\/$/,"");
  if(!next||next.origin!==initial.origin||next.username||next.password||canon(next.pathname)!==canon(initial.pathname)||next.hash||next.href===initial.href)return {response:r,reason:"redirect_rejected"};
  if(next.search&&next.search!==initial.search)return {response:r,reason:"redirect_query_rejected"};
  if(!next.search)next.search=initial.search;
  if(next.href===initial.href)return {response:r,reason:"redirect_repeated"};
  r=await fetch(next.href,options);
  if([301,302,303,307,308].includes(r.status))return {response:r,reason:"redirect_repeated"};
 }
 return {response:r,reason:null};
}
async function createProvider(env,path,payload,key){
 if(!["/v1/orders","/preapproval"].includes(path))throw Error("invalid_path");
 const c=new AbortController(),timer=setTimeout(()=>c.abort(),15000);
 try{
  const result=await providerRequest(env,"https://api.mercadopago.com"+path,{method:"POST",headers:{"authorization":"Bearer "+env.MP_PRODUCTION_ACCESS_TOKEN.trim(),"content-type":"application/json",accept:"application/json","X-Idempotency-Key":key},body:JSON.stringify(payload),signal:c.signal});
  const r=result.response;return {ok:r.ok&&!result.reason,status:r.status,reason:result.reason,data:await r.json().catch(()=>({}))};
 }catch{return {ok:false,status:0,reason:c.signal.aborted?"timeout":"connection_error",data:{}}}finally{clearTimeout(timer)}
}
async function member(req,env){
 const m=(req.headers.get("cookie")||"").match(/(?:^|;\s*)afstudio_session=([a-f0-9]{64})(?:;|$)/);
 if(!m)return null;
 return env.STUDIO_DB.prepare("SELECT u.id,u.email,e.access_level,e.revoked_at FROM studio_sessions s JOIN studio_users u ON u.id=s.user_id LEFT JOIN studio_entitlements e ON e.user_id=u.id WHERE s.session_hash=? AND s.expires_at>? AND u.email_verified_at IS NOT NULL").bind(await hash(m[1]),now()).first();
}
async function initiateCheckout(req,env,ctx){
 const cfg=await config(env);
 if(cfg?.access_enabled!==1||!cred(env))return json({error:"checkout_disabled"},503);
 if(!safeFormOrigin(req))return json({error:"invalid_origin"},403);
 const u=await member(req,env);
 if(!u)return json({error:"login_required"},401);
 if(u.access_level==="lifetime"&&!u.revoked_at)return json({error:"lifetime_access"},409);
 if(String(u.email).toLowerCase().endsWith("@testuser.com"))return json({error:"test_account"},403);
 if(!String(req.headers.get("content-type")||"").includes("application/x-www-form-urlencoded")||Number(req.headers.get("content-length")||0)>4096)return json({error:"invalid_body"},400);
 const raw=await boundedText(req,4096);if(raw===null)return json({error:"invalid_body"},413);
 const form=new URLSearchParams(raw);if(!await validFormCsrf(req,form.get("csrf"),"checkout"))return json({error:"invalid_form_refresh_required"},403);
 const plan=form.get("plan");
 if(!Object.hasOwn(PLANS,plan||""))return json({error:"invalid_plan"},400);
 const project=plan==="project",oneTime=!PLANS[plan].months;
 const projectId=form.get("project_id"),artwork=form.get("artwork_hash");
 if(project){
  if(!cfg.checkout_enabled||!(await env.STUDIO_DB.prepare("SELECT checkout_enabled FROM studio_mp_project_config WHERE id=1").first())?.checkout_enabled)return json({error:"checkout_disabled"},503);
  if(!/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/.test(projectId)||!/^[a-f0-9]{64}$/.test(artwork))return json({error:"select_saved_project"},400);
 }
 const privatePilot=cfg.checkout_enabled!==1;
 if(privatePilot&&!await pilotFor(env.STUDIO_DB,u.id,plan))return json({error:"checkout_disabled"},503);
 const me=await api(env,"/users/me");
 if(!me.ok||!validSeller(me.data))return json({error:"seller_not_verified"},503);
 const seller=String(me.data.id);
 // Reconcile existing checkouts against the authoritative provider before retrying.
 // Uncertain states remain locked; elapsed time alone never cancels a payment.
 const existingProject=await env.STUDIO_DB.prepare("SELECT * FROM studio_mp_project_orders WHERE user_id=? AND status IN ('pending','created','review') LIMIT 1").bind(u.id).first();
 if(existingProject){
  const {provider_order_id:id}=existingProject;
  if(!id)return planReturn();
  const response=await api(env,"/v1/orders/"+id);
  if(!response.ok)return json({error:"provider_reconciliation_unavailable"},503);
  const result=await applyOrder(env,id,seller,response.data);
  const current=await env.STUDIO_DB.prepare("SELECT * FROM studio_mp_project_orders WHERE provider_order_id=?").bind(id).first();
  if(current.status!=="cancelled"){
   if(!project||result!=="verified"||current.status!=="created"||current.expires_at<=now()||
      current.project_id!==projectId||current.artwork_hash!==artwork||!payableOrder(response.data))return planReturn();
   const target=orderCheckout(response.data);
   return target?checkoutRedirect(target):planReturn();
  }
 }
 const open=await env.STUDIO_DB.prepare("SELECT * FROM studio_mp_checkout_intents WHERE user_id=? AND application_id='3748340846476421' AND seller_id='188552618' AND status IN ('pending','created','review') ORDER BY created_at DESC LIMIT 1").bind(u.id).first();
 if(open){
  if(!strictIntent(open,env,seller))return json({error:"existing_checkout_requires_review"},409);
  if(open.plan==='weekly'&&open.provider_order_id){
   const reply=await api(env,"/v1/orders/"+open.provider_order_id);
   if(!reply.ok)return json({error:"provider_reconciliation_unavailable"},503);
   const outcome=await applyOrder(env,open.provider_order_id,seller,reply.data);
   if(outcome==='failed')return json({error:"provider_reconciliation_unavailable"},503);
   if(outcome==='review')return json({error:"existing_checkout_requires_review"},409);
   const current=await getIntent(env.STUDIO_DB,"provider_order_id",open.provider_order_id);
   if(plan==="weekly"&&current?.status==="created"&&current.expires_at>now()&&outcome==="verified"&&payableOrder(reply.data)){
    const target=orderCheckout(reply.data);
    if(target)return checkoutRedirect(target);
   }
   if(current?.status!=="cancelled"||outcome==="applied")return planReturn();
  }else if(open.plan!=='weekly'&&open.provider_subscription_id){
   const result=await getSubscription(env,open.provider_subscription_id,seller);
   if(result.status)return json({error:"existing_checkout_requires_review"},409);
   if(result.sub.status==='cancelled'){
    await syncSubscription(env.STUDIO_DB,open,result.sub);
   }else if(result.sub.status==="pending"&&open.plan===plan&&open.status==="created"&&open.expires_at>now()){
    const target=safeCheckout(result.sub.init_point,result.sub.id,plan);
    if(target)return checkoutRedirect(target);
   }
  }
 }
 const p=PLANS[plan],ref=(project?"af-proj-":"af-prod-")+crypto.randomUUID(),at=now();
 const table=project?"studio_mp_project_orders":"studio_mp_checkout_intents";
 // A single D1 statement reserves the checkout before contacting provider.
 // Any open/uncertain checkout or current access blocks repeated billing.
 const lock=await env.STUDIO_DB.prepare(`INSERT INTO ${table}(reference,user_id,plan,expected_amount_cents,seller_id,application_id,created_at,expires_at,status${project?",project_id,artwork_hash":""})
 SELECT ?,?,?,?,?,?,?,?,'pending'${project?",?,?":""}
 WHERE EXISTS(
  SELECT 1 FROM studio_mp_merchant_config c
  WHERE c.application_id=? AND c.seller_id=? AND c.settlement_enabled=1
  AND (c.checkout_enabled=1 OR EXISTS(
   SELECT 1 FROM studio_mp_merchant_pilot p
   WHERE p.application_id=c.application_id AND p.plan=? AND p.user_id=?
   AND p.enabled=1 AND p.expires_at>unixepoch('now')
  ))
 )
 AND NOT EXISTS(SELECT 1 FROM studio_mp_project_orders WHERE user_id=? AND status IN ('pending','created','review'))
 ${project?"AND EXISTS(SELECT 1 FROM studio_mp_project_config WHERE id=1 AND checkout_enabled=1) AND NOT EXISTS(SELECT 1 FROM studio_mp_project_access WHERE user_id=? AND project_id=?)":""}
 AND NOT EXISTS(SELECT 1 FROM studio_entitlements WHERE user_id=? AND access_level='lifetime' AND revoked_at IS NULL)
 AND NOT EXISTS(SELECT 1 FROM studio_mp_checkout_intents WHERE user_id=? AND application_id='3748340846476421' AND seller_id='188552618' AND status IN ('pending','created','review'))
 AND NOT EXISTS(SELECT 1 FROM studio_mp_valid_access WHERE user_id=?)
 AND NOT EXISTS(SELECT 1 FROM studio_mp_subscriptions WHERE user_id=? AND provider_status IN ('authorized','paused','pending'))
 AND NOT EXISTS(SELECT 1 FROM studio_subscriptions WHERE user_id=? AND status IN ('active','trialing','past_due','unpaid','incomplete'))
 AND NOT EXISTS(SELECT 1 FROM studio_weekly_passes WHERE user_id=? AND status='active' AND expires_at>unixepoch('now'))
 AND NOT EXISTS(SELECT 1 FROM studio_checkout_sessions WHERE user_id=? AND payment_status='unpaid' AND unixepoch(created_at)>unixepoch('now')-86400)
 `).bind(ref,u.id,plan,p.cents,seller,String(env.MP_PRODUCTION_APP_ID),at,at+86400,...(project?[projectId,artwork]:[]),APP,seller,plan,u.id,u.id,...(project?[u.id,projectId]:[]),u.id,u.id,u.id,u.id,u.id,u.id,u.id).run();
 if(!lock.meta?.changes)return json({error:"existing_access_or_checkout"},409);
 linkChannel(ctx,req,env,"checkout",ref);
 const row={reference:ref,user_id:u.id,plan,expected_amount_cents:p.cents,seller_id:seller,application_id:String(env.MP_PRODUCTION_APP_ID)};
 let remote;
 try{remote=await createProvider(env,oneTime?"/v1/orders":"/preapproval",payloadFor(plan,u.email,ref),ref.slice(8))}
 catch{await env.STUDIO_DB.prepare("UPDATE "+table+" SET status='review' WHERE reference=? AND status='pending'").bind(ref).run();return json({error:"checkout_uncertain"},502)}
 let o=remote.data;
 // A create response can contain only the ID. Verify it against the stored reference.
 if(oneTime&&remote.ok&&realOrder(o?.id)&&!orderIdentity(o,row,seller)){
  const lookup=await api(env,"/v1/orders/"+o.id);
  if(lookup.ok&&lookup.data.id===o.id)o=lookup.data;
 }
 const identity=remote.ok&&(oneTime?orderIdentity(o,row,seller)&&payableOrder(o):subscriptionIdentity(o,row,seller)&&o.status==="pending");
 const checkout=identity&&(oneTime?orderCheckout(o):safeCheckout(o.init_point,o.id,plan));
 if(!checkout){await env.STUDIO_DB.prepare("UPDATE "+table+" SET status='review' WHERE reference=? AND status='pending'").bind(ref).run();return json({error:"checkout_uncertain"},502)}
 const column=oneTime?"provider_order_id":"provider_subscription_id";
 const saved=await env.STUDIO_DB.prepare("UPDATE "+table+" SET "+column+"=?,status='created' WHERE reference=? AND status='pending'").bind(o.id,ref).run();
 if(!saved.meta?.changes){
  const current=project?await env.STUDIO_DB.prepare("SELECT reference,status FROM studio_mp_project_orders WHERE provider_order_id=?").bind(o.id).first():await getIntent(env.STUDIO_DB,column,o.id);
  if(current?.reference!==ref)return json({error:"checkout_uncertain"},409);
  if(current.status!=="created")return planReturn();
 }
 return checkoutRedirect(checkout);
}

const checkoutRedirect=location=>new Response(null,{status:303,headers:{location,"cache-control":"no-store","referrer-policy":"no-referrer"}});

// Production settlement: grants depend on the stored intent and authoritative provider response.
// Never use a webhook payload as proof that a payment is approved.
const TEST_NOTICE_ID="999999999999999";
const ORDER_TOPICS=new Set(["order","orders","orders_v2"]);
const TERMINAL_PAY=new Set(["refunded","charged_back","in_mediation","partially_refunded","disputed"]);
const timestamp=v=>{const t=Date.parse(v||"");return Number.isFinite(t)?Math.floor(t/1000):null};
const approvedTime=(v,at)=>{const t=timestamp(v);return t!=null&&t<=at+300?t:null};
const paymentId=v=>{const value=String(v??"").replace(/\.0+$/,"");return numeric(value)?value:null;};
const realPaymentId=v=>resource(v)&&!String(v).startsWith("PAYTST")?String(v):null;
const iso=t=>new Date(t*1000).toISOString();
function strictIntent(row,env,seller){
 return env.MP_PRODUCTION_APP_ID===APP&&env.MP_PRODUCTION_SELLER_ID===SELLER&&String(seller)===SELLER&&!!row&&/^af-prod-[a-f0-9-]{36}$/.test(row.reference)&&Object.hasOwn(PLANS,row.plan)&&row.expected_amount_cents===PLANS[row.plan].cents&&String(row.application_id)===String(env.MP_PRODUCTION_APP_ID)&&String(row.seller_id)===String(seller)&&["created","completed","review"].includes(row.status);
}
function orderProof(o,row,at=now()){
 const list=Array.isArray(o?.transactions?.payments)?o.transactions.payments:[];
 const terminal=TERMINAL_PAY.has(o?.status)||TERMINAL_PAY.has(o?.status_detail)||list.some(p=>TERMINAL_PAY.has(p.status)||TERMINAL_PAY.has(p.status_detail));
 const matching=list.filter(p=>realPaymentId(p.id)&&p.status==="processed"&&p.status_detail==="accredited"&&cents(p.amount)===row.expected_amount_cents&&cents(p.paid_amount)===row.expected_amount_cents);
 const approved=!terminal&&o.status==="processed"&&o.status_detail==="accredited"&&cents(o.total_paid_amount)===row.expected_amount_cents&&matching.length===1;
 const updated=approvedTime(o.last_updated_date||o.date_last_updated,at);
 // If no provider approval timestamp is available, require the authoritative order-update timestamp.
 const start=approvedTime(matching[0]?.date_approved,at)??updated;
 const dateOK=start!=null&&start>=row.created_at-300&&start<=at+300;
 return {approved:approved&&dateOK,terminal,payment:approved&&dateOK?realPaymentId(matching[0].id):null,updated:updated??at,start,end:start==null?null:start+(row.plan==="project"?86400:604800)};
}
function addMonthsClamped(epoch,months){
 const d=new Date(epoch*1000),day=d.getUTCDate();
 d.setUTCDate(1);d.setUTCMonth(d.getUTCMonth()+months);
 const last=new Date(Date.UTC(d.getUTCFullYear(),d.getUTCMonth()+1,0)).getUTCDate();
 d.setUTCDate(Math.min(day,last));return Math.floor(d.getTime()/1000);
}
function invoiceProof(bill,sub,tx,row,seller,at=now()){
 const p=PLANS[row.plan];
 const linked=paymentId(bill?.payment?.id)&&paymentId(bill?.payment?.id)===paymentId(tx?.id)&&bill.preapproval_id===sub?.id&&row.provider_subscription_id===sub?.id&&paymentId(sub?.payer_id)&&!QA_IDS.has(String(sub.payer_id))&&String(tx?.payer?.id)===String(sub.payer_id)&&String(tx?.collector_id)===String(seller);
 const value=!!p&&p.months>0&&cents(bill?.transaction_amount)===p.cents&&cents(tx?.transaction_amount)===p.cents&&bill.currency_id==="BRL"&&tx.currency_id==="BRL";
 const terminal=TERMINAL_PAY.has(tx?.status)||TERMINAL_PAY.has(tx?.status_detail)||TERMINAL_PAY.has(bill?.payment?.status)||Number(tx?.transaction_amount_refunded||0)>0;
 const start=approvedTime(tx?.date_approved,at);
 const debit=timestamp(bill?.debit_date);
 // The paid recurring period follows the invoice billing date, not the arrival of a webhook.
 // Cap by the next scheduled debit if it falls inside that period.
 let end=debit!=null&&p?.months?addMonthsClamped(debit,p.months):null;
 const next=timestamp(sub?.next_payment_date);
 if(next!=null&&debit!=null&&next>debit&&end!=null)end=Math.min(end,next);
 const dateOK=start!=null&&debit!=null&&end!=null&&end>start&&debit<=start+86400&&start>=row.created_at-300;
 const approved=!!(linked&&value&&tx.live_mode===true&&!terminal&&bill.status==="processed"&&bill.payment.status==="approved"&&tx.status==="approved"&&tx.status_detail==="accredited"&&["authorized","paused","cancelled"].includes(sub.status)&&dateOK);
 return {approved,terminal:!!(linked&&value&&tx.live_mode===true&&terminal),linked:!!linked,value:!!value,payment:paymentId(tx?.id),invoice:paymentId(bill?.id),updated:timestamp(tx?.date_last_updated||bill?.last_modified)||at,start,end};
}
async function getIntent(db,field,id){
 if(!["provider_order_id","provider_subscription_id"].includes(field))throw Error("bad_column");
 return db.prepare("SELECT * FROM studio_mp_checkout_intents WHERE "+field+"=?").bind(id).first();
}
async function recoverIntent(env,field,o,seller){
 // A signed webhook can arrive before the checkout response has been stored.
 const row=await env.STUDIO_DB.prepare("SELECT * FROM studio_mp_checkout_intents WHERE reference=?").bind(String(o?.external_reference||"")).first();
 if(!row||row[field]||!["pending","review"].includes(row.status)||!strictIntent({...row,status:"created"},env,seller))return null;
 const matches=field==="provider_order_id"?orderIdentity(o,row,seller):subscriptionIdentity(o,row,seller);
 if(!matches)return null;
 await env.STUDIO_DB.prepare("UPDATE studio_mp_checkout_intents SET "+field+"=?,status='created' WHERE reference=? AND "+field+" IS NULL AND status IN ('pending','review')").bind(o.id,row.reference).run();
 return getIntent(env.STUDIO_DB,field,o.id);
}
function subscriptionWrite(db,row,sub,end=null){
 // Retain previously paid period after cancellation; never create access from status alone.
 return db.prepare(`INSERT INTO studio_mp_subscriptions(provider_subscription_id,user_id,plan,provider_status,current_period_end,cancel_at_period_end,live_mode)
 VALUES(?,?,?,?,?,?,1) ON CONFLICT(provider_subscription_id) DO UPDATE SET
 provider_status=CASE WHEN studio_mp_subscriptions.provider_status='cancelled' THEN 'cancelled' WHEN studio_mp_subscriptions.provider_status='authorized' AND excluded.provider_status='pending' THEN 'authorized' ELSE excluded.provider_status END,
 current_period_end=CASE WHEN excluded.current_period_end IS NULL THEN studio_mp_subscriptions.current_period_end WHEN studio_mp_subscriptions.current_period_end IS NULL OR unixepoch(excluded.current_period_end)>unixepoch(studio_mp_subscriptions.current_period_end) THEN excluded.current_period_end ELSE studio_mp_subscriptions.current_period_end END,
 cancel_at_period_end=CASE WHEN studio_mp_subscriptions.provider_status='cancelled' OR excluded.provider_status='cancelled' THEN 1 ELSE excluded.cancel_at_period_end END,updated_at=CURRENT_TIMESTAMP
 WHERE studio_mp_subscriptions.user_id=excluded.user_id AND studio_mp_subscriptions.plan=excluded.plan AND studio_mp_subscriptions.live_mode=1`).bind(sub.id,row.user_id,row.plan,sub.status,end==null?null:iso(end),sub.status==="cancelled"?1:0);
}
async function syncSubscription(db,row,sub){
 const writes=[subscriptionWrite(db,row,sub)];
 // Close the checkout only on a verified cancellation. Keep any paid period
 // and the provider link so that subsequent invoice and refund events still work.
 if(sub.status==="cancelled"){
  writes.push(db.prepare(`UPDATE studio_mp_checkout_intents SET status='completed'
   WHERE reference=? AND user_id=? AND provider_subscription_id=? AND status IN ('created','review')`
  ).bind(row.reference,row.user_id,sub.id));
 }
 await db.batch(writes);
}
function paymentStatements(db,row,proof,sub=null){
 const id=proof.payment,inv=proof.invoice||null;
 if(!id||(!proof.approved&&!proof.terminal)||proof.approved&&(!proof.start||!proof.end||proof.end<=proof.start))throw Error("unverified_receipt");
 const st=proof.terminal?"revoked":"approved";
 const statements=[
 db.prepare(`INSERT INTO studio_mp_payments(provider_payment_id,user_id,plan,amount_cents,currency,provider_status,live_mode,verified_at,refunded_at)
 VALUES(?,?,?,?,'BRL',?,1,CURRENT_TIMESTAMP,CASE WHEN ?=1 THEN CURRENT_TIMESTAMP END)
 ON CONFLICT(provider_payment_id) DO NOTHING`).bind(id,row.user_id,row.plan,row.expected_amount_cents,st,proof.terminal?1:0),
 db.prepare(`INSERT INTO studio_mp_payment_links(provider_payment_id,reference,provider_invoice_id,provider_updated_at,terminal)
 SELECT provider_payment_id,?,?,?,? FROM studio_mp_payments WHERE provider_payment_id=? AND user_id=? AND plan=? AND amount_cents=? AND live_mode=1
 ON CONFLICT(provider_payment_id) DO UPDATE SET
 provider_updated_at=MAX(studio_mp_payment_links.provider_updated_at,excluded.provider_updated_at),
 terminal=MAX(studio_mp_payment_links.terminal,excluded.terminal)
 WHERE studio_mp_payment_links.reference=excluded.reference AND studio_mp_payment_links.provider_invoice_id IS excluded.provider_invoice_id`).bind(row.reference,inv,proof.updated,proof.terminal?1:0,id,row.user_id,row.plan,row.expected_amount_cents),
 db.prepare(`UPDATE studio_mp_payments SET provider_status=CASE WHEN ?=1 THEN 'revoked' ELSE 'approved' END,
 refunded_at=CASE WHEN ?=1 THEN COALESCE(refunded_at,CURRENT_TIMESTAMP) ELSE refunded_at END,updated_at=CURRENT_TIMESTAMP
 WHERE provider_payment_id=? AND user_id=? AND plan=? AND EXISTS(SELECT 1 FROM studio_mp_payment_links l WHERE l.provider_payment_id=studio_mp_payments.provider_payment_id AND l.reference=? AND l.provider_invoice_id IS ? AND (l.terminal=0 OR ?=1))`).bind(proof.terminal?1:0,proof.terminal?1:0,id,row.user_id,row.plan,row.reference,inv,proof.terminal?1:0)
 ];
 if(proof.terminal){
  statements.push(db.prepare("UPDATE studio_mp_paid_periods SET revoked_at=COALESCE(revoked_at,unixepoch('now')) WHERE provider_payment_id=? AND reference=? AND provider_invoice_id IS ?").bind(id,row.reference,inv));
  return statements;
 }
 if(sub)statements.push(subscriptionWrite(db,row,sub,proof.end));
 statements.push(db.prepare(`INSERT OR IGNORE INTO studio_mp_paid_periods(provider_payment_id,reference,provider_invoice_id,starts_at,ends_at)
 SELECT p.provider_payment_id,l.reference,l.provider_invoice_id,?,? FROM studio_mp_payments p JOIN studio_mp_payment_links l ON l.provider_payment_id=p.provider_payment_id
 WHERE p.provider_payment_id=? AND p.user_id=? AND p.plan=? AND p.provider_status='approved' AND p.refunded_at IS NULL AND l.reference=? AND l.provider_invoice_id IS ? AND l.terminal=0`).bind(proof.start,proof.end,id,row.user_id,row.plan,row.reference,inv));
 statements.push(db.prepare("UPDATE studio_mp_checkout_intents SET status='completed' WHERE reference=? AND status IN ('created','completed','review') AND EXISTS(SELECT 1 FROM studio_mp_paid_periods a WHERE a.reference=studio_mp_checkout_intents.reference AND a.provider_payment_id=? AND a.revoked_at IS NULL)").bind(row.reference,id));
 return statements;
}
async function revokeOrder(db,row){
 await db.batch([
 db.prepare("UPDATE studio_mp_payment_links SET terminal=1 WHERE reference=?").bind(row.reference),
 db.prepare("UPDATE studio_mp_payments SET provider_status='revoked',refunded_at=COALESCE(refunded_at,CURRENT_TIMESTAMP),updated_at=CURRENT_TIMESTAMP WHERE provider_payment_id IN (SELECT provider_payment_id FROM studio_mp_payment_links WHERE reference=?)").bind(row.reference),
 db.prepare("UPDATE studio_mp_paid_periods SET revoked_at=COALESCE(revoked_at,unixepoch('now')) WHERE reference=?").bind(row.reference),
 db.prepare("UPDATE studio_mp_checkout_intents SET status='cancelled' WHERE reference=?").bind(row.reference)
 ]);
}
async function settleOrder(env,id,seller){
 if(!realOrder(id))return "ignored";
 const reply=await api(env,"/v1/orders/"+id);
 if(!reply.ok){
  if(reply.status===404&&!await getIntent(env.STUDIO_DB,"provider_order_id",id))return "ignored";
  return "failed";
 }
 return applyOrder(env,id,seller,reply.data);
}
async function applyProjectOrder(db,id,seller,o){
 const row=await db.prepare("SELECT * FROM studio_mp_project_orders WHERE reference=?").bind(o.external_reference).first();
 if(!row)return "ignored";
 if(o.id!==id||!orderIdentity(o,row,seller)||(row.provider_order_id&&row.provider_order_id!==id))return "review";
 const proof=orderProof(o,row);
 if(proof.terminal||Number(o.refunded_amount)>0||o.transactions?.payments?.some(p=>Number(p.refunded_amount)>0)){
  await db.prepare("UPDATE studio_mp_project_orders SET status='revoked',provider_order_id=? WHERE reference=? AND (provider_order_id IS NULL OR provider_order_id=?)").bind(id,row.reference,id).run();
  return "applied";
 }
 if(row.status==="revoked"||row.status==="cancelled")return "ignored";
 if(row.status==="approved")return proof.approved&&proof.payment===row.provider_payment_id?"applied":"review";
 if(!proof.approved){
  const status=["canceled","cancelled","expired"].includes(o.status)?"cancelled":"created";
  await db.prepare("UPDATE studio_mp_project_orders SET status=?,provider_order_id=? WHERE reference=? AND status IN ('pending','created','review') AND (provider_order_id IS NULL OR provider_order_id=?)").bind(status,id,row.reference,id).run();
  return "verified";
 }
 // Conditional write makes the first approval time immutable, also under webhook retries.
 const saved=await db.prepare(`UPDATE studio_mp_project_orders SET status='approved',provider_order_id=?,provider_payment_id=?,
 starts_at=?,ends_at=?,verified_at=unixepoch('now') WHERE reference=? AND status IN ('pending','created','review')
 AND (provider_order_id IS NULL OR provider_order_id=?)
 AND NOT EXISTS(SELECT 1 FROM studio_mp_payments WHERE provider_payment_id=?)
 AND NOT EXISTS(SELECT 1 FROM studio_mp_project_orders WHERE provider_payment_id=?)`)
 .bind(id,proof.payment,proof.start,proof.end,row.reference,id,proof.payment,proof.payment).run();
 return saved.meta?.changes?"applied":"review";
}
async function applyOrder(env,id,seller,o){
 if(/^af-proj-[a-f0-9-]{36}$/.test(o.external_reference))return applyProjectOrder(env.STUDIO_DB,id,seller,o);
 const db=env.STUDIO_DB;
 let row=await getIntent(db,"provider_order_id",id);
 if(o.id!==id)return "review";
 row??=await recoverIntent(env,"provider_order_id",o,seller);
 if(!row)return "ignored";
 if(!strictIntent({...row,status:row.status==="cancelled"?"completed":row.status},env,seller))return "review";
 if(!orderIdentity(o,row,seller))return "review";
 const p=orderProof(o,row);
 if(p.terminal){await revokeOrder(db,row);return "applied"}
 if(row.status==="cancelled")return "ignored";
 if(!p.approved){
  if(["canceled","cancelled","expired"].includes(o.status))await db.prepare("UPDATE studio_mp_checkout_intents SET status='cancelled' WHERE reference=? AND status IN ('created','review')").bind(row.reference).run();
  return "verified";
 }
 await db.batch(paymentStatements(db,row,p));
 return "applied";
}
async function checkoutReturn(req,env){
 // Redirect parameters do not identify a purchase or prove that money changed hands.
 const u=await member(req,env);
 if(!u||!cred(env)||(await config(env))?.access_enabled!==1)return planReturn();
 const pending=await env.STUDIO_DB.prepare("SELECT provider_order_id FROM studio_mp_project_orders WHERE user_id=? AND status='created' AND provider_order_id IS NOT NULL").bind(u.id).first()??await env.STUDIO_DB.prepare(`
  SELECT provider_order_id FROM studio_mp_checkout_intents
  WHERE user_id=? AND application_id=? AND seller_id=? AND plan='weekly'
  AND status='created' AND provider_order_id IS NOT NULL ORDER BY created_at DESC LIMIT 1
 `).bind(u.id,APP,SELLER).first();
 if(pending){
  const me=await api(env,"/users/me");
  if(me.ok&&validSeller(me.data))await settleOrder(env,pending.provider_order_id,SELLER);
 }
 return planReturn();
}
async function getSubscription(env,id,seller){
 let row=await getIntent(env.STUDIO_DB,"provider_subscription_id",id);
 const r=await api(env,"/preapproval/"+id);
 if(!r.ok)return {status:!row&&r.status===404?"ignored":"failed"};
 const sub=r.data;
 if(sub.id!==id)return {status:"review"};
 row??=await recoverIntent(env,"provider_subscription_id",sub,seller);
 if(!row)return {status:"ignored"};
 if(!strictIntent(row,env,seller))return {status:"review"};
 if(!subscriptionIdentity(sub,row,seller)||!["pending","authorized","paused","cancelled"].includes(sub.status))return {status:"review"};
 return {row,sub};
}
async function settleSubscription(env,id,seller){
 const x=await getSubscription(env,id,seller);if(x.status)return x.status;
 await syncSubscription(env.STUDIO_DB,x.row,x.sub);
 return "verified";
}
async function settleInvoice(env,id,seller){
 if(!numeric(id))return "review";
 const b=await api(env,"/authorized_payments/"+id);
 if(!b.ok)return "failed";
 const bill=b.data;if(paymentId(bill.id)!==id||!resource(bill.preapproval_id))return "review";
 const x=await getSubscription(env,bill.preapproval_id,seller);if(x.status)return x.status;
 const pid=paymentId(bill.payment?.id);
 if(!pid){await syncSubscription(env.STUDIO_DB,x.row,x.sub);return "verified"}
 const tx=await api(env,"/v1/payments/"+pid);if(!tx.ok)return "failed";
 const p=invoiceProof(bill,x.sub,tx.data,x.row,seller);
 if(!p.linked||!p.value||!p.invoice)return "review";
 if(!p.approved&&!p.terminal)return "verified";
 await env.STUDIO_DB.batch(paymentStatements(env.STUDIO_DB,x.row,p,x.sub));
 return "applied";
}
async function settlePayment(env,id,seller){
 // A payment-only notification can revoke a previously linked invoice.
 // Only the invoice handler can establish an initial recurring entitlement.
 if(!numeric(id))return "review";
 const l=await env.STUDIO_DB.prepare("SELECT reference,provider_invoice_id FROM studio_mp_payment_links WHERE provider_payment_id=?").bind(id).first();
 if(!l){
  const project=await env.STUDIO_DB.prepare("SELECT provider_order_id FROM studio_mp_project_orders WHERE provider_payment_id=?").bind(id).first();
  return project?settleOrder(env,project.provider_order_id,seller):"review";
 }
 if(l.provider_invoice_id){
  const row=await env.STUDIO_DB.prepare("SELECT * FROM studio_mp_checkout_intents WHERE reference=?").bind(l.reference).first();
  if(!row||!strictIntent(row,env,seller))return "review";
  const x=await getSubscription(env,row.provider_subscription_id,seller);
  if(x.status)return x.status;
  const reply=await api(env,"/v1/payments/"+id);
  if(!reply.ok)return "failed";
  const tx=reply.data;
  const verified=paymentId(tx.id)===id&&tx.live_mode===true&&String(tx.collector_id)===String(seller)&&String(tx.payer?.id)===String(x.sub.payer_id)&&!QA_IDS.has(String(tx.payer?.id))&&tx.currency_id==="BRL"&&cents(tx.transaction_amount)===row.expected_amount_cents;
  if(!verified)return "review";
  const terminal=TERMINAL_PAY.has(tx.status)||TERMINAL_PAY.has(tx.status_detail)||Number(tx.transaction_amount_refunded||0)>0;
  if(terminal){await env.STUDIO_DB.batch(paymentStatements(env.STUDIO_DB,row,{payment:id,invoice:l.provider_invoice_id,terminal:true,approved:false,updated:timestamp(tx.date_last_updated)||now()}));return "applied";}
  return settleInvoice(env,l.provider_invoice_id,seller);
 }
 const row=await env.STUDIO_DB.prepare("SELECT provider_order_id FROM studio_mp_checkout_intents WHERE reference=? AND application_id=? AND seller_id=?").bind(l.reference,APP,SELLER).first();
 return row?.provider_order_id?settleOrder(env,row.provider_order_id,seller):"review";
}
async function settleEvent(env,topic,id,seller){
 if(id===TEST_NOTICE_ID||topic==="subscription_preapproval_plan")return "ignored";
 if(ORDER_TOPICS.has(topic))return settleOrder(env,id,seller);
 if(topic==="subscription_preapproval")return settleSubscription(env,id,seller);
 if(topic==="subscription_authorized_payment")return settleInvoice(env,id,seller);
 if(topic==="payment")return settlePayment(env,id,seller);
 return "ignored";
}

async function cancelSubscription(req,env){
 if((await config(env))?.access_enabled!==1)return json({error:"settlement_not_released"},503);
 if(!safeFormOrigin(req))return json({error:"invalid_origin"},403);
 const u=await member(req,env);if(!u)return json({error:"login_required"},401);
 if(!cred(env))return json({error:"provider_not_configured"},503);
 if(Number(req.headers.get("content-length")||0)>4096||!String(req.headers.get("content-type")||"").includes("application/x-www-form-urlencoded"))return json({error:"invalid_body"},400);
 const raw=await boundedText(req,4096);if(raw===null)return json({error:"invalid_body"},413);
 const form=new URLSearchParams(raw);if(!await validFormCsrf(req,form.get("csrf"),"cancel"))return json({error:"invalid_form_refresh_required"},403);
 const id=form.get("subscription");
 if(!resource(id))return json({error:"invalid_subscription"},400);
 const row=await getIntent(env.STUDIO_DB,"provider_subscription_id",id);
 if(!row||row.user_id!==u.id)return json({error:"subscription_not_found"},404);
 const me=await api(env,"/users/me");if(!me.ok||!validSeller(me.data))return json({error:"seller_not_verified"},503);
 const x=await getSubscription(env,id,String(me.data.id));if(x.status)return json({error:"subscription_not_verified"},503);
 let sub=x.sub;
 if(sub.status!=="cancelled"){
  const a=new AbortController(),timer=setTimeout(()=>a.abort(),8500);
  try{
   const r=await fetch("https://api.mercadopago.com/preapproval/"+id,{method:"PUT",headers:{authorization:"Bearer "+env.MP_PRODUCTION_ACCESS_TOKEN.trim(),accept:"application/json","content-type":"application/json"},body:JSON.stringify({status:"cancelled"}),redirect:"error",signal:a.signal});
   if(!r.ok)return json({error:"cancellation_not_confirmed"},502);
   sub=await r.json();
  }catch{return json({error:"cancellation_not_confirmed"},502)}finally{clearTimeout(timer)}
 }
 if(sub.id!==id||sub.status!=="cancelled"||!subscriptionIdentity(sub,row,String(me.data.id)))return json({error:"cancellation_not_confirmed"},502);
 await syncSubscription(env.STUDIO_DB,row,sub);
 return new Response(null,{status:303,headers:{location:HOST+"/estudio-3d/pagamentos/planos/?retorno=mp_cancelado","cache-control":"no-store","referrer-policy":"no-referrer"}});
}


export {signature,validNotice,validSeller,cred,orderIdentity,subscriptionIdentity,safeCheckout,payloadFor,orderProof,invoiceProof,paymentStatements,subscriptionWrite,addMonthsClamped,settleOrder,settleEvent};
export default {async fetch(req,env,ctx){
 try{
  const url=new URL(req.url);
  if(url.origin!==HOST)return json({error:"invalid_host"},403);
  if(url.pathname===ROOT+"/status"&&req.method==="GET"){
   const c=await config(env),ready=c?.access_enabled===1&&cred(env),open=ready&&c?.checkout_enabled===1;
   return json({service:"AlphaFest Estúdio 3D",environment:open?"production":"production_staging",checkout_enabled:open,access_enabled:ready,settlement_implemented:true,settlement_ready:ready});
  }
  if(url.pathname===ROOT+"/diagnostico"&&req.method==="GET")return await diagnostic(req,env);
  if(url.pathname===ROOT+"/pedido-pendente"&&req.method==="GET")return await inspectPendingOrder(req,env);
  if(url.pathname===ROOT+"/webhook"&&req.method==="POST")return await webhook(req,env,url);
  if(url.pathname===ROOT+"/checkout"&&req.method==="POST")return await initiateCheckout(req,env,ctx);
  if(url.pathname===ROOT+"/cancelar"&&req.method==="POST")return await cancelSubscription(req,env);
  if(url.pathname===ROOT+"/retorno"&&req.method==="GET")return await checkoutReturn(req,env);
  return json({error:"not_found"},404);
 }catch(e){console.error("mp-production-error",e?.name||"unknown");return json({error:"temporarily_unavailable"},503);}
}};
