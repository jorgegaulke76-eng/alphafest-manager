import {processAdminAlerts} from './admin-alertas.mjs';
import {linkChannel} from './metricas.mjs';
import {studioHeader,headerStyle,selection,afterLogin,ACCOUNT,PLANS} from './navegacao.mjs';
// AlphaFest Estúdio 3D — contas, permissões e exportações.
const ROOT='/estudio-3d/api';
const BASE='https://alphafest.com.br';
const COOKIE='afstudio_session';
const HEADERS={'content-type':'application/json; charset=utf-8','cache-control':'no-store','x-content-type-options':'nosniff'};
const enc=new TextEncoder();
const unix=()=>Math.floor(Date.now()/1000);
const res=(data,status=200)=>new Response(JSON.stringify(data),{status,headers:HEADERS});
const toHex=buf=>Array.from(new Uint8Array(buf)).map(b=>b.toString(16).padStart(2,'0')).join('');
const digest=async s=>toHex(await crypto.subtle.digest('SHA-256',enc.encode(s)));
const token=()=>toHex(crypto.getRandomValues(new Uint8Array(32)));
const cookie=(value,age)=>COOKIE+'='+value+'; Path=/estudio-3d/; HttpOnly; Secure; SameSite=Lax; Max-Age='+age;
const cookieVal=req=>req.headers.get('Cookie')?.split(';').map(p=>p.trim()).find(p=>p.startsWith(COOKIE+'='))?.slice(COOKIE.length+1)||'';
const TRUSTED_HOSTS=new Set(['alphafest.com.br','www.alphafest.com.br']);
const isTrustedURL=value=>{try{const url=new URL(value);return url.protocol==='https:'&&!url.port&&TRUSTED_HOSTS.has(url.hostname.toLowerCase())}catch{return false}};
const allowed=req=>{
  if(!isTrustedURL(req.url))return false;
  const origin=req.headers.get('Origin');
  if(origin)return isTrustedURL(origin);
  const referer=req.headers.get('Referer');
  if(referer)return isTrustedURL(referer);
  return req.headers.get('Sec-Fetch-Site')==='same-origin';
};

const CSRF_NAME='__Host-afstudio_csrf';
const csrfCookie=value=>CSRF_NAME+'='+value+'; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age=1800';
const getCookie=(req,name)=>req.headers.get('Cookie')?.split(';').map(p=>p.trim()).find(p=>p.startsWith(name+'='))?.slice(name.length+1)||'';
const clientFingerprint=async req=>digest('studio-form-client-v1|'+(req.headers.get('CF-Connecting-IP')||'unknown')+'|'+(req.headers.get('User-Agent')||'unknown'));
async function permitted(req,env){
 if(!isTrustedURL(req.url))return false;
 const origin=req.headers.get('Origin'),referer=req.headers.get('Referer'),site=req.headers.get('Sec-Fetch-Site');
 if((origin&&origin!=='null'&&!isTrustedURL(origin))||(referer&&!isTrustedURL(referer))||site==='cross-site')return false;
 const type=req.headers.get('Content-Type')||'';
 if(type.includes('application/x-www-form-urlencoded')){
  const form=await req.clone().formData().catch(()=>null);
  const supplied=String(form?.get('csrf')||'');
  if(!/^[a-f0-9]{64}$/.test(supplied))return false;
  if(getCookie(req,CSRF_NAME)===supplied)return true;
  if(site==='same-origin'||(!!origin&&isTrustedURL(origin))||(!!referer&&isTrustedURL(referer)))return true;
  const client=await clientFingerprint(req);
  const consumed=await env.STUDIO_DB.prepare('UPDATE studio_form_nonces SET used_at=? WHERE token_hash=? AND client_hash=? AND used_at IS NULL AND expires_at>?').bind(unix(),await digest(supplied),client,unix()).run();
  return consumed.meta?.changes===1;
 }
 return allowed(req);
}
const safe=v=>String(v||'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function user(req,env){
 const raw=cookieVal(req);
 if(!/^[a-f0-9]{64}$/.test(raw))return null;
 return await env.STUDIO_DB.prepare(`SELECT u.id,u.email,u.email_verified_at,u.display_name,u.password_hash,u.password_salt,u.password_iterations,e.access_level,e.revoked_at,ss.created_at AS session_started_at,ss.password_recovery_until,(EXISTS(SELECT 1 FROM studio_subscriptions s JOIN studio_price_map p ON p.stripe_price_id=s.stripe_price_id AND p.active=1 WHERE s.user_id=u.id AND s.status IN ('active','trialing') AND s.current_period_end IS NOT NULL AND strftime('%s',s.current_period_end)>strftime('%s','now')) OR EXISTS(SELECT 1 FROM studio_weekly_passes wp WHERE wp.user_id=u.id AND wp.status='active' AND wp.expires_at>strftime('%s','now')) OR EXISTS(SELECT 1 FROM studio_mp_valid_access mp WHERE mp.user_id=u.id)) AS paid
 FROM studio_sessions ss JOIN studio_users u ON u.id=ss.user_id LEFT JOIN studio_entitlements e ON e.user_id=u.id
 WHERE ss.session_hash=? AND ss.expires_at>? AND u.email_verified_at IS NOT NULL`).bind(await digest(raw),unix()).first();
}
function plan(u){return !u?'anonymous':((u.access_level==='lifetime'&&!u.revoked_at)||u.paid)?'studio':'free'}
async function limit(env,key,max){
 const h=await digest(key),win=Math.floor(unix()/3600);
 await env.STUDIO_DB.prepare('INSERT INTO studio_auth_attempts(subject_hash,window_start,attempts) VALUES(?,?,1) ON CONFLICT(subject_hash,window_start) DO UPDATE SET attempts=attempts+1').bind(h,win).run();
 const n=await env.STUDIO_DB.prepare('SELECT attempts FROM studio_auth_attempts WHERE subject_hash=? AND window_start=?').bind(h,win).first();
 return n?.attempts<=max;
}
function page(title,body,status=200){
 const csrfToken=token();
 body=body.replace(/(<form\b[^>]*>)/gi,m=>m+'<input type="hidden" name="csrf" value="'+csrfToken+'">');
 const html=`<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>${safe(title)} — AlphaFest</title><style>body{font:16px/1.5 Inter,Arial,Helvetica,sans-serif;background:#f7fbff;margin:0;color:#1b3553}main{max-width:640px;box-sizing:border-box;margin:28px auto;background:white;padding:30px;border:1px solid #d6e8f8;border-radius:18px;box-shadow:0 16px 42px #0e4e871a}h1{color:#075ea8;font-size:clamp(25px,4vw,32px);line-height:1.15;margin:0 0 18px}main input,main button{box-sizing:border-box;width:100%;padding:12px;border-radius:9px;margin-top:8px}main label{display:block;margin:12px 0}main input{font-size:16px;border:1px solid #aac8e1}main button{font-size:15px;background:#086acb;color:#fff;border:0;font-weight:bold;cursor:pointer}a{color:#0762bd}.muted{color:#60778c;font-size:14px}hr{border:0;border-top:1px solid #deebf7;margin:25px 0}.choice{background:#e8f5ff;color:#124d81;border-radius:10px;margin:0 0 18px;padding:12px 15px;font-size:14px}@media(max-width:680px){main{margin:15px;padding:19px}}</style>${headerStyle}</head><body>${studioHeader('Minha conta')}<main>${body}<hr><p style="font-size:14px"><strong>Suporte Estúdio 3D:</strong> <a href="https://wa.me/5511974225044?text=Ol%C3%A1%2C%20preciso%20de%20ajuda%20com%20o%20Est%C3%BAdio%203D%20AlphaFest." target="_blank" rel="noopener noreferrer">WhatsApp (11) 97422-5044</a></p><p class="muted"><a href="/estudio-3d/pagamentos/planos/">Consultar planos do Estúdio 3D</a></p></main></body></html>`;
 return new Response(html,{status,headers:{'content-type':'text/html; charset=utf-8','cache-control':'no-store','set-cookie':csrfCookie(csrfToken),'x-afstudio-form-issued':csrfToken,'referrer-policy':'no-referrer','x-content-type-options':'nosniff','content-security-policy':"default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"}});
}

async function activeProject(db,userId){
 return db.prepare('SELECT ends_at FROM studio_mp_project_access WHERE user_id=? ORDER BY ends_at DESC LIMIT 1').bind(userId).first();
}
async function accountPage(req,env){
 const u=await user(req,env);
 if(u){
   if(selection(req))return new Response(null,{status:303,headers:{location:BASE+afterLogin(req,ACCOUNT),'cache-control':'no-store'}});
   const adminRow=await env.STUDIO_DB.prepare('SELECT 1 AS ok FROM studio_admins WHERE user_id=?').bind(u.id).first();
   const adminLinks=adminRow?'<div class="notice" style="margin:12px 0;padding:12px;border-radius:10px;background:#e8f6ff"><strong>Administração do Estúdio 3D</strong><p><a href="/estudio-3d/central/relatorios/">Relatórios</a> · <a href="/estudio-3d/central/clientes/">Clientes e cadastros</a> · <a href="/estudio-3d/central/perguntas/">Perguntas recebidas</a> · <a href="/estudio-3d/central/testes/">Testes</a> · <a href="/estudio-3d/api/admin/mail-status">Diagnóstico do e-mail</a></p></div>':'';
   const project=plan(u)==='free'?await activeProject(env.STUDIO_DB,u.id):null;
   const label=project?'Projeto avulso':u.access_level==='lifetime'&&!u.revoked_at?'Studio vitalício':u.paid?'Studio':'Grátis';
   const started=u.session_started_at?u.session_started_at+' UTC':'Não informado';
   const lifetime=u.access_level==='lifetime'&&!u.revoked_at;
   const access=u.paid&&!lifetime?await env.STUDIO_DB.prepare(
    'SELECT plan,ends_at FROM studio_mp_valid_access WHERE user_id=? ORDER BY ends_at DESC LIMIT 1'
   ).bind(u.id).first():null;
   const labels={weekly:'Semanal',monthly:'Mensal',annual:'Anual'};
   const expires=access?new Date(access.ends_at*1000).toLocaleString('pt-BR',{timeZone:'America/Sao_Paulo'}):null;
   const period=project?'<p>Mercado Pago · Projeto avulso até '+safe(new Date(project.ends_at*1000).toLocaleString('pt-BR',{timeZone:'America/Sao_Paulo'}))+' (Brasília). <a href="/estudio-3d/#projetos">Abrir meus projetos</a></p>':access?'<p>Mercado Pago · '+labels[access.plan]+' · Acesso até '+safe(expires)+' (Brasília)</p>':'';
   const plansLink=lifetime?'':'<p><a href="/estudio-3d/pagamentos/planos/">'+(u.paid?'Gerenciar plano':'Ver planos do Estúdio')+'</a></p>';
   const first=!u.password_hash;
   const recovering=!first&&Number(u.password_recovery_until||0)>unix();
   const nameInput=first?'<label>Nome (opcional)<input name="display_name" autocomplete="name" maxlength="80"></label>':'';
   const current=first||recovering?'':'<label>Senha atual<input type="password" name="current_password" autocomplete="current-password" required></label>';
   const form='<h2 id="criar-senha" style="font-size:20px">'+(first?'Agora crie a sua senha de acesso':recovering?'Redefinir senha com e-mail':'Alterar minha senha')+'</h2><p class="muted">'+(first?'E-mail confirmado. Defina a senha abaixo para entrar nas próximas visitas.':recovering?'Código de e-mail confirmado. Defina a nova senha. Esta autorização expira em 15 minutos.':'Informe a senha atual para trocar.')+'</p><form method="post" action="'+ROOT+'/auth/password">'+nameInput+current+'<label>Nova senha (mínimo 12 caracteres)<input type="password" name="password" autocomplete="new-password" minlength="12" maxlength="128" required></label><label>Confirmar nova senha<input type="password" name="password_confirmation" autocomplete="new-password" minlength="12" maxlength="128" required></label><button type="submit">'+(first?'Definir senha':recovering?'Redefinir senha':'Salvar nova senha')+'</button></form>';
   return page('Minha conta','<h1>Minha conta</h1><p><strong>Usuário:</strong> '+safe(u.email)+'</p>'+(u.display_name?'<p><strong>Nome:</strong> '+safe(u.display_name)+'</p>':'')+'<p><strong>Plano:</strong> '+label+'</p>'+period+plansLink+'<p><strong>Início da sessão:</strong> '+safe(started)+'</p><p><a href="/estudio-3d/">Abrir editor 3D</a></p><form method="post" action="'+ROOT+'/auth/logout"><button type="submit" style="background:#586c81">Sair da conta</button></form>'+adminLinks+form+'<p class="muted"><a href="/estudio-3d/conta/recuperar/">Esqueceu a senha? Confirme o e-mail para redefinir.</a></p>');
 }
 const registerCTA=env.PUBLIC_REGISTRATION_ENABLED==='true'?'<section aria-label="Criar conta gratuita" style="background:#e7f3ff;border:1px solid #b5d8f8;border-radius:14px;padding:18px;margin:16px 0"><h2 style="font-size:20px;margin:0 0 6px;color:#075eae">Novo por aqui?</h2><p style="margin:0 0 14px">Crie sua conta grátis e conheça o editor 3D. Nenhum pagamento é necessário.</p><a href="/estudio-3d/conta/cadastro/" style="box-sizing:border-box;display:block;padding:13px 15px;border-radius:9px;text-align:center;background:#086acb;color:#fff;font-weight:800;text-decoration:none">Criar conta grátis</a></section>':'';
 return page('Entrar',
 '<h1>Acesse o Estúdio 3D</h1>'+registerCTA+
 '<h2 style="font-size:19px;margin:24px 0 12px">Já tem conta? Entrar</h2>'+
 '<form method="post" action="'+ROOT+'/auth/login"><label>E-mail<input type="email" name="email" maxlength="254" autocomplete="username" required></label><label>Senha<input type="password" name="password" maxlength="128" autocomplete="current-password" required></label><button type="submit">Entrar com senha</button></form>'+
 '<p><a href="/estudio-3d/conta/recuperar/">Esqueceu a senha? Recuperar por e-mail.</a></p><p class="muted">O acesso permanece ativo por até 30 dias no mesmo navegador.</p>'+
 '<hr><details style="border:1px solid #d6e8f8;border-radius:10px;padding:14px"><summary id="primeiro-acesso" style="font-weight:700;cursor:pointer;color:#174b7d">Entrar com código por e-mail</summary><p class="muted">Esta opção é para quem já está cadastrado e prefere receber um código. Se você ainda não tem conta, use o botão Criar conta grátis acima.</p>'+
 '<form method="post" action="'+ROOT+'/auth/request"><label>Seu e-mail cadastrado<input type="email" name="email" autocomplete="email" maxlength="254" required></label><button type="submit">Enviar código por e-mail</button></form>'+
 '<hr><h3 id="confirmar-codigo" style="font-size:16px">Já recebeu o código?</h3>'+
 '<form method="post" action="'+ROOT+'/auth/code"><label>E-mail cadastrado<input type="email" name="email" autocomplete="email" maxlength="254" required></label><label>Código de 8 números<input type="text" name="code" autocomplete="one-time-code" inputmode="numeric" minlength="8" maxlength="8" pattern="[0-9]{8}" required></label><button type="submit">Confirmar código e abrir minha conta</button></form></details>');
}


function signupPage(req,env,feedback={}){
 if(env.PUBLIC_REGISTRATION_ENABLED!=='true')return page('Novos cadastros','<h1>Cadastros externos em preparação</h1><p>O envio de e-mails para destinatários ainda não verificados precisa ser liberado antes da abertura pública de contas.</p><p><a href="/estudio-3d/conta/">Voltar para entrar</a></p>');
 const errors=Array.isArray(feedback.errors)?feedback.errors:[];
 const alert=errors.length?'<div role="alert" style="padding:12px 16px;margin:15px 0;border:1px solid #e8b9ad;border-radius:10px;background:#fff5f2;color:#8b3827"><strong>Confira os campos abaixo:</strong><ul style="margin:8px 0;padding-left:20px">'+errors.map(e=>'<li>'+safe(e)+'</li>').join('')+'</ul><p style="margin:8px 0 0">Por segurança, digite as duas senhas novamente.</p></div>':'';
 return page('Criar conta','<h1>Criar conta Grátis</h1><p class="muted">Confirme seu e-mail para ativar a conta. Nenhum pagamento é necessário para o cadastro. Os downloads em STL, ZIP e 3MF estão disponíveis nos planos Studio.</p>'+alert+'<form method="post" action="'+ROOT+'/auth/register"><label>Nome<input name="display_name" autocomplete="name" minlength="2" maxlength="80" required value="'+safe(feedback.name||'')+'"></label><label>E-mail<input name="email" type="email" autocomplete="email" maxlength="254" required value="'+safe(feedback.email||'')+'"></label><label>Senha (mínimo 12 caracteres)<input name="password" type="password" minlength="12" maxlength="128" autocomplete="new-password" required></label><label>Confirmar senha<input name="password_confirmation" type="password" minlength="12" maxlength="128" autocomplete="new-password" required></label><p class="muted">As duas senhas precisam ser exatamente iguais, inclusive maiúsculas, minúsculas e espaços.</p><button type="submit">Criar conta e confirmar e-mail</button></form><p><a href="/estudio-3d/conta/">Já tenho conta — Entrar</a></p>',errors.length?400:200);
}
function recoveryPage(req,env){
 return page('Recuperar senha','<h1>Recuperar senha</h1><p class="muted">Confirme seu e-mail com um código de 8 números. Depois você poderá definir uma nova senha, sem precisar da anterior.</p><form method="post" action="'+ROOT+'/auth/request"><label>E-mail cadastrado<input type="email" name="email" autocomplete="email" maxlength="254" required></label><button type="submit">Enviar código de recuperação</button></form><p><a href="/estudio-3d/conta/">Voltar ao login</a></p>');
}

const EMAIL_RESEND_DEFAULT_FROM='AlphaFest Estúdio <acesso@studio-mail.alphafest.com.br>';
async function sendStudioEmail(env,mail){
 const provider=env.STUDIO_EMAIL_PROVIDER||'cloudflare';
 if(provider==='cloudflare')return env.STUDIO_MAIL.send(mail);
 if(provider!=='resend')throw new Error('STUDIO_MAIL_PROVIDER_INVALID');
 if(!env.RESEND_API_KEY)throw new Error('STUDIO_RESEND_SECRET_MISSING');
 const day=new Date().toLocaleDateString('en-CA',{timeZone:'America/Sao_Paulo'});
 const quota=await env.STUDIO_DB.prepare("INSERT INTO studio_mail_daily(day,attempts) VALUES(?,1) ON CONFLICT(day) DO UPDATE SET attempts=attempts+1 WHERE attempts<90 RETURNING attempts").bind(day).first();
 if(!quota)throw new Error('STUDIO_MAIL_DAILY_CAP_REACHED');
 const idempotency=await digest('afstudio-send-v1|'+mail.to+'|'+mail.subject+'|'+mail.text);
 const from=String(env.STUDIO_EMAIL_FROM||EMAIL_RESEND_DEFAULT_FROM);
 const res=await fetch('https://api.resend.com/emails',{
  method:'POST',
  headers:{'content-type':'application/json','authorization':'Bearer '+env.RESEND_API_KEY,'idempotency-key':'afstudio-'+idempotency.slice(0,55)},
  body:JSON.stringify({from,to:[mail.to],subject:mail.subject,text:mail.text}),
  signal:AbortSignal.timeout(12000)
 });
 if(!res.ok){console.error('studio_resend_error',res.status);throw new Error('STUDIO_RESEND_SEND_FAILED')}
 return true;
}
async function publicBillingEnabled(env){
 const row=await env.STUDIO_DB.prepare(`
  SELECT EXISTS(SELECT 1 FROM studio_mp_merchant_config
   WHERE application_id='3748340846476421' AND seller_id='188552618'
   AND checkout_enabled=1 AND settlement_enabled=1)
  OR EXISTS(SELECT 1 FROM studio_billing_config WHERE id=1 AND checkout_enabled=1) AS enabled
 `).first();
 return row?.enabled===1;
}
async function adminMailStatus(req,env){
 const u=await user(req,env);
 if(!u)return res({error:'Acesso restrito'},403);
 const a=await env.STUDIO_DB.prepare('SELECT user_id FROM studio_admins WHERE user_id=?').bind(u.id).first();
 if(!a)return res({error:'Acesso restrito'},403);
 const provider=env.STUDIO_EMAIL_PROVIDER||'cloudflare';
 const d=new Date().toLocaleDateString('en-CA',{timeZone:'America/Sao_Paulo'});
 const quota=await env.STUDIO_DB.prepare('SELECT attempts FROM studio_mail_daily WHERE day=?').bind(d).first();
 const status={
  ok:true,
  provider,
  resendConfigured:provider==='resend'&&!!env.RESEND_API_KEY,
  fromConfigured:!!env.STUDIO_EMAIL_FROM,
  resendSenderDomainRequiresVerification:true,
  resentEmailAttemptsToday:quota?.attempts||0,
  internalDailyCap:90,
  publicRegistrationEnabled:env.PUBLIC_REGISTRATION_ENABLED==='true',
  publicCheckoutEnabled:await publicBillingEnabled(env),
  note:'Nenhum segredo é mostrado. A confirmação do domínio e o teste de entrega devem ocorrer no provedor.'
 };
 if((req.headers.get('Accept')||'').includes('text/html')){
  const state=status.provider==='resend'?(status.resendConfigured?'Resend configurado no Worker; testar entrega antes de abrir o cadastro.':'Resend selecionado, mas a chave ainda não foi configurada.'):'Cloudflare: somente destinatários verificados até que outro provedor seja ativado.';
  return page('Diagnóstico de e-mail','<h1>Diagnóstico do e-mail do Estúdio 3D</h1><p><strong>Provedor:</strong> '+safe(status.provider)+'</p><p><strong>Situação:</strong> '+safe(state)+'</p><p><strong>Cadastro público:</strong> '+(status.publicRegistrationEnabled?'Habilitado':'Desativado')+'</p><p><strong>Cobranças reais:</strong> '+(status.publicCheckoutEnabled?'Habilitadas':'Desativadas')+'</p><p><strong>Tentativas de envio hoje (Resend):</strong> '+status.resentEmailAttemptsToday+' / 90</p><h2>Como ativar o envio gratuito</h2><p>1. Cadastre a AlphaFest no <a href="https://resend.com">Resend</a> no plano gratuito.</p><p>2. Adicione o domínio de envio studio-mail.alphafest.com.br e verifique no Resend os registros DNS solicitados. Não altere o domínio de envio atual mail.alphafest.com.br.</p><p>3. Crie uma chave com permissão de enviar, restrita ao domínio.</p><p>4. Na Cloudflare, configure a chave como segredo RESEND_API_KEY no Worker alphafest-estudio-api. Configure a variável STUDIO_EMAIL_PROVIDER como resend.</p><p>5. Teste primeiro o recebimento dos códigos. Somente depois libere PUBLIC_REGISTRATION_ENABLED=true.</p><p><strong>Não compartilhe a chave por mensagem. Não ative assinaturas reais ainda.</strong></p>'+(status.resendConfigured?'<form method="post" action="/estudio-3d/api/admin/mail-test"><button type="submit">Enviar e-mail de teste ao administrador</button></form>':'')+'<p><a href="/estudio-3d/conta/">Voltar para Minha conta</a></p>');
 }
 return res(status);
}


async function adminSendTestEmail(req,env){
 const rejected=await checkForm(req,env);if(rejected)return rejected;
 const u=await user(req,env);
 if(!u)return message('Acesso restrito','Entre com sua conta administrativa.',403);
 const a=await env.STUDIO_DB.prepare('SELECT 1 AS ok FROM studio_admins WHERE user_id=?').bind(u.id).first();
 if(!a)return message('Acesso restrito','Teste reservado à administração.',403);
 if(env.STUDIO_EMAIL_PROVIDER!=='resend'||!env.RESEND_API_KEY)return message('Resend não configurado','Cadastre o domínio, configure a chave e selecione o provedor Resend antes do teste.',409);
 try{
  await sendStudioEmail(env,{to:u.email,subject:'Teste de e-mail do Estúdio 3D AlphaFest',text:'Teste solicitado pelo administrador em '+new Date().toISOString()+'. Se você recebeu esta mensagem, o serviço de envio foi aceito pelo provedor. Confira também o status de entrega no painel Resend.'});
  return page('Teste enviado','<h1>Solicitação de envio aceita</h1><p>Enviamos o e-mail de teste ao administrador cadastrado. Confira o recebimento e o status de entrega no Resend antes de liberar novos cadastros.</p><p><a href="/estudio-3d/api/admin/mail-status">Voltar ao diagnóstico</a></p>');
 }catch(err){
  console.error('studio_admin_mail_test_error',err?.name||'unknown');
  return message('Falha no teste','O e-mail não foi aceito. Verifique domínio, chave e franquia de envios no Resend.',503);
 }
}

async function login(req,env){
 const rejected=await checkForm(req,env);if(rejected)return rejected;
 const type=req.headers.get('content-type')||'';
 let email;
 if(type.includes('application/json')){
   const data=await req.json().catch(()=>({}));email=normalizeEmail(data.email);
 }else if(type.includes('application/x-www-form-urlencoded')){
   const form=await req.formData();email=normalizeEmail(form.get('email'));
 }else return message('Formato inválido','Atualize a página de login e tente novamente.',415);
 if(!email)return message('E-mail inválido','Confira o endereço informado.');
 const ip=req.headers.get('CF-Connecting-IP')||'unknown';
 if(!(await limit(env,'requestip:'+ip,12))||!(await limit(env,'requestemail:'+email,5)))
   return message('Muitas solicitações','Aguarde antes de solicitar outro código.',429);
 const row=await env.STUDIO_DB.prepare('SELECT id FROM studio_users WHERE email=?').bind(email).first();
 const generic=()=>page('Confira seu e-mail',
 '<h1>Confira seu e-mail</h1><p>Se este endereço estiver cadastrado, enviaremos um código de 8 dígitos. Ele vale por 15 minutos.</p>'+
 '<p><strong>Mantenha o Estúdio aberto neste navegador.</strong> Copie o código do e-mail e digite abaixo.</p>'+
 '<form method="post" action="'+ROOT+'/auth/code"><label>E-mail<input type="email" name="email" value="'+safe(email)+'" maxlength="254" autocomplete="email" required></label>'+
 '<label>Código de 8 dígitos<input name="code" type="text" inputmode="numeric" autocomplete="one-time-code" minlength="8" maxlength="8" pattern="[0-9]{8}" required></label>'+
 '<button type="submit">Confirmar código e abrir minha conta</button></form><p><a href="/estudio-3d/conta/">Voltar para o login</a></p>');
 if(!row){return type.includes('application/json')?res({ok:true,message:'Se houver cadastro, enviaremos um código.'}):generic()}
 const secret=new Uint32Array(1);let n;do{crypto.getRandomValues(secret);n=secret[0]}while(n>=4200000000);
 const code=String(n%100000000).padStart(8,'0');
 const salt=token();
 const hash=await digest('alpha:otp:v1:'+salt+':'+code);
 const challengeId=crypto.randomUUID();
 try{
  await env.STUDIO_DB.prepare('UPDATE studio_email_codes SET used_at=? WHERE user_id=? AND used_at IS NULL').bind(unix(),row.id).run();
  await env.STUDIO_DB.prepare('INSERT INTO studio_email_codes(id,user_id,code_hash,salt,expires_at) VALUES (?,?,?,?,?)').bind(challengeId,row.id,hash,salt,unix()+900).run();
  await sendStudioEmail(env,{
    from:'acesso@mail.alphafest.com.br',
    to:email,
    subject:'Seu código de acesso — Estúdio 3D AlphaFest',
    text:'Seu código para entrar no Estúdio 3D AlphaFest é: '+code+'\n\nVolte à janela onde o Estúdio está aberto, informe seu e-mail e digite os 8 números no campo de confirmação. Não é necessário abrir nenhum link.\n\nO código expira em 15 minutos e pode ser usado uma vez. Não compartilhe seu código com terceiros. Se não solicitou este acesso, ignore esta mensagem.'
  });
 }catch(err){
  console.error(JSON.stringify({event:'studio_login_delivery_failed',kind:err?.name||'unknown'}));
  await env.STUDIO_DB.prepare('DELETE FROM studio_email_codes WHERE id=?').bind(challengeId).run().catch(()=>{});
  return message('Envio indisponível','Não foi possível enviar o código. Tente mais tarde.',503);
 }
 return type.includes('application/json')?res({ok:true,message:'Código enviado para o endereço cadastrado.'}):generic();
}
async function verifyEmailCode(req,env){
 const rejected=await checkForm(req,env);if(rejected)return rejected;
 const fd=await req.formData();
 const email=normalizeEmail(fd.get('email')),code=String(fd.get('code')||'').trim();
 if(!email||!/^[0-9]{8}$/.test(code))return message('Código inválido','Confira seu e-mail e digite os 8 números do código.',400);
 const ip=req.headers.get('CF-Connecting-IP')||'unknown';
 if(!(await limit(env,'codeip:'+ip,30))||!(await limit(env,'codeemail:'+email,12)))
   return message('Muitas tentativas','Solicite outro código mais tarde.',429);
 const row=await env.STUDIO_DB.prepare("SELECT c.id,c.user_id,c.code_hash,c.salt,c.attempts,c.expires_at FROM studio_email_codes c JOIN studio_users u ON u.id=c.user_id WHERE u.email=? AND c.used_at IS NULL AND c.expires_at>? ORDER BY c.created_at DESC LIMIT 1").bind(email,unix()).first();
 if(!row||row.attempts>=5)return message('Código expirado','O código é inválido, venceu ou já foi usado. Solicite um novo.',400);
 const bumped=await env.STUDIO_DB.prepare('UPDATE studio_email_codes SET attempts=attempts+1 WHERE id=? AND used_at IS NULL AND expires_at>? AND attempts<5').bind(row.id,unix()).run();
 if(bumped.meta?.changes!==1)return message('Código expirado','Solicite um novo código.',400);
 const got=await digest('alpha:otp:v1:'+row.salt+':'+code);
 const a=bytes(got),b=bytes(row.code_hash);
 let diff=0;for(let i=0;i<32;i++)diff|=a[i]^b[i];
 if(diff!==0)return message('Código incorreto','Confira os 8 números recebidos por e-mail. O código permite até 5 tentativas.',401);
 const used=await env.STUDIO_DB.prepare('UPDATE studio_email_codes SET used_at=? WHERE id=? AND used_at IS NULL AND expires_at>? AND attempts<=5').bind(unix(),row.id,unix()).run();
 if(used.meta?.changes!==1)return message('Código utilizado','Solicite um novo código.',400);
 await env.STUDIO_DB.prepare('UPDATE studio_users SET email_verified_at=COALESCE(email_verified_at,CURRENT_TIMESTAMP),updated_at=CURRENT_TIMESTAMP WHERE id=?').bind(row.user_id).run();
 return newSession(req,env,row.user_id,true);
}
async function verify(req,env){
 if(req.method==='POST'&&!(await permitted(req,env)))return page('Formulário expirado','<h1>Formulário expirado</h1><p>Abra novamente seu link de acesso.</p>',403);
 const tok=req.method==='POST'?String((await req.formData()).get('token')||''):new URL(req.url).searchParams.get('token')||'';
 if(req.method==='GET'&&/^[a-f0-9]{64}$/.test(tok))return page('Confirmar acesso','<h1>Confirmar acesso</h1><p>Confirme o acesso ao Estúdio. Depois você poderá criar sua senha.</p><form method="post" action="'+ROOT+'/auth/verify"><input type="hidden" name="token" value="'+tok+'"><button type="submit">Confirmar acesso</button></form>');
 if(!/^[a-f0-9]{64}$/.test(tok))return page('Link inválido','<h1>Link inválido</h1>',400);
 const h=await digest(tok),n=unix();
 const row=await env.STUDIO_DB.prepare('SELECT user_id FROM studio_login_tokens WHERE token_hash=? AND used_at IS NULL AND expires_at>?').bind(h,n).first();
 if(!row)return page('Link vencido','<h1>Link expirado ou utilizado</h1><p>Solicite outro e-mail.</p>',400);
 const consumed=await env.STUDIO_DB.prepare('UPDATE studio_login_tokens SET used_at=? WHERE token_hash=? AND used_at IS NULL AND expires_at>?').bind(n,h,n).run();
 if(consumed.meta?.changes!==1)return page('Link utilizado','<h1>Link já utilizado</h1>',400);
 await env.STUDIO_DB.prepare('UPDATE studio_users SET email_verified_at=COALESCE(email_verified_at,CURRENT_TIMESTAMP),updated_at=CURRENT_TIMESTAMP WHERE id=?').bind(row.user_id).run();
 const sess=token();
 await env.STUDIO_DB.prepare('INSERT INTO studio_sessions(session_hash,user_id,expires_at,password_recovery_until) VALUES(?,?,?,?)').bind(await digest(sess),row.user_id,n+30*86400,n+900).run();
 const hds=new Headers({'location':BASE+afterLogin(req,ACCOUNT),'cache-control':'no-store','referrer-policy':'no-referrer'});
 hds.append('set-cookie',cookie(sess,30*86400));
 return new Response(null,{status:303,headers:hds});
}

// Workerd caps PBKDF2 at 100k. An independent server-side HMAC pepper protects stored hashes.
const PASSWORD_ITERS=100000,SESSION_AGE=2592000;
const hex=b=>Array.from(b).map(n=>n.toString(16).padStart(2,'0')).join('');
const bytes=h=>new Uint8Array((h.match(/.{2}/g)||[]).map(v=>parseInt(v,16)));
async function passHash(pass,salt,iterations,env){
 if(!/^[a-f0-9]{64}$/.test(env.STUDIO_PASSWORD_PEPPER||''))throw new Error('STUDIO_PASSWORD_PEPPER_MISSING');
 if(iterations!==PASSWORD_ITERS)throw new Error('STUDIO_PASSWORD_ITERATIONS_INVALID');
 const key=await crypto.subtle.importKey('raw',enc.encode(pass),'PBKDF2',false,['deriveBits']);
 const derived=await crypto.subtle.deriveBits({name:'PBKDF2',hash:'SHA-256',salt,iterations},key,256);
 const pepper=await crypto.subtle.importKey('raw',bytes(env.STUDIO_PASSWORD_PEPPER),{name:'HMAC',hash:'SHA-256'},false,['sign']);
 return new Uint8Array(await crypto.subtle.sign('HMAC',pepper,derived));
}
async function makePass(pass,env){
 const salt=crypto.getRandomValues(new Uint8Array(16));
 return {hash:hex(await passHash(pass,salt,PASSWORD_ITERS,env)),salt:hex(salt),iterations:PASSWORD_ITERS};
}
async function matchPass(pass,row,env){
 if(!row?.password_hash||!/^[a-f0-9]{32}$/.test(row.password_salt||'')||!/^[a-f0-9]{64}$/.test(row.password_hash||''))return false;
 const count=Number(row.password_iterations);
 if(count!==PASSWORD_ITERS)return false;
 const a=await passHash(pass,bytes(row.password_salt),count,env),b=bytes(row.password_hash);
 let diff=0;for(let i=0;i<32;i++)diff|=a[i]^b[i];
 return diff===0;
}
function validPassword(p){return typeof p==='string'&&p.length>=12&&p.length<=128}
function normalizeEmail(v){const s=String(v||'').trim().toLowerCase();return s.length<=254&&/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(s)?s:null}
function message(title,text,status=400){return page(title,'<h1>'+safe(title)+'</h1><p>'+safe(text)+'</p><p><a href="/estudio-3d/conta/">Voltar</a></p>',status)}
async function checkForm(req,env){
 if(!(await permitted(req,env)))return message('Formulário expirado','Atualize a página e tente novamente.',403);
 if(Number(req.headers.get('content-length')||0)>8192)return message('Formulário inválido','Solicitação muito grande.',413);
 return null;
}
async function newSession(req,env,id,showPasswordSetup=false){
 const raw=token();
 await env.STUDIO_DB.prepare('INSERT INTO studio_sessions(session_hash,user_id,expires_at,password_recovery_until) VALUES(?,?,?,?)').bind(await digest(raw),id,unix()+SESSION_AGE,showPasswordSetup?unix()+900:null).run();
 await env.STUDIO_DB.prepare('UPDATE studio_users SET last_login_at=CURRENT_TIMESTAMP WHERE id=?').bind(id).run();
 const h=new Headers({'location':BASE+afterLogin(req,ACCOUNT+(showPasswordSetup?'#criar-senha':'')),'cache-control':'no-store','referrer-policy':'no-referrer'});
 h.append('set-cookie',cookie(raw,SESSION_AGE));
 return new Response(null,{status:303,headers:h});
}
async function passwordLogin(req,env){
 const rejected=await checkForm(req,env);if(rejected)return rejected;
 const fd=await req.formData(),email=normalizeEmail(fd.get('email')),password=String(fd.get('password')||'');
 if(!email||!password||password.length>128)return message('Dados inválidos','Verifique o e-mail e a senha.');
 const ip=req.headers.get('CF-Connecting-IP')||'unknown';
 if(!(await limit(env,'passip:'+ip,16))||!(await limit(env,'passemail:'+email,8)))return message('Muitas tentativas','Tente novamente mais tarde.',429);
 const row=await env.STUDIO_DB.prepare('SELECT id,email_verified_at,password_hash,password_salt,password_iterations FROM studio_users WHERE email=?').bind(email).first();
 if(!row||!row.email_verified_at||!(await matchPass(password,row,env)))return message('Não foi possível entrar','E-mail ou senha incorretos. No primeiro acesso, utilize o link enviado por e-mail.',401);
 return newSession(req,env,row.id);
}
async function updatePassword(req,env){
 const rejected=await checkForm(req,env);if(rejected)return rejected;
 const u=await user(req,env);if(!u)return message('Sessão necessária','Confirme seu acesso por e-mail antes de criar uma senha.',401);
 const fd=await req.formData(),password=String(fd.get('password')||''),confirmation=String(fd.get('password_confirmation')||'');
 if(!validPassword(password)||password!==confirmation)return message('Senha inválida','Use pelo menos 12 caracteres e confirme exatamente a mesma senha.');
 const recovering=Number(u.password_recovery_until||0)>unix();
 if(u.password_hash&&!recovering&&!(await matchPass(String(fd.get('current_password')||''),u,env)))return message('Senha atual incorreta','Não foi possível alterar a senha.',401);
 const name=String(fd.get('display_name')||'').trim();if(name.length>80)return message('Nome inválido','Digite até 80 caracteres.');
 const hashed=await makePass(password,env);
 if(recovering){
  const consumed=await env.STUDIO_DB.prepare('UPDATE studio_sessions SET password_recovery_until=NULL WHERE session_hash=? AND user_id=? AND password_recovery_until>?').bind(await digest(cookieVal(req)),u.id,unix()).run();
  if(consumed.meta?.changes!==1)return message('Autorização vencida','Solicite um novo código de recuperação.',401);
 }
 await env.STUDIO_DB.prepare('UPDATE studio_users SET password_hash=?,password_salt=?,password_iterations=?,password_changed_at=CURRENT_TIMESTAMP,display_name=COALESCE(?,display_name),updated_at=CURRENT_TIMESTAMP WHERE id=?').bind(hashed.hash,hashed.salt,hashed.iterations,name||null,u.id).run();
 await env.STUDIO_DB.prepare('DELETE FROM studio_sessions WHERE user_id=? AND session_hash<>?').bind(u.id,await digest(cookieVal(req))).run();
 return page('Senha salva','<h1>Senha cadastrada!</h1><p>Nas próximas visitas, você poderá entrar com e-mail e senha.</p><p><a href="/estudio-3d/conta/">Minha conta</a> · <a href="/estudio-3d/">Abrir editor</a></p>');
}
async function registerAccount(req,env,ctx){
 const rejected=await checkForm(req,env);if(rejected)return rejected;
 if(env.PUBLIC_REGISTRATION_ENABLED!=='true')return message('Cadastro em preparação','A abertura de contas externas ainda não foi liberada.',503);
 const f=await req.formData(),email=normalizeEmail(f.get('email')),name=String(f.get('display_name')||'').trim(),pass=String(f.get('password')||''),confirmation=String(f.get('password_confirmation')||'');
 const errors=[];
 if(name.length<2||name.length>80)errors.push('Nome: informe de 2 a 80 caracteres.');
 if(!email)errors.push('E-mail: informe um endereço válido, como nome@exemplo.com.');
 if(!validPassword(pass))errors.push('Senha: use de 12 a 128 caracteres.');
 if(pass!==confirmation)errors.push('Confirmar senha: o valor não coincide com a senha escolhida.');
 if(errors.length)return signupPage(req,env,{name:name.slice(0,80),email:String(f.get('email')||'').trim().slice(0,254),errors});
 const ip=req.headers.get('CF-Connecting-IP')||'unknown';
 if(!(await limit(env,'signupip:'+ip,6))||!(await limit(env,'signupemail:'+email,3)))return message('Limite atingido','Tente mais tarde.',429);
 const old=await env.STUDIO_DB.prepare('SELECT id FROM studio_users WHERE email=?').bind(email).first();
 if(old)return message('Confira sua conta','Se já tem uma conta, utilize Entrar ou Primeiro acesso.',200);
 const hashed=await makePass(pass,env),id=crypto.randomUUID(),t=token(),link=BASE+ROOT+'/auth/verify?token='+t+(selection(req)?'&plano='+selection(req).plan:'');
 try{
  await env.STUDIO_DB.prepare('INSERT INTO studio_users(id,email,display_name,password_hash,password_salt,password_iterations) VALUES(?,?,?,?,?,?)').bind(id,email,name,hashed.hash,hashed.salt,hashed.iterations).run();
  await env.STUDIO_DB.prepare("INSERT INTO studio_entitlements(user_id,access_level,granted_by) VALUES(?,'free','registration')").bind(id).run();
  await env.STUDIO_DB.prepare("INSERT INTO studio_login_tokens(token_hash,user_id,expires_at,purpose) VALUES(?,?,?,'verify')").bind(await digest(t),id,unix()+900).run();
  await sendStudioEmail(env,{from:'acesso@mail.alphafest.com.br',to:email,subject:'Confirme seu cadastro no Estúdio 3D AlphaFest',text:'Confirme seu e-mail no Estúdio 3D: '+link+'\n\nO link expira em 15 minutos.'});
  linkChannel(ctx,req,env,'signup',id);
  return page('Confirme seu e-mail','<h1>Confira seu e-mail</h1><p>Enviamos um link para ativar sua conta.</p>');
 }catch(e){
  console.error(JSON.stringify({event:'signup_failed',error:e?.name||'unknown'}));
  await env.STUDIO_DB.prepare('DELETE FROM studio_login_tokens WHERE user_id=?').bind(id).run().catch(()=>{});
  await env.STUDIO_DB.prepare('DELETE FROM studio_entitlements WHERE user_id=?').bind(id).run().catch(()=>{});
  await env.STUDIO_DB.prepare('DELETE FROM studio_users WHERE id=? AND email_verified_at IS NULL').bind(id).run().catch(()=>{});
  return message('Cadastro indisponível','Não foi possível enviar a confirmação. Tente mais tarde.',503);
 }
}
async function logoutPage(req,env){
 const u=await user(req,env);
 if(!u)return new Response(null,{status:303,headers:{location:BASE+'/estudio-3d/conta/','cache-control':'no-store'}});
 return page('Sair da conta','<h1>Sair da conta</h1><p>Deseja encerrar sua sessão no Estúdio 3D? Sua conta e seu plano serão mantidos.</p><form method="post" action="'+ROOT+'/auth/logout"><button type="submit" style="background:#586c81">Confirmar saída</button></form><p><a href="/estudio-3d/">Voltar ao Estúdio sem sair</a></p>');
}
async function logout(req,env){
 if(!(await permitted(req,env)))return page('Formulário expirado','<h1>Formulário expirado</h1><p>Abra novamente a página de acesso e tente de novo.</p>',403);
 const raw=cookieVal(req);
 if(raw)await env.STUDIO_DB.prepare('DELETE FROM studio_sessions WHERE session_hash=?').bind(await digest(raw)).run();
 const headers=new Headers({'location':BASE+'/estudio-3d/conta/','cache-control':'no-store'});
 headers.append('set-cookie',cookie('',0));
 return new Response(null,{status:303,headers});
}

const AF_MAX_EXPORT_BODY=8*1024*1024;
const AF_MAX_TRIANGLES=120000;
const AF_TE=new TextEncoder();
const AF_CRC_TABLE=(()=>{const a=new Uint32Array(256);for(let i=0;i<256;i++){let c=i;for(let j=0;j<8;j++)c=c&1?0xedb88320^(c>>>1):c>>>1;a[i]=c>>>0}return a})();
const afApiError=(msg,status)=>new Response(JSON.stringify({ok:false,error:msg}),{status,headers:{'content-type':'application/json; charset=utf-8','cache-control':'no-store','x-content-type-options':'nosniff'}});
function afOriginOk(req){
 const expect=new URL(req.url).origin,origin=req.headers.get('Origin'),ref=req.headers.get('Referer'),site=req.headers.get('Sec-Fetch-Site');
 if(site==='cross-site'||site==='same-site')return false;
 if(origin)return origin===expect;
 if(ref){try{return new URL(ref).origin===expect}catch{return false}}
 return site==='same-origin';
}
async function afReadBounded(req,limit){
 if(Number(req.headers.get('Content-Length')||0)>limit)throw new Error('too_large');
 if(!req.body)throw new Error('empty');
 const reader=req.body.getReader(),chunks=[];let total=0;
 while(true){const {value,done}=await reader.read();if(done)break;total+=value.length;if(total>limit){await reader.cancel().catch(()=>{});throw new Error('too_large')}chunks.push(value)}
 const bytes=new Uint8Array(total);let p=0;for(const chunk of chunks){bytes.set(chunk,p);p+=chunk.length}
 return JSON.parse(new TextDecoder().decode(bytes));
}
function afMeshStl(part){
 const positions=part.positions,indices=part.indices,n=indices.length/3,out=new Uint8Array(84+n*50),v=new DataView(out.buffer);
 out.set(AF_TE.encode('AlphaFest Studio 3D | server-export | mm').slice(0,80),0);
 v.setUint32(80,n,true);
 for(let i=0;i<indices.length;i+=3){
  const a=indices[i]*3,b=indices[i+1]*3,c=indices[i+2]*3;
  const ax=positions[a],ay=positions[a+1],az=positions[a+2],bx=positions[b],by=positions[b+1],bz=positions[b+2],cx=positions[c],cy=positions[c+1],cz=positions[c+2];
  if(![ax,ay,az,bx,by,bz,cx,cy,cz].every(Number.isFinite))throw new Error('geometry');
  const ux=bx-ax,uy=by-ay,uz=bz-az,vx=cx-ax,vy=cy-ay,vz=cz-az;
  const nx=uy*vz-uz*vy,ny=uz*vx-ux*vz,nz=ux*vy-uy*vx,m=Math.hypot(nx,ny,nz)||1,k=84+i/3*50;
  const vals=[nx/m,ny/m,nz/m,ax,ay,az,bx,by,bz,cx,cy,cz];
  for(let j=0;j<12;j++)v.setFloat32(k+j*4,vals[j],true);
 }
 return out;
}
function afCRC(bytes){let crc=0xffffffff;for(let i=0;i<bytes.length;i++)crc=AF_CRC_TABLE[(crc^bytes[i])&255]^(crc>>>8);return (crc^0xffffffff)>>>0}
function afZip(entries){
 const names=entries.map(e=>AF_TE.encode(e.name));
 let localLen=0,centralLen=0;
 for(let i=0;i<entries.length;i++){localLen+=30+names[i].length+entries[i].bytes.length;centralLen+=46+names[i].length}
 if(localLen+centralLen+22>24*1024*1024)throw new Error('zip_too_big');
 const out=new Uint8Array(localLen+centralLen+22),v=new DataView(out.buffer);let p=0,c=localLen;
 for(let i=0;i<entries.length;i++){
  const item=entries[i],name=names[i],len=item.bytes.length,crc=afCRC(item.bytes),offset=p;
  v.setUint32(p,0x04034b50,true);v.setUint16(p+4,20,true);v.setUint16(p+6,2048,true);v.setUint16(p+8,0,true);v.setUint16(p+10,0,true);v.setUint16(p+12,33,true);
  v.setUint32(p+14,crc,true);v.setUint32(p+18,len,true);v.setUint32(p+22,len,true);v.setUint16(p+26,name.length,true);v.setUint16(p+28,0,true);
  p+=30;out.set(name,p);p+=name.length;out.set(item.bytes,p);p+=len;
  v.setUint32(c,0x02014b50,true);v.setUint16(c+4,20,true);v.setUint16(c+6,20,true);v.setUint16(c+8,2048,true);v.setUint16(c+10,0,true);v.setUint16(c+12,0,true);v.setUint16(c+14,33,true);
  v.setUint32(c+16,crc,true);v.setUint32(c+20,len,true);v.setUint32(c+24,len,true);v.setUint16(c+28,name.length,true);v.setUint16(c+30,0,true);v.setUint16(c+32,0,true);v.setUint16(c+34,0,true);v.setUint16(c+36,0,true);
  v.setUint32(c+38,0,true);v.setUint32(c+42,offset,true);c+=46;out.set(name,c);c+=name.length;
 }
 v.setUint32(c,0x06054b50,true);v.setUint16(c+4,0,true);v.setUint16(c+6,0,true);v.setUint16(c+8,entries.length,true);v.setUint16(c+10,entries.length,true);v.setUint32(c+12,centralLen,true);v.setUint32(c+16,localLen,true);v.setUint16(c+20,0,true);
 return out;
}
const AF_3MF_CONTENT_TYPES='<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>';
const AF_3MF_RELATIONSHIPS='<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="model" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel" Target="/3D/3dmodel.model"/></Relationships>';
function afModelInks(inks,count){
 const hex=c=>typeof c==='string'&&c.length===7&&/^#[a-f0-9]{6}$/i.test(c);
 const split=inks?.split;
 // A plaquinha única aceita base de 0,8 a 6 mm. O kit miniatura + base
 // conserva 1,6 a 6 mm; etiquetas altas continuam de 6,4 a 30,4 mm.
 const validHeight=Number.isFinite(split)&&((split>=(count===1?.8:1.6)&&split<=6)||(count===1&&split>=6.4&&split<=30.4));
 return validHeight&&hex(inks.plate)&&hex(inks.relief)&&
  ((count===1&&inks.base===undefined)||(count===2&&hex(inks.base)));
}
// Opções locais de cada objeto. Não alterar a impressora, o filamento, o
// perfil global, o G-code ou o processo escolhido para as demais peças.
function afScreenFiles(parts,names,density){
 const header='<?xml version="1.0" encoding="UTF-8"?><config>';
 const prusa=[header],bambu=[header];
 const rules=[
  ['fill_pattern','sparse_infill_pattern','gyroid'],['fill_density','sparse_infill_density',density+'%'],
  ['perimeters','wall_loops','2'],['top_solid_layers','top_shell_layers','0'],
  ['bottom_solid_layers','bottom_shell_layers','0'],['top_solid_min_thickness','top_shell_thickness','0'],
  ['bottom_solid_min_thickness','bottom_shell_thickness','0']
 ];
 // Só rótulos fixos e a densidade inteira validada, sem dados da arte ou do cliente.
 for(const [i,part] of parts.entries()){
  const id=i+1,count=part.indices.length/3,name=names[i];
  prusa.push('<object id="'+id+'" instances_count="1"><metadata type="object" key="name" value="'+name+'"/>');
  bambu.push('<object id="'+id+'"><metadata key="name" value="'+name+'"/>');
  if(i<2)for(const [pk,bk,value] of rules){
   prusa.push('<metadata type="object" key="'+pk+'" value="'+value+'"/>');
   bambu.push('<metadata key="'+bk+'" value="'+value+'"/>');
  }
  prusa.push('<volume firstid="0" lastid="'+(count-1)+'"><metadata type="volume" key="name" value="'+name+'"/>'+
   '<metadata type="volume" key="volume_type" value="ModelPart"/></volume></object>');
  bambu.push('<metadata face_count="'+count+'"/><part id="'+id+'" subtype="normal_part"><metadata key="name" value="'+name+'"/></part></object>');
 }
 return [
  {name:'Metadata/model_settings.config',bytes:AF_TE.encode(bambu.join('')+'</config>')},
  {name:'Metadata/Slic3r_PE_model.config',bytes:AF_TE.encode(prusa.join('')+'</config>')}
 ];
}
function afMesh3mf(parts,inks,moldMaterial,plateInfill){
 const meta=plateInfill?' xmlns:slic3rpe="http://schemas.slic3r.org/3mf/2017/06" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">'+
  '<metadata name="Application">AlphaFest Estúdio 3D</metadata><metadata name="slic3rpe:Version3mf">1</metadata>'+
  '<metadata name="BambuStudio:3mfVersion">1</metadata>':'>';
 const model=['<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="pt-BR" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"'+meta+'<resources>'];
 const names=parts.length===3?['Placa plana','Macho - PETG mínimo','Fêmea - PETG mínimo']:
   ['Frente','Verso espelhado',...(moldMaterial?['Macho do enfeite - PETG mínimo','Fêmea vazada - PETG mínimo']:[]),'Presilha 1','Presilha 2','Presilha 3'];
 const items=[];
 // O recurso 9 fica fora do intervalo de IDs das peças (1 a 8).
 if(inks){
  const materials=[['Placa',inks.plate],['Relevo',inks.relief]];
  if(inks.base)materials.push(['Base',inks.base]);
  model.push('<basematerials id="9">',...materials.map(([name,color])=>
   '<base name="'+name+'" displaycolor="'+color.toUpperCase()+'"/>'),'</basematerials>');
 }
 if(moldMaterial){
  model.push('<basematerials id="9"><base name="PETG" displaycolor="#3386DE"/></basematerials>');
 }
 let nextX=0;
 for(const [partIndex,{positions,indices}] of parts.entries()){
  let minX=Infinity,maxX=-Infinity;
  let material=inks?' pid="9" pindex="'+(partIndex===0?0:2)+'"':'';
  if(moldMaterial||plateInfill){
   const firstMold=parts.length===7?2:1;
   material=' name="'+names[partIndex]+'"'+(moldMaterial&&(partIndex===firstMold||partIndex===firstMold+1)?' pid="9" pindex="0"':'');
  }
  model.push('<object id="'+(partIndex+1)+'" type="model"'+material+'><mesh><vertices>');
  for(let i=0;i<positions.length;i+=3){
   const x=positions[i],y=positions[i+1],z=positions[i+2];
   if(![x,y,z].every(n=>Number.isFinite(n)&&Math.abs(n)<=1e6))throw Error('geometry');
   minX=Math.min(minX,x);
   maxX=Math.max(maxX,x);
   model.push('<vertex x="'+x+'" y="'+y+'" z="'+z+'"/>');
  }
  model.push('</vertices><triangles>');
  for(let i=0;i<indices.length;i+=3){
   const raised=inks&&partIndex===0&&Math.max(positions[3*indices[i]+2],positions[3*indices[i+1]+2],positions[3*indices[i+2]+2])>inks.split+.001;
   model.push('<triangle v1="'+indices[i]+'" v2="'+indices[i+1]+'" v3="'+indices[i+2]+'"'+(raised?' pid="9" p1="1"':'')+'/>');
  }
  model.push('</triangles></mesh></object>');
  // The editor generates each part around its own origin and spaces the preview by 12 mm.
  const shift=nextX-minX;
  items.push('<item objectid="'+(partIndex+1)+'" transform="1 0 0 0 1 0 0 0 1 '+shift+' 0 0"/>');
  nextX+=maxX-minX+12;
 }
 model.push('</resources><build>',...items,'</build></model>');
 return afZip([
  {name:'[Content_Types].xml',bytes:AF_TE.encode(plateInfill?AF_3MF_CONTENT_TYPES.replace('</Types>','<Default Extension="config" ContentType="application/xml"/></Types>'):AF_3MF_CONTENT_TYPES)},
  {name:'_rels/.rels',bytes:AF_TE.encode(AF_3MF_RELATIONSHIPS)},
  {name:'3D/3dmodel.model',bytes:AF_TE.encode(model.join(''))},
  ...(plateInfill?afScreenFiles(parts,names,Number(plateInfill.slice(6))):[])
 ]);
}
const AF_EXPORT_TYPES={stl:'model/stl',zip:'application/zip','3mf':'model/3mf'};
async function afExportFile(req,env){
 if(!afOriginOk(req))return afApiError('Origem inválida',403);
 const u=await user(req,env);
 if(!u)return afApiError('Entre na conta para exportar',401);
 const scoped=plan(u)!=='studio';
 if(scoped&&!await activeProject(env.STUDIO_DB,u.id))return afApiError('Escolha um plano ativo para exportar.',403);
 if(!String(req.headers.get('Content-Type')||'').toLowerCase().includes('application/json'))return afApiError('Formato da requisição inválido',415);
 const day=new Date().toLocaleDateString('en-CA',{timeZone:'America/Sao_Paulo'});
 const quota=await env.STUDIO_DB.prepare("INSERT INTO studio_export_rate(day,user_id,total) VALUES(?,?,1) ON CONFLICT(day,user_id) DO UPDATE SET total=total+1 WHERE total<500 RETURNING total").bind(day,u.id).first();
 if(!quota)return afApiError('Limite de segurança atingido; contate o suporte',429);
 let data;try{data=await afReadBounded(req,AF_MAX_EXPORT_BODY)}catch(e){return afApiError(e?.message==='too_large'?'Arquivo muito grande':'Dados inválidos',e?.message==='too_large'?413:400)}
 if(scoped){
  const project=data?.project;
  if(typeof project?.id!=='string'||project.id.length!==36||!['cortador-carimbo','ejetor-brigadeiro','forma-silicone','miniatura-relevo','etiqueta-lapis','chaveiro-nome','termomoldagem'].includes(project.generator)||
     !Array.isArray(project.paths)||!project.paths.length||typeof project.example!=='boolean')return afApiError('Abra o projeto contratado.',403);
  const hash=await digest(JSON.stringify([project.generator,project.paths,project.example]));
  const allowed=await env.STUDIO_DB.prepare('SELECT 1 FROM studio_mp_project_access WHERE user_id=? AND project_id=? AND artwork_hash=?').bind(u.id,project.id,hash).first();
  if(!allowed)return afApiError('O projeto ou a arte não corresponde à compra ativa.',403);
 }
 const kind=data?.kind,parts=data?.parts;
 if(typeof kind!=='string'||!Object.hasOwn(AF_EXPORT_TYPES,kind)||!Array.isArray(parts)||parts.length<1||parts.length>8||(kind==='stl'&&parts.length!==1))return afApiError('Modelo inválido',400);
 const filename=String(data?.filename||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
 if(filename.length>100||!(/^[a-z0-9][a-z0-9._-]*\.(?:stl|zip|3mf)$/.test(filename))||!filename.endsWith('.'+kind))return afApiError('Nome de arquivo inválido',400);
 if(kind==='3mf'&&data.inks!==undefined&&!afModelInks(data.inks,parts.length))return afApiError('Cores do modelo inválidas',400);
 if(data.moldMaterial!==undefined){
  if(kind!=='3mf'||data.moldMaterial!=='PETG'||![3,7].includes(parts.length)||data.inks!==undefined)
   return afApiError('Kit de termomoldagem inválido. O mínimo para os moldes é PETG.',400);
  if(scoped&&data.project.generator!=='termomoldagem')
   return afApiError('Abra o projeto de termomoldagem contratado.',403);
 }
 if(data.plateInfill!==undefined){
  if(kind!=='3mf'||typeof data.plateInfill!=='string'||!/^gyroid(?:[1-4][0-9]|50)$/.test(data.plateInfill)||data.inks!==undefined||
   !(parts.length===7&&data.moldMaterial==='PETG'||parts.length===5&&data.moldMaterial===undefined))
   return afApiError('A tela exige o conjunto de placas do enfeite duplo.',400);
  if(scoped&&data.project.generator!=='termomoldagem')return afApiError('Abra o projeto de termomoldagem contratado.',403);
 }
 let triangles=0,vertices=0;
 for(const part of parts){
  if(!part||!Array.isArray(part.positions)||!Array.isArray(part.indices)||part.positions.length<9||part.positions.length%3||part.indices.length<3||part.indices.length%3||part.positions.length>360000)return afApiError('Geometria inválida',400);
  triangles+=part.indices.length/3;if(triangles>AF_MAX_TRIANGLES)return afApiError('Modelo excede o tamanho permitido',413);
  const max=part.positions.length/3;
  vertices+=max;if(kind==='3mf'&&vertices>AF_MAX_TRIANGLES)return afApiError('Modelo excede o tamanho permitido',413);
  for(let i=0;i<part.indices.length;i++){const v=part.indices[i];if(!Number.isSafeInteger(v)||v<0||v>=max)return afApiError('Índice de geometria inválido',400)}
 }
 let body;try{
  if(kind==='stl')body=afMeshStl(parts[0]);
  else if(kind==='3mf')body=afMesh3mf(parts,data.inks,data.moldMaterial,data.plateInfill);
  else{
   const base=filename.replace(/-modelos\.zip$/,'').replace(/\.zip$/,'');
   const partName=(part,i)=>['convexo','concavo'].includes(part.id)?part.id+'-petg':part.id||('parte-'+(i+1));
   const files=parts.map((part,i)=>({name:base+'-'+String(partName(part,i)).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9_-]/g,'').slice(0,45)+'.stl',bytes:afMeshStl(part)}));
   body=afZip(files);
  }
 }catch(e){console.error('studio-export-build-failed',String(e?.message||'unknown').slice(0,25));return afApiError('Não foi possível gerar o arquivo',400)}
 const delivery=kind==='3mf'
  ?env.STUDIO_DB.prepare("INSERT INTO studio_3mf_deliveries(day,total) VALUES(?,1) ON CONFLICT(day) DO UPDATE SET total=total+1").bind(day)
  :env.STUDIO_DB.prepare("INSERT INTO studio_export_deliveries(day,format,total) VALUES(?,?,1) ON CONFLICT(day,format) DO UPDATE SET total=total+1").bind(day,kind);
 await delivery.run().catch(()=>console.error('studio-export-count-failed',kind));
 return new Response(body,{status:200,headers:{'content-type':AF_EXPORT_TYPES[kind],'content-disposition':'attachment; filename="'+filename+'"','cache-control':'private, no-store','x-content-type-options':'nosniff'}});
}

async function route(req,env,ctx){
 try{
  const p=new URL(req.url).pathname;
  if(p==='/estudio-3d/conta/'&&req.method==='GET')return accountPage(req,env);
  if((p==='/estudio-3d/conta/sair/'||p==='/estudio-3d/conta/sair')&&req.method==='GET')return logoutPage(req,env);
  if((p==='/estudio-3d/conta/recuperar/'||p==='/estudio-3d/conta/recuperar')&&req.method==='GET')return recoveryPage(req,env);
  if((p==='/estudio-3d/conta/cadastro/'||p==='/estudio-3d/conta/cadastro')&&req.method==='GET')return signupPage(req,env);
  if(p===ROOT+'/auth/login'&&req.method==='POST')return passwordLogin(req,env);
  if(p===ROOT+'/auth/password'&&req.method==='POST')return updatePassword(req,env);
  if(p===ROOT+'/auth/register'&&req.method==='POST')return registerAccount(req,env,ctx);
  if(p===ROOT+'/health'&&req.method==='GET'){
   const billingEnabled=await publicBillingEnabled(env);
   return res({ok:true,phase:billingEnabled?'production':'pilot',billingEnabled});
  }
  if(p===ROOT+'/admin/mail-status'&&req.method==='GET')return adminMailStatus(req,env);
  if(p===ROOT+'/admin/mail-test'&&req.method==='POST')return adminSendTestEmail(req,env);
  if(p===ROOT+'/auth/request'&&req.method==='POST')return login(req,env);
  if(p===ROOT+'/auth/code'&&req.method==='POST')return verifyEmailCode(req,env);
  if(p===ROOT+'/auth/verify'&&(req.method==='GET'||req.method==='POST'))return verify(req,env);
  if(p===ROOT+'/auth/logout'&&req.method==='POST')return logout(req,env);
  if(p===ROOT+'/session'&&req.method==='GET'){const u=await user(req,env);return res({account:u?{email:u.email,plan:plan(u),projectUntil:plan(u)==='free'?(await activeProject(env.STUDIO_DB,u.id))?.ends_at:undefined,lifetime:u.access_level==='lifetime'&&!u.revoked_at,name:u.display_name||null,sessionStartedAt:u.session_started_at}:null})}
  if(p===ROOT+'/export/self-test'&&req.method==='GET'){const testUser=await user(req,env);if(!testUser||plan(testUser)!=='studio')return res({error:'Acesso restrito'},403);const p={positions:[0,0,0,10,0,0,0,10,0],indices:[0,1,2]};const stl=afMeshStl(p),zip=afZip([{name:'triangulo.stl',bytes:stl}]);const dv=new DataView(zip.buffer);return res({ok:true,stl_bytes:stl.length,stl_triangles:new DataView(stl.buffer).getUint32(80,true),zip_bytes:zip.length,zip_signature:dv.getUint32(0,true),zip_end_signature:dv.getUint32(zip.length-22,true),access_control:'server-checked'});}
  if(p===ROOT+'/export/file'&&req.method==='POST')return afExportFile(req,env);
  if(p===ROOT+'/access'&&req.method==='GET'){
   const u=await user(req,env);
   const entitled=!!u&&plan(u)==='studio';
   const phase=await publicBillingEnabled(env)?'production':'pilot';
   return res({canExport:entitled,entitled,phase,exportImplemented:entitled,formats:['stl','zip','3mf'],native3mf:true});
  }
  if(p===ROOT+'/billing/plans'&&req.method==='GET'){
   const project=await env.STUDIO_DB.prepare("SELECT 1 FROM studio_mp_project_config p JOIN studio_mp_merchant_config m WHERE p.id=1 AND p.checkout_enabled=1 AND m.application_id='3748340846476421' AND m.seller_id='188552618' AND m.checkout_enabled=1 AND m.settlement_enabled=1").first();
   return res({enabled:await publicBillingEnabled(env),amounts:{...(project?{project:990}:{}),week:1490,month:3990,year:39900}});
  }
  if((p===ROOT+'/billing/checkout'||p===ROOT+'/billing/portal')&&req.method==='POST'){
   if(!allowed(req))return res({error:'Origem inválida'},403);
   if(p.endsWith('/checkout')&&!await publicBillingEnabled(env))return res({error:'Assinaturas ainda em homologação'},503);
   return res({url:BASE+'/estudio-3d/pagamentos/planos/'});
  }
  if(p===ROOT+'/stripe/webhook'&&req.method==='POST')return res({error:'Webhook não configurado'},503);
  if(p===ROOT+'/projects'&&req.method==='GET')return res({projects:[]});
  return res({error:'Não encontrado'},404);
 }catch(e){console.error('studio-api-failure',e?.name);return res({error:'Falha interna'},500)}
}
// Carry only a recognized product code through the login, registration and
// email confirmation forms. No external return URL or checkout is accepted.
function keepPlan(html,chosen){
 const note='<p class="choice"><strong>Plano '+chosen.label+'</strong> · Você voltará aos planos para confirmar a contratação. <a href="'+PLANS+'">Trocar plano</a></p>';
 return html.replace('<main>','<main>'+note)
  .replace(/action="(\/estudio-3d\/api\/auth\/(?:login|request|code|register|verify))"/g,'action="$1'+chosen.query+'"')
  .replace(/href="(\/estudio-3d\/conta\/(?:cadastro\/)?)"/g,'href="$1'+chosen.query+'"')
  .replaceAll('Confirmar código e abrir minha conta','Confirmar código e voltar aos planos');
}
export default {async scheduled(_event,env,ctx){ctx.waitUntil(processAdminAlerts(env).catch(()=>console.error('studio_admin_alert_cron_failed')))},async fetch(req,env,ctx){
 try{
  const response=await route(req,env,ctx);
  const issued=response.headers.get('x-afstudio-form-issued');
  if(!issued)return response;
  const fingerprint=await clientFingerprint(req);
  await env.STUDIO_DB.prepare('INSERT OR IGNORE INTO studio_form_nonces(token_hash,client_hash,expires_at) VALUES (?,?,?)').bind(await digest(issued),fingerprint,unix()+1800).run();
  const headers=new Headers(response.headers);
  headers.delete('x-afstudio-form-issued');
  const chosen=selection(req);
  const body=chosen?keepPlan(await response.text(),chosen):response.body;
  return new Response(body,{status:response.status,statusText:response.statusText,headers});
 }catch(err){
  console.error('studio-account-render-error',err?.name||'unknown');
  const body='<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Área de contas — AlphaFest</title></head><body style="font:16px Arial,sans-serif;background:#f2f8ff;color:#174b7d;margin:0;padding:10vh 20px"><main style="max-width:580px;margin:auto;padding:30px;background:#fff;border-radius:16px"><h1>Não foi possível abrir a área de contas</h1><p>O Estúdio encontrou uma falha temporária. Sua conta e seu plano foram preservados.</p><p><a href="/estudio-3d/conta/">Tentar novamente</a> · <a href="/estudio-3d/">Voltar ao Estúdio</a></p></main></body></html>';
  return new Response(body,{status:503,headers:{'content-type':'text/html; charset=utf-8','cache-control':'no-store','referrer-policy':'no-referrer'}});
 }
}}
