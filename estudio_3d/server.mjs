import express from 'express';
import { rateLimit } from 'express-rate-limit';
import Stripe from 'stripe';
import { DatabaseSync } from 'node:sqlite';
import { randomBytes, randomUUID, createHash, scrypt, timingSafeEqual } from 'node:crypto';
import { promisify } from 'node:util';
import { mkdirSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { generators } from './web/src/generators.js';

const root=fileURLToPath(new URL('.',import.meta.url));
const production=process.env.NODE_ENV==='production';
const app=express();
const dataRoot=resolve(root,process.env.STUDIO_DATA_DIR || 'data');
mkdirSync(dataRoot,{recursive:true,mode:0o700});
const db=new DatabaseSync(join(dataRoot,'studio.sqlite'));
db.exec(`
  PRAGMA journal_mode=WAL;
  PRAGMA foreign_keys=ON;
  CREATE TABLE IF NOT EXISTS members (
    id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL, password TEXT NOT NULL,
    stripe_customer TEXT UNIQUE, stripe_subscription TEXT UNIQUE, subscription_status TEXT,
    checkout_id TEXT
  );
  CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY, member_id TEXT NOT NULL REFERENCES members(id) ON DELETE CASCADE, expires INTEGER NOT NULL
  );
  CREATE TABLE IF NOT EXISTS password_resets (
    token_hash TEXT PRIMARY KEY, member_id TEXT NOT NULL REFERENCES members(id) ON DELETE CASCADE,
    expires INTEGER NOT NULL
  );
  CREATE INDEX IF NOT EXISTS password_resets_member ON password_resets(member_id);
  CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY, member_id TEXT NOT NULL REFERENCES members(id) ON DELETE CASCADE,
    name TEXT NOT NULL, content TEXT NOT NULL, updated TEXT NOT NULL
  );
  CREATE INDEX IF NOT EXISTS projects_member ON projects(member_id,updated);
`);

const prices={month:process.env.STRIPE_STUDIO_MONTHLY_PRICE_ID,year:process.env.STRIPE_STUDIO_ANNUAL_PRICE_ID};
const base=process.env.APP_BASE_URL?.replace(/\/$/,'');
const mountedPath=process.env.STUDIO_MOUNT_PATH || '';
if(mountedPath && !/^\/(?:[a-z0-9-]+\/)+$/.test(mountedPath)) throw new Error('STUDIO_MOUNT_PATH precisa começar e terminar com barra.');
const billingReturns=mountedPath
  ? {success:mountedPath+'?assinatura=processando#conta',cancel:mountedPath+'#planos',portal:mountedPath+'#conta'}
  : {success:'/conta?assinatura=processando',cancel:'/planos',portal:'/conta'};
const billingEnabled=Boolean(
  base?.startsWith('https://') && prices.month && prices.year &&
  process.env.STRIPE_SECRET_KEY && process.env.STRIPE_WEBHOOK_SECRET
);
const stripe=billingEnabled?new Stripe(process.env.STRIPE_SECRET_KEY):null;
const lifetimeMemberId=process.env.STUDIO_LIFETIME_MEMBER_ID?.trim();
const hasLifetimeAccess=(member)=>Boolean(lifetimeMemberId && member?.id===lifetimeMemberId);
const hasStudio=(member)=>hasLifetimeAccess(member)||['active','trialing'].includes(member?.subscription_status);
const derive=promisify(scrypt);
const sessionCookie='alphafest_studio_session';
const life=30*24*60*60*1000;
const secureCookie=production && !process.env.ALLOW_HTTP_COOKIE;
const cookieOptions={httpOnly:true,secure:secureCookie,sameSite:'lax',path:'/'};
const hashToken=(token)=>createHash('sha256').update(token).digest('hex');
const publicMember=(member)=>({
  id:member.id,name:member.name,email:member.email,
  plan:hasStudio(member)?'studio':'free', lifetime:hasLifetimeAccess(member), billingAccount:Boolean(member.stripe_customer)
});

app.disable('x-powered-by');
app.use((req,res,next)=>{
  res.set('X-Content-Type-Options','nosniff');
  res.set('Referrer-Policy','strict-origin-when-cross-origin');
  next();
});

function saveStripeSubscription(subscription) {
  const memberId=subscription.metadata?.studio_member;
  const customer=typeof subscription.customer==='string'?subscription.customer:subscription.customer?.id;
  if(!memberId || !customer) return;
  const permitted = subscription.items.data.some(({price})=>Object.values(prices).includes(price.id));
  const subscriptionStatus=permitted?subscription.status:'canceled';
  db.prepare(`UPDATE members SET stripe_customer=?,stripe_subscription=?,subscription_status=?,checkout_id=NULL
              WHERE id=? AND (stripe_customer IS NULL OR stripe_customer=?)
                AND (stripe_subscription IS NULL OR stripe_subscription=? OR subscription_status IN ('canceled','incomplete_expired'))`)
    .run(customer,subscription.id,subscriptionStatus,memberId,customer,subscription.id);
}

app.post('/api/billing/webhook',express.raw({type:'application/json'}),async(req,res)=>{
  if(!stripe) return res.sendStatus(503);
  let event;
  try {
    event=stripe.webhooks.constructEvent(req.body,req.get('stripe-signature'),process.env.STRIPE_WEBHOOK_SECRET);
  } catch { return res.sendStatus(400); }
  const data=event.data.object;
  if(['customer.subscription.created','customer.subscription.updated','customer.subscription.deleted'].includes(event.type)){
    saveStripeSubscription(await stripe.subscriptions.retrieve(data.id));
  } else if(event.type==='checkout.session.completed' && typeof data.subscription==='string'){
    saveStripeSubscription(await stripe.subscriptions.retrieve(data.subscription));
  }
  res.json({received:true});
});

app.use('/api',express.json({limit:'5mb'}),(req,res,next)=>{
  res.set('Cache-Control','no-store');
  if(!['GET','HEAD','OPTIONS'].includes(req.method) && req.get('X-Studio-Request')!=='1'){
    return res.status(403).json({error:'Requisição inválida.'});
  }
  const token=req.headers.cookie?.split(/;\s*/).find(c=>c.startsWith(sessionCookie+'='))?.slice(sessionCookie.length+1);
  if(token && /^[a-f0-9]{64}$/.test(token)){
    req.sessionHash=hashToken(token);
    req.member=db.prepare(`SELECT members.* FROM sessions JOIN members ON members.id=sessions.member_id
                           WHERE token_hash=? AND expires>?`).get(req.sessionHash,Date.now());
  }
  next();
});
function requireMember(req,res,next){
  if(!req.member) return res.status(401).json({error:'Entre na sua conta para continuar.'});
  next();
}
function requireStudio(req,res,next){
  if(!hasStudio(req.member)) return res.status(403).json({error:'O salvamento na nuvem está disponível no plano Studio.'});
  next();
}
function startSession(req,res,member){
  if(req.sessionHash) db.prepare('DELETE FROM sessions WHERE token_hash=?').run(req.sessionHash);
  db.prepare('DELETE FROM sessions WHERE expires<=?').run(Date.now());
  const token=randomBytes(32).toString('hex');
  db.prepare('INSERT INTO sessions VALUES (?,?,?)').run(hashToken(token),member.id,Date.now()+life);
  res.cookie(sessionCookie,token,{...cookieOptions,maxAge:life});
  res.json({account:publicMember(member)});
}
const authLimit=rateLimit({
  windowMs:15*60*1000,limit:35,standardHeaders:'draft-8',legacyHeaders:false,
  message:{error:'Muitas tentativas. Tente novamente em alguns minutos.'}
});
const emailFrom=(value)=>typeof value==='string'?value.trim().toLowerCase():'';
const newPassword=async(password)=>{
  const salt=randomBytes(18).toString('hex');
  return salt+':'+(await derive(password,salt,64)).toString('hex');
};
const verifyPassword=async(password,stored)=>{
  const [salt,key]=stored.split(':');
  return timingSafeEqual(await derive(password,salt,64),Buffer.from(key,'hex'));
};
const placeholder='17deee1b07042249765cfc3195101ac9aae5:'+Buffer.alloc(64).toString('hex');
app.get('/api/session',(req,res)=>res.json({account:req.member?publicMember(req.member):null}));
app.post('/api/account/register',authLimit,async(req,res)=>{
  const {password}=req.body;
  const name=typeof req.body.name==='string'?req.body.name.trim():'';
  const email=emailFrom(req.body.email);
  if(name.length<2 || name.length>80 || email.length>254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) ||
      typeof password!=='string' || password.length<10 || password.length>128){
    return res.status(400).json({error:'Informe seu nome, um e-mail válido e uma senha de 10 a 128 caracteres.'});
  }
  const encrypted=await newPassword(password);
  const member={id:randomUUID(),email,name};
  try {
    db.prepare('INSERT INTO members (id,email,name,password) VALUES (?,?,?,?)').run(member.id,email,name,encrypted);
  } catch(error){
    if(db.prepare('SELECT id FROM members WHERE email=?').get(email)){
      return res.status(409).json({error:'Já existe uma conta com esse e-mail. Use a opção Entrar.'});
    }
    throw error;
  }
  startSession(req,res,member);
});
app.post('/api/account/login',authLimit,async(req,res)=>{
  const email=emailFrom(req.body.email),password=req.body.password;
  const member=db.prepare('SELECT * FROM members WHERE email=?').get(email);
  if(typeof password!=='string' || password.length>128 ||
     !await verifyPassword(password,member?.password || placeholder) || !member){
    return res.status(401).json({error:'E-mail ou senha inválidos.'});
  }
  startSession(req,res,member);
});
const resetLimit=rateLimit({
  windowMs:15*60*1000,limit:5,standardHeaders:'draft-8',legacyHeaders:false,
  message:{error:'Muitas tentativas. Aguarde alguns minutos.'}
});
app.post('/api/account/forgot-password',resetLimit,async(req,res)=>{
  const message='Se existir uma conta com este e-mail, enviaremos instruções para redefinir a senha.';
  const email=emailFrom(req.body?.email);
  if(email.length>254 || !/^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/.test(email)){
    return res.status(400).json({error:'Informe um e-mail válido.'});
  }
  const member=db.prepare('SELECT id FROM members WHERE email=?').get(email);
  if(!member)return res.json({message});
  if(!base?.startsWith('https://') || !process.env.RESEND_API_KEY ||
     !process.env.STUDIO_EMAIL_FROM){
    console.error('Studio password reset: email service not configured');
    return res.status(503).json({error:'Serviço de recuperação temporariamente indisponível.'});
  }
  const token=randomBytes(32).toString('hex');
  const tokenHash=hashToken(token);
  db.prepare('DELETE FROM password_resets WHERE member_id=? OR expires<=?').run(member.id,Date.now());
  db.prepare('INSERT INTO password_resets VALUES (?,?,?)').run(tokenHash,member.id,Date.now()+30*60*1000);
  const url=new URL((mountedPath || '/')+'?redefinir='+encodeURIComponent(token),base+'/').toString();
  try{
    const response=await fetch('https://api.resend.com/emails',{
      method:'POST',headers:{Authorization:'Bearer '+process.env.RESEND_API_KEY,'Content-Type':'application/json'},
      body:JSON.stringify({
        from:process.env.STUDIO_EMAIL_FROM,to:[email],
        subject:'Redefinir senha - AlphaFest Studio',
        text:'Recebemos uma solicitação para redefinir sua senha. Acesse o link em até 30 minutos: '+url+
          '\\nSe você não solicitou, ignore esta mensagem.'
      })
    });
    if(!response.ok)throw new Error('Resend HTTP '+response.status);
  }catch(error){
    db.prepare('DELETE FROM password_resets WHERE token_hash=?').run(tokenHash);
    console.error('Studio password reset delivery failed',error.message);
    return res.status(503).json({error:'Não foi possível enviar o e-mail agora. Tente novamente mais tarde.'});
  }
  res.json({message});
});
app.post('/api/account/reset-password',resetLimit,async(req,res)=>{
  const token=req.body?.token,password=req.body?.password;
  if(typeof token!=='string' || !/^[a-f0-9]{64}$/.test(token) ||
     typeof password!=='string' || password.length<10 || password.length>128){
    return res.status(400).json({error:'Link inválido ou senha fora do limite de 10 a 128 caracteres.'});
  }
  const tokenHash=hashToken(token);
  const record=db.prepare('SELECT member_id FROM password_resets WHERE token_hash=? AND expires>?')
    .get(tokenHash,Date.now());
  if(!record)return res.status(400).json({error:'Link inválido ou expirado. Solicite outro.'});
  const encrypted=await newPassword(password);
  db.exec('BEGIN IMMEDIATE');
  try{
    const consumed=db.prepare('DELETE FROM password_resets WHERE token_hash=? AND expires>?')
      .run(tokenHash,Date.now());
    if(!consumed.changes)throw new Error('Reset token already consumed');
    db.prepare('UPDATE members SET password=? WHERE id=?').run(encrypted,record.member_id);
    db.prepare('DELETE FROM sessions WHERE member_id=?').run(record.member_id);
    db.prepare('DELETE FROM password_resets WHERE member_id=?').run(record.member_id);
    db.exec('COMMIT');
  }catch(error){
    db.exec('ROLLBACK');
    return res.status(400).json({error:'Link inválido ou expirado. Solicite outro.'});
  }
  res.clearCookie(sessionCookie,cookieOptions).json({ok:true});
});

app.post('/api/account/logout',(req,res)=>{
  if(req.sessionHash) db.prepare('DELETE FROM sessions WHERE token_hash=?').run(req.sessionHash);
  res.clearCookie(sessionCookie,cookieOptions).json({ok:true});
});

function validateProject(content) {
  if (!content?.generator || !Object.hasOwn(generators,content.generator)) return false;
  const defaults=generators[content.generator].defaults;
  return typeof content.artName==='string' && content.artName.length<=120 &&
    typeof content.example==='boolean' && typeof content.settings==='object' && content.settings!==null &&
    Object.entries(content.settings).every(([key,v])=>Object.hasOwn(defaults,key) && typeof v===typeof defaults[key] && (typeof v==='boolean'||typeof v==='string' && v.length<=30 || Number.isFinite(v))) &&
    Array.isArray(content.paths) && content.paths.length>0 && content.paths.length<=450 &&
    content.paths.reduce((total,path)=>total+(Array.isArray(path)?path.length:1e6),0)<=50000 &&
    content.paths.every(path=>path.length>=3 && path.every(p=>Array.isArray(p)&&p.length===2&&p.every(v=>Number.isFinite(v)&&Math.abs(v)<=2)));
}
app.get('/api/projects',requireMember,(req,res)=>{
  const rows=db.prepare('SELECT id,name,content,updated FROM projects WHERE member_id=? ORDER BY updated DESC LIMIT 100').all(req.member.id);
  res.json({projects:rows.map(row=>({...row,content:JSON.parse(row.content)}))});
});
app.post('/api/projects',requireMember,requireStudio,(req,res)=>{
  const name=typeof req.body.name==='string'?req.body.name.trim():'';
  if(!name || name.length>80 || !validateProject(req.body.content)){
    return res.status(400).json({error:'O nome ou os dados do projeto são inválidos.'});
  }
  const updated=new Date().toISOString();
  const payload=JSON.stringify(req.body.content);
  const id=typeof req.body.id==='string'?req.body.id:'';
  if(id){
    const update=db.prepare('UPDATE projects SET name=?,content=?,updated=? WHERE member_id=? AND id=?')
      .run(name,payload,updated,req.member.id,id);
    if(!update.changes) return res.status(404).json({error:'Projeto não encontrado.'});
    return res.json({id,name,updated});
  }
  const count=db.prepare('SELECT count(*) AS count FROM projects WHERE member_id=?').get(req.member.id).count;
  if(count>=100) return res.status(409).json({error:'Você atingiu o limite de 100 projetos na nuvem.'});
  const newId=randomUUID();
  db.prepare('INSERT INTO projects VALUES (?,?,?,?,?)').run(newId,req.member.id,name,payload,updated);
  res.json({id:newId,name,updated});
});
app.delete('/api/projects/:id',requireMember,(req,res)=>{
  db.prepare('DELETE FROM projects WHERE id=? AND member_id=?').run(req.params.id,req.member.id);
  res.json({ok:true});
});

let cachedPrices;
app.get('/api/billing/plans',async(req,res)=>{
  if(!stripe) return res.json({enabled:false});
  if(!cachedPrices || cachedPrices.expires<Date.now()){
    const rows=await Promise.all(Object.values(prices).map(id=>stripe.prices.retrieve(id)));
    if(rows.some((price,i)=>!price.active || price.currency!=='brl' || price.unit_amount==null ||
      price.recurring?.interval!==Object.keys(prices)[i] || price.recurring.interval_count!==1)){
      return res.json({enabled:false});
    }
    cachedPrices={expires:Date.now()+10*60*1000,amounts:{month:rows[0].unit_amount,year:rows[1].unit_amount}};
  }
  res.json({enabled:true,amounts:cachedPrices.amounts});
});
const billingLimit=rateLimit({windowMs:10*60*1000,limit:20,standardHeaders:'draft-8',legacyHeaders:false});
const checkoutInFlight=new Set();
app.post('/api/billing/checkout',billingLimit,requireMember,async(req,res)=>{
  if(hasLifetimeAccess(req.member)) return res.status(409).json({error:'Sua conta já tem acesso vitalício ao plano Studio.'});
  if(!stripe) return res.status(503).json({error:'A cobrança ainda não está configurada.'});
  const {cadence}=req.body;
  if(!['month','year'].includes(cadence)) return res.status(400).json({error:'Periodicidade inválida.'});
  const member=req.member;
  if(member.stripe_subscription && !['canceled','incomplete_expired'].includes(member.subscription_status)){
    return res.status(409).json({error:'Você já tem uma assinatura. Gerencie-a pela sua conta.'});
  }
  if(checkoutInFlight.has(member.id)) return res.status(409).json({error:'Já estamos preparando seu checkout.'});
  checkoutInFlight.add(member.id);
  try {
    if(member.checkout_id){
      const previous=await stripe.checkout.sessions.retrieve(member.checkout_id);
      if(previous.status==='complete') return res.status(409).json({error:'Seu pagamento está sendo confirmado. Aguarde alguns instantes.'});
      if(previous.status==='open'){
        if(previous.metadata?.cadence===cadence && previous.url) return res.json({url:previous.url});
        await stripe.checkout.sessions.expire(previous.id);
      }
    }
    const price=await stripe.prices.retrieve(prices[cadence]);
    if(!price.active || price.currency!=='brl' || price.unit_amount==null || price.recurring?.interval!==cadence ||
        price.recurring.interval_count!==1){
      return res.status(503).json({error:'Este plano ainda não está disponível.'});
    }
    let customer=member.stripe_customer;
    if(!customer){
      const newCustomer=await stripe.customers.create({
        email:member.email,name:member.name,metadata:{studio_member:member.id}
      },{idempotencyKey:'studio-customer-'+member.id});
      customer=newCustomer.id;
      db.prepare('UPDATE members SET stripe_customer=? WHERE id=?').run(customer,member.id);
    }
    const session=await stripe.checkout.sessions.create({
      mode:'subscription',customer,line_items:[{price:prices[cadence],quantity:1}],
      success_url:base+billingReturns.success,cancel_url:base+billingReturns.cancel,
      client_reference_id:member.id,metadata:{cadence},subscription_data:{metadata:{studio_member:member.id}}
    });
    db.prepare('UPDATE members SET checkout_id=? WHERE id=?').run(session.id,member.id);
    res.json({url:session.url});
  } finally {
    checkoutInFlight.delete(member.id);
  }
});
app.post('/api/billing/portal',billingLimit,requireMember,async(req,res)=>{
  if(!stripe || !req.member.stripe_customer) return res.status(404).json({error:'Ainda não há assinatura vinculada à sua conta.'});
  const portal=await stripe.billingPortal.sessions.create({customer:req.member.stripe_customer,return_url:base+billingReturns.portal});
  res.json({url:portal.url});
});

app.use('/api',(req,res)=>res.status(404).json({error:'Página não encontrada.'}));
if(production){
  app.use(express.static(join(root,'dist')));
  app.get(/.*/,(req,res)=>res.sendFile(join(root,'dist','index.html')));
} else {
  const {createServer}=await import('vite');
  const vite=await createServer({configFile:join(root,'vite.config.js'),server:{middlewareMode:true,allowedHosts:['.preview.chatgpt.site']}});
  app.use(vite.middlewares);
}
app.use((error,req,res,next)=>{
  if(res.headersSent) return next(error);
  const status=error.status>=400 && error.status<500?error.status:500;
  if(status===500) console.error('Request failed',req.path,error.code || error.name);
  res.status(status).json({error:status===413?'O projeto excede o tamanho máximo.':'Não foi possível concluir esta ação.'});
});
app.listen(Number(process.env.PORT||3000),'0.0.0.0',()=>console.log('AlphaFest Studio 3D disponível na porta '+(process.env.PORT||3000)));
