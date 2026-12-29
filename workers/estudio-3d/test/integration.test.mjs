import {thermo} from '../termo.mjs';
import studioEditor,{trackModels,measurePage} from '../editor.mjs';
import {runInNewContext} from 'node:vm';
import {pencil,keychain,afNameArt} from '../lapis.mjs';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { DatabaseSync } from 'node:sqlite';
import { createHash, createHmac } from 'node:crypto';
import { test } from 'node:test';
import mercadoPago, { addMonthsClamped } from '../mercado-pago.mjs';
import planos from '../planos.mjs';
import api from '../api.mjs';
import {browserRequest,identify,channel,cleanMetrics,linkChannel,toolNames} from '../metricas.mjs';
import {miniature,rocket,buildMiniature} from '../miniatura.mjs';
import {silicone,heart,buildSilicone} from '../silicone.mjs';
import {ejector,buildEjector,flower} from '../ejetor.mjs';
import central from '../central.mjs';

const schema = await readFile(new URL('./schema.sql', import.meta.url), 'utf8');
const merchantPilot = await readFile(new URL('../migrations/001_merchant_pilot.sql', import.meta.url), 'utf8');
const deliveries = await readFile(new URL('../migrations/002_3mf_deliveries.sql', import.meta.url), 'utf8');
const singleProject = await readFile(new URL("../migrations/003_project.sql", import.meta.url), "utf8");
const internal = await readFile(new URL('../migrations/005_internos.sql', import.meta.url), 'utf8');
const metrics = await readFile(new URL('../migrations/004_metricas.sql', import.meta.url), 'utf8');
const toolsMigration = await readFile(new URL('../migrations/007_ferramentas.sql', import.meta.url), 'utf8');
const host = 'https://alphafest.com.br';
const mp = '/estudio-3d/mercadopago-novo';
const plans = '/estudio-3d/pagamentos/planos/';
const studioApi = '/estudio-3d/api';
const application = '3748340846476421';
const seller = '188552618';
const secret = 'local-webhook-test-secret';
const current = Math.floor(Date.now() / 1000);
const iso = t => new Date(t * 1000).toISOString();
const sha = s => createHash('sha256').update(s).digest('hex');
const tokens = { buyer:'a'.repeat(64), other:'b'.repeat(64), lifetime:'c'.repeat(64) };
const cookie = u => 'afstudio_session=' + tokens[u];
const cookieHeaders = u => u ? { cookie:cookie(u) } : {};

function fixture(t) {
  const db = new DatabaseSync(':memory:');
  t.after(() => db.close());
  db.exec(schema);
  db.exec(merchantPilot);
  db.exec(deliveries);
  db.exec(singleProject);
  db.exec(metrics);db.exec(internal);db.exec(toolsMigration);
  for (const [user,token] of Object.entries(tokens)) {
    db.prepare('INSERT INTO studio_users(id,email,email_verified_at) VALUES(?,?,CURRENT_TIMESTAMP)').run(user,user+'@example.org');
    db.prepare('INSERT INTO studio_sessions(session_hash,user_id,expires_at) VALUES(?,?,?)').run(sha(token),user,current+86400);
  }
  db.exec("INSERT INTO studio_entitlements(user_id,access_level) VALUES('lifetime','lifetime')");
  db.prepare("INSERT INTO studio_mp_merchant_config(application_id,seller_id) VALUES(?,?)").run(application,seller);
  db.exec("INSERT INTO studio_mp_config(id,access_enabled) VALUES(1,1); INSERT INTO studio_billing_config(id,stripe_account_id) VALUES(1,'stripe_fixture')");
  db.exec("INSERT INTO studio_weekly_price(id,stripe_price_id,active) VALUES(1,'price_test_fixture',1)");
  const d1 = {
    prepare(sql) {
      return { bind(...params) {
        return { async first(){return db.prepare(sql).get(...params)},
          async all(){return {results:db.prepare(sql).all(...params)}},
          async run(){return {meta:db.prepare(sql).run(...params)}} };
      }, first: async () => db.prepare(sql).get(), all: async () => ({results:db.prepare(sql).all()}) };
    },
    async batch(statements) {
      db.exec('BEGIN');
      try {
        const results = [];
        for (const statement of statements) results.push(await statement.run());
        db.exec('COMMIT');
        return results;
      } catch (err) { db.exec('ROLLBACK'); throw err; }
    }
  };
  const env = { STUDIO_DB:d1, MP_PRODUCTION_ACCESS_TOKEN:'APP_USR-local-fixture',
    MP_PRODUCTION_WEBHOOK_SECRET:secret, MP_PRODUCTION_APP_ID:application, MP_PRODUCTION_SELLER_ID:seller };
  const remote = new Map([['/users/me',{id:seller,site_id:'MLB'}]]);
  t.mock.method(globalThis, 'fetch', async (url, opts) => {
    const target = new URL(url);
    assert.equal(target.origin,'https://api.mercadopago.com');
    assert.equal(opts.headers.authorization,'Bearer APP_USR-local-fixture');
    const handler = remote.get(target.pathname);
    if (typeof handler === 'function') return handler(opts);
    return handler ? Response.json(handler) : Response.json({}, {status:404});
  });
  return {db,env,remote,enable:() => db.exec('UPDATE studio_mp_merchant_config SET settlement_enabled=1,checkout_enabled=1')};
}

function get(worker,path,env,u) {
  return worker.fetch(new Request(host+path,{headers:cookieHeaders(u)}),env);
}
function form(path,env,fields,user='buyer',purpose='checkout') {
  const csrf=sha('afstudio-mp-v1:'+purpose+':'+tokens[user]);
  return mercadoPago.fetch(new Request(host+mp+path,{method:'POST',
    headers:{origin:host,...cookieHeaders(user)},body:new URLSearchParams({csrf,...fields})}),env);
}
function notice(env,topic,id,body={},valid=true) {
  const ts=Date.now(), requestId='integration-fixture';
  const signature=createHmac('sha256',secret).update('id:'+id.toLowerCase()+';request-id:'+requestId+';ts:'+ts+';').digest('hex');
  const qs=new URLSearchParams({'data.id':id,type:topic});
  return mercadoPago.fetch(new Request(host+mp+'/webhook?'+qs,{method:'POST',headers:{
    'x-request-id':requestId,'x-signature':'ts='+ts+',v1='+(valid?signature:'0'.repeat(64))
  },body:JSON.stringify({data:{id},type:topic,application_id:application,user_id:seller,...body})}),env);
}
async function access(env,user) {
  return (await (await get(api,studioApi+'/access',env,user)).json()).canExport;
}
function exportFile(env,user,origin=host,inks,single=false,moldMaterial,count=3,plateInfill) {
  const mesh={positions:[0,0,0,10,0,0,0,10,0,0,0,10],indices:[0,2,1,0,1,3,1,2,3,2,0,3]};
  return api.fetch(new Request(host+studioApi+'/export/file',{method:'POST',headers:{
    origin,'content-type':'application/json',...cookieHeaders(user)
  },body:JSON.stringify({kind:'3mf',filename:'projeto.3mf',parts:single?[mesh]:moldMaterial||plateInfill?Array(count).fill(mesh):[mesh,mesh],inks,moldMaterial,plateInfill})}),env);
}

test('venda fechada, Stripe disponível como alternativa e acesso vitalício preservado', async t => {
  const {env,db,enable}=fixture(t);
  assert.equal((await form('/checkout',env,{plan:'weekly'})).status,503);
  const closed=await (await get(planos,plans,env,'buyer')).text();
  assert.equal((await (await get(api,studioApi+'/health',env)).json()).billingEnabled,false);
  const account=await (await get(api,'/estudio-3d/conta/',env,'buyer')).text();
  assert.ok(account.includes('href="'+plans+'">Ver planos do Estúdio'));
  const lifetime=await (await get(api,'/estudio-3d/conta/',env,'lifetime')).text();
  assert.match(lifetime,/Studio vitalício/);
  assert.doesNotMatch(lifetime,/Ver planos do Estúdio/);
  for(const price of ['14,90','39,90','399,00'])assert.ok(closed.includes(price));
  assert.doesNotMatch(closed, /action="[^"]*checkout/);
  db.exec('UPDATE studio_billing_config SET checkout_enabled=1');
  assert.match(await (await get(planos,plans,env,'buyer')).text(), /Contratar Semanal · Stripe/);
  enable();
  const guest=await (await get(planos,plans,env)).text();
  assert.equal((guest.match(/Entrar para contratar/g)||[]).length,3);
  assert.doesNotMatch(guest,/action="[^"]*checkout/);
  const billing=await (await get(api,studioApi+'/billing/plans',env)).json();
  assert.deepEqual(billing,{enabled:true,amounts:{week:1490,month:3990,year:39900}});
  const health=await (await get(planos,'/estudio-3d/pagamentos/health',env)).json();
  assert.ok(health.mercadoPagoReady&&Object.values(health.plans).every(plan=>plan.enabled));
  const faq=await (await get(central,'/estudio-3d/central/ajuda/',env)).text();
  assert.match(faq,/Baixar projeto em 3MF/);
  assert.match(faq,/Cancelar renovação automática/);
  const open=await (await get(planos,plans,env,'buyer')).text();
  assert.match(open, /Contratar Semanal · Mercado Pago/);
  assert.match(open, /Contratar Mensal · Mercado Pago/);
  assert.match(open, /Contratar Anual · Mercado Pago/);
  assert.doesNotMatch(open, /Contratar Semanal · Stripe/);
  const lifetimePage=await (await get(planos,plans,env,'lifetime')).text();
  assert.match(lifetimePage,/Seu Studio vitalício está ativo/);
  assert.ok(lifetimePage.includes('lifetime@example.org'));
  assert.ok(lifetimePage.includes('href="/estudio-3d/conta/sair/">Trocar de conta'));
  assert.doesNotMatch(lifetimePage,/action="[^"]*checkout/);
  assert.doesNotMatch(lifetimePage,/buyer@example.org/);
  assert.equal((await form('/checkout',env,{plan:'weekly'},'lifetime')).status,409);
  assert.equal(await access(env,'lifetime'),true);
});

test('piloto privado restrito ao semanal e à conta autorizada', async t => {
  const {env,db}=fixture(t);
  db.exec("UPDATE studio_mp_merchant_config SET settlement_enabled=1; INSERT INTO studio_mp_pilot(id,user_id,expires_at,enabled) VALUES(1,'other',unixepoch('now')+3600,1)");
  db.prepare("INSERT INTO studio_mp_merchant_pilot VALUES(?,'buyer','weekly',unixepoch('now')+3600,1)").run(application);
  assert.equal((await form('/checkout',env,{plan:'weekly'},'other')).status,503);
  assert.equal((await form('/checkout',env,{plan:'annual'})).status,503);
  const html = await (await get(planos,plans,env,'buyer')).text();
  assert.match(html,/Contratar Semanal · Mercado Pago/);
  assert.doesNotMatch(html,/Contratar Mensal · Mercado Pago/);
  assert.match(html,/Teste privado com cobrança real/);
  assert.doesNotMatch(await (await get(planos,plans,env,'other')).text(),/Contratar Semanal/);
  db.exec('UPDATE studio_mp_merchant_pilot SET expires_at=0');
  assert.equal((await form('/checkout',env,{plan:'weekly'})).status,503);
  assert.doesNotMatch(await (await get(planos,plans,env,'buyer')).text(),/Contratar Semanal/);
});

test('pedido antigo isolado, botão privado e retorno do checkout com confirmação pela API', async t => {
  const {db,env,remote}=fixture(t);
  db.exec(`
    UPDATE studio_mp_merchant_config SET settlement_enabled=1;
    INSERT INTO studio_mp_pilot VALUES(1,'buyer',unixepoch('now')-1,0,CURRENT_TIMESTAMP);
    INSERT INTO studio_mp_checkout_intents(reference,user_id,plan,expected_amount_cents,seller_id,
      application_id,provider_order_id,created_at,expires_at,status)
    VALUES('legacy','buyer','weekly',1490,'old-seller','old-app','ORDOLD1234567',
      unixepoch('now')-60,unixepoch('now')+3600,'created');
  `);
  db.prepare("INSERT INTO studio_mp_merchant_pilot VALUES(?,'buyer','weekly',unixepoch('now')+3600,1)").run(application);
  const page=await (await get(planos,plans,env,'buyer')).text();
  const csrf=page.match(/name="csrf" value="([a-f0-9]{64})"/)[1];
  assert.match(page,/Contratar Semanal · Mercado Pago/);
  const orderId='ORDNEW123456789';
  let order;
  let created=0;
  remote.set('/v1/orders',opts=>{
    created++;
    order={id:orderId,external_reference:JSON.parse(opts.body).external_reference,user_id:seller,
      integration_data:{application_id:application},currency:'BRL',total_amount:'14.90',status:'created'};
    remote.set('/v1/orders/'+orderId,order);
    return Response.json({id:orderId},{status:201});
  });
  const checkout=await form('/checkout',env,{plan:'weekly',csrf});
  assert.equal(checkout.status,303);
  assert.equal(checkout.headers.get('location'),'https://www.mercadopago.com.br/checkout/v1/redirect?order_id='+orderId);
  const callback=mp+'/retorno?status=approved&payment_id=123';
  await get(mercadoPago,callback,env,'buyer');
  assert.equal(await access(env,'buyer'),false);
  order.status='processing';
  const waiting=await form('/checkout',env,{plan:'weekly',csrf});
  assert.equal(waiting.headers.get('location'),host+plans+'?retorno=mp_pagamento');
  assert.equal(created,1);
  Object.assign(order,{status:'processed',status_detail:'accredited',total_paid_amount:'14.90',
    last_updated_date:iso(current),transactions:{payments:[{id:'PAY12345',status:'processed',
      status_detail:'accredited',amount:'14.90',paid_amount:'14.90'}]}});
  await get(mercadoPago,callback,env,'other');
  assert.equal(await access(env,'buyer'),false);
  order.user_id='old-seller';
  await get(mercadoPago,callback,env,'buyer');
  assert.equal(await access(env,'buyer'),false);
  order.user_id=seller;
  await get(mercadoPago,callback,env,'buyer');
  assert.equal(await access(env,'buyer'),true);
  const account=await (await get(api,'/estudio-3d/conta/',env,'buyer')).text();
  assert.match(account,/Mercado Pago · Semanal · Acesso até/);
  assert.match(account,/Gerenciar plano/);
  await notice(env,'order',orderId,{live_mode:true});
  assert.equal(db.prepare('SELECT count(*) AS n FROM studio_mp_paid_periods').get().n,1);
  assert.equal(db.prepare("SELECT status FROM studio_mp_checkout_intents WHERE reference='legacy'").get().status,'created');
  assert.equal(db.prepare('SELECT enabled FROM studio_mp_pilot').get().enabled,0);
  assert.equal(db.prepare('SELECT checkout_enabled FROM studio_mp_merchant_config').get().checkout_enabled,0);
});

test('passe semanal exige confirmação oficial, é idempotente e perde acesso após reembolso', async t => {
  const {db,env,remote,enable}=fixture(t);enable();
  const id='ORD10000000000000';
  let order;
  remote.set('/v1/orders',opts=>{
    const payload=JSON.parse(opts.body);
    assert.equal(payload.total_amount,'14.90');
    assert.equal(payload.auto_recurring,undefined);
    order={id,external_reference:payload.external_reference,user_id:seller,currency:'BRL',
      integration_data:{application_id:application},total_amount:'14.90',status:'action_required'};
    remote.set('/v1/orders/'+id,order);
    return Response.json(order,{status:201});
  });
  assert.equal((await form('/checkout',env,{plan:'weekly'})).status,303);
  assert.equal((await form('/checkout',env,{plan:'weekly'})).status,303);
  assert.equal(db.prepare('SELECT count(*) AS n FROM studio_mp_checkout_intents').get().n,1);
  assert.equal((await notice(env,'order',id,{live_mode:true,approved:true},false)).status,401);
  assert.equal((await notice(env,'order',id,{live_mode:true,approved:true})).status,200);
  assert.equal(await access(env,'buyer'),false);
  Object.assign(order,{status:'processed',status_detail:'accredited',total_paid_amount:'14.90',
    last_updated_date:iso(current),transactions:{payments:[{id:'PAYPRODUCTION',status:'processed',
      status_detail:'accredited',amount:'14.90',paid_amount:'14.90'}]}});
  assert.equal((await notice(env,'order',id,{live_mode:false})).status,200);
  assert.equal(await access(env,'buyer'),false);
  for(let i=0;i<2;i++)assert.equal((await notice(env,'order',id,{live_mode:true})).status,200);
  const period=db.prepare('SELECT * FROM studio_mp_paid_periods').get();
  assert.equal(period.ends_at-period.starts_at,7*86400);
  assert.equal(db.prepare('SELECT count(*) AS n FROM studio_mp_paid_periods').get().n,1);
  assert.equal(await access(env,'buyer'),true);
  assert.equal(await access(env,'other'),false);
  const paidExport=await exportFile(env,'buyer');
  assert.equal(paidExport.status,200);
  assert.equal(paidExport.headers.get('content-type'),'model/3mf');
  const reportPath='/estudio-3d/central/relatorios/';
  assert.equal((await get(central,reportPath,env,'buyer')).status,403);
  db.exec("INSERT INTO studio_admins(user_id) VALUES('lifetime')");
  const report=await get(central,reportPath,env,'lifetime');
  assert.equal(report.status,200);
  const html=await report.text();
  assert.match(html,/Visitantes únicos/);
  const receipts=()=>db.prepare("SELECT * FROM studio_metrics_totals WHERE period='today'").get();
  assert.equal(receipts().sales,1);
  assert.equal(receipts().revenue_cents,1490);
  db.exec("SAVEPOINT pix; UPDATE studio_mp_checkout_intents SET created_at=1797619963; UPDATE studio_mp_paid_periods SET starts_at=1797620128,ends_at=1798224928");
  assert.equal(receipts().sales,0);
  assert.equal(db.prepare('SELECT count(*) n FROM studio_report_orders').get().n,0);
  db.exec("ROLLBACK TO pix; RELEASE pix");
  for(const key of ['Passes semanais ativos','Checkouts pagos','3MF']){
    assert.ok(html.includes('<small>'+key+'</small><strong>1</strong>'),key);
  }
  order.status='refunded';
  assert.equal((await notice(env,'order',id,{live_mode:true})).status,200);
  assert.equal(receipts().sales,0);
  assert.equal(receipts().revenue_cents,0);
  assert.equal(await access(env,'buyer'),false);
  order.status='processed';
  assert.equal((await notice(env,'order',id,{live_mode:true})).status,200);
  assert.equal(await access(env,'buyer'),false);
  assert.equal((await exportFile(env,'buyer')).status,403);
  assert.equal(await access(env,'lifetime'),true);
});

for (const [plan,amount,months] of [['monthly',39.90,1],['annual',399,12]]) {
  test(plan+' concede acesso na cobrança, renova por ciclo e mantém o período pago ao cancelar',async t=>{
    const {db,env,remote,enable}=fixture(t);enable();
    const id='sub_fixture_'+plan;
    let subscription;
    remote.set('/preapproval',opts=>{
      const payload=JSON.parse(opts.body);
      assert.equal(payload.auto_recurring.transaction_amount,amount);
      assert.equal(payload.auto_recurring.frequency,months);
      subscription={id,application_id:application,collector_id:seller,external_reference:payload.external_reference,
        auto_recurring:payload.auto_recurring,status:'pending',payer_id:90001,
        init_point:'https://www.mercadopago.com/subscriptions/checkout?preapproval_id='+id};
      remote.set('/preapproval/'+id,request=>{
        if(request.method==='PUT')subscription.status='cancelled';
        return Response.json(subscription);
      });
      return Response.json(subscription,{status:201});
    });
    assert.equal((await form('/checkout',env,{plan})).status,303);
    subscription.status='authorized';
    assert.equal((await notice(env,'subscription_preapproval',id)).status,200);
    assert.equal(await access(env,'buyer'),false);
    const first=addMonthsClamped(current-86400,-months), second=addMonthsClamped(first,months);
    db.prepare('UPDATE studio_mp_checkout_intents SET created_at=?').run(first-60);
    for(const [i,debit] of [first,second].entries()){
      const invoiceId=String(i+200),paymentId=i+450;
      subscription.next_payment_date=iso(addMonthsClamped(debit,months));
      remote.set('/authorized_payments/'+invoiceId,{id:Number(invoiceId),preapproval_id:id,
        debit_date:iso(debit),currency_id:'BRL',transaction_amount:amount,status:'processed',
        payment:{id:paymentId,status:'approved'}});
      const tx={id:paymentId,payer:{id:90001},collector_id:seller,transaction_amount:amount,currency_id:'BRL',
        live_mode:false,status:'approved',status_detail:'accredited',date_approved:iso(debit),date_last_updated:iso(debit)};
      remote.set('/v1/payments/'+paymentId,tx);
      assert.equal((await notice(env,'subscription_authorized_payment',invoiceId)).status,200);
      assert.equal(db.prepare('SELECT count(*) AS n FROM studio_mp_paid_periods').get().n,i);
      tx.live_mode=true;
      assert.equal((await notice(env,'subscription_authorized_payment',invoiceId)).status,200);
      assert.equal(db.prepare('SELECT count(*) AS n FROM studio_mp_paid_periods').get().n,i+1);
    }
    const summary=db.prepare("SELECT * FROM studio_metrics_plans WHERE period='today' AND plan=?").get(plan);
    assert.equal(summary.sales,1);
    assert.equal(summary.renewals,1);
    assert.equal(summary.revenue_cents,Math.round(200*amount));
    const end=(await get(api,studioApi+'/session',env,'buyer'));
    assert.equal((await end.json()).account.plan,'studio');
    assert.equal((await form('/cancelar',env,{subscription:id},'other','cancel')).status,404);
    assert.equal((await form('/cancelar',env,{subscription:id},'buyer','cancel')).status,303);
    assert.equal((await notice(env,'subscription_preapproval',id)).status,200);
    assert.equal(await access(env,'buyer'),true);
    const sub=db.prepare('SELECT provider_status,cancel_at_period_end,current_period_end FROM studio_mp_subscriptions').get();
    assert.equal(sub.provider_status,'cancelled');
    assert.equal(sub.cancel_at_period_end,1);
    assert.equal(sub.current_period_end,subscription.next_payment_date);
    db.exec("UPDATE studio_mp_paid_periods SET starts_at=unixepoch('now')-2, ends_at=unixepoch('now')-1");
    assert.equal(await access(env,'buyer'),false);
  });
}

test('cancelamento no provedor antes da primeira cobrança encerra a pendência sem conceder acesso',async t=>{
  const {db,env,remote,enable}=fixture(t);enable();
  const id='sub_abandonada';
  let subscription;
  remote.set('/preapproval',opts=>{
    const p=JSON.parse(opts.body);
    subscription={id,application_id:application,collector_id:seller,external_reference:p.external_reference,
      auto_recurring:p.auto_recurring,status:'pending',
      init_point:'https://www.mercadopago.com/subscriptions/checkout?preapproval_id='+id};
    remote.set('/preapproval/'+id,subscription);
    return Response.json(subscription,{status:201});
  });
  assert.equal((await form('/checkout',env,{plan:'monthly'})).status,303);
  // The local deadline and an unconfirmed notification cannot close the provider checkout.
  db.exec("UPDATE studio_mp_checkout_intents SET created_at=unixepoch('now')-86401,expires_at=unixepoch('now')-1");
  const page=async()=>await (await get(planos,plans,env,'buyer')).text();
  await notice(env,'subscription_preapproval',id,{status:'cancelled'});
  assert.doesNotMatch(await page(),/Contratar Semanal/);
  subscription.status='cancelled';
  for(let i=0;i<2;i++)assert.equal((await notice(env,'subscription_preapproval',id)).status,200);
  assert.equal(await access(env,'buyer'),false);
  assert.equal(db.prepare("SELECT count(*) AS n FROM studio_mp_payments").get().n,0);
  assert.equal(db.prepare("SELECT count(*) AS n FROM studio_mp_checkout_intents WHERE status IN ('pending','created','review')").get().n,0);
  assert.match(await page(),/Contratar Semanal · Mercado Pago/);
});

test('3MF exige sessão válida e origem autorizada; gera pacote com todos os objetos',async t=>{
  const {env,db}=fixture(t);
  assert.equal((await exportFile(env)).status,401);
  assert.equal((await exportFile(env,'other')).status,403);
  assert.equal((await exportFile(env,'lifetime','https://example.org')).status,403);
  assert.equal(db.prepare('SELECT COUNT(*) AS n FROM studio_3mf_deliveries').get().n,0);
  const response=await exportFile(env,'lifetime');
  assert.equal(response.status,200);
  assert.equal(db.prepare('SELECT total FROM studio_3mf_deliveries').get().total,1);
  assert.equal(response.headers.get('cache-control'),'private, no-store');
  assert.match(response.headers.get('content-disposition'), /projeto\.3mf/);
  const body=Buffer.from(await response.arrayBuffer());
  const files=new Map();
  for(let offset=0;body.readUInt32LE(offset)===0x04034b50;){
    const size=body.readUInt32LE(offset+18),nameLength=body.readUInt16LE(offset+26);
    const start=offset+30+nameLength;
    files.set(body.toString('utf8',offset+30,start),body.toString('utf8',start,start+size));
    offset=start+size;
  }
  assert.deepEqual([...files.keys()],['[Content_Types].xml','_rels/.rels','3D/3dmodel.model']);
  const model=files.get('3D/3dmodel.model');
  assert.match(model,/<model unit="millimeter"/);
  assert.equal((model.match(/<object id=/g)||[]).length,2);
  assert.equal((model.match(/<triangle /g)||[]).length,8);
  assert.ok(model.includes('<item objectid="1" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>'));
  assert.ok(model.includes('<item objectid="2" transform="1 0 0 0 1 0 0 0 1 22 0 0"/>'));
  db.exec("UPDATE studio_sessions SET expires_at=0 WHERE user_id='lifetime'");
  assert.equal((await exportFile(env,'lifetime')).status,401);
});

test('3MF Studio marca apenas os moldes em PETG e recusa PLA no conjunto',async t=>{
 const {env}=fixture(t);
 const send=(material,single=false)=>exportFile(env,'lifetime',host,undefined,single,material);
 assert.equal((await exportFile(env,'buyer',host,undefined,false,'PETG')).status,403);
 assert.equal((await send('PLA')).status,400);
 assert.equal((await send('PETG',true)).status,400);
 const response=await send('PETG');
 assert.equal(response.status,200);
 const data=Buffer.from(await response.arrayBuffer()).toString('utf8');
 assert.ok(data.includes('<base name="PETG"'));
 assert.ok(data.includes('name="Placa plana"><mesh>'));
 for(const label of ['Macho','Fêmea'])assert.ok(data.includes('name="'+label+' - PETG mínimo" pid="9" pindex="0"'));
 assert.equal((data.match(/ pindex="0"/g)||[]).length,2);
 const kit=(material,count=7)=>exportFile(env,'lifetime',host,undefined,false,material,count);
 assert.equal((await kit('PLA')).status,400);
 assert.equal((await kit('PETG',6)).status,400);
 assert.equal((await exportFile(env,'buyer',host,undefined,false,'PETG',7)).status,403);
 const full=await kit('PETG');
 assert.equal(full.status,200);
 const xml=Buffer.from(await full.arrayBuffer()).toString('utf8');
 for(const label of ['Macho do enfeite','Fêmea vazada'])assert.ok(xml.includes('name="'+label+' - PETG mínimo" pid="9" pindex="0"'));
 for(const label of ['Frente','Verso espelhado','Presilha 1','Presilha 2','Presilha 3'])assert.ok(xml.includes('name="'+label+'"><mesh>'));
 assert.equal((xml.match(/ pindex="0"/g)||[]).length,2);
});

test('Tela em 3MF só na frente e no verso do Duplo 3D, com ou sem os moldes',async t=>{
 const {env}=fixture(t);
 const send=(n,material,profile='gyroid25',user='lifetime')=>exportFile(env,user,host,undefined,false,material,n,profile);
 for(const n of [5,7])for(const density of [10,25,37,50]){
  const material=n===7?'PETG':undefined;
  assert.equal((await send(n,material,'gyroid'+density,'buyer')).status,403);
  const response=await send(n,material,'gyroid'+density);
  assert.equal(response.status,200);
  const xml=Buffer.from(await response.arrayBuffer()).toString('utf8');
  for(const file of ['model_settings.config','Slic3r_PE_model.config'])assert.ok(xml.includes('Metadata/'+file));
  const profiles=xml.match(/<config>.*?<\/config>/g);
  assert.equal(profiles.length,2);
  for(const block of profiles){
   const configs=block.match(/<object .*?<\/object>/g);
   assert.equal(configs.length,n);
   for(const [j,config] of configs.entries()){
    if(j>1){assert.doesNotMatch(config,/gyroid|fill_density|shell_layers|solid_layers/);continue}
    assert.ok(config.includes(j?'Verso espelhado':'Frente'));
    assert.match(config,/fill_pattern" value="gyroid"/);
    assert.ok(config.includes('fill_density" value="'+density+'%"'));
    assert.match(config,/(wall_loops|perimeters)" value="2"/);
    for(const face of ['top','bottom']){
     assert.match(config,new RegExp(face+'_(shell|solid)_layers" value="0"'));
     assert.match(config,new RegExp(face+'_(shell|solid_min)_thickness" value="0"'));
    }
   }
  }
  assert.equal((xml.match(/ pindex="0"/g)||[]).length,n===7?2:0);
  assert.doesNotMatch(xml,/project_settings.config|machine_start_gcode/);
 }
 assert.equal((await send(7)).status,400);
 assert.equal((await send(3,'PETG')).status,400);
 for(const invalid of ['custom','gyroid','gyroid9','gyroid09','gyroid51','gyroid100','gyroid25.5','gyroid25%', 'gyroid25\n',null,25,['gyroid25']]){
  assert.equal((await send(7,'PETG',invalid)).status,400);
 }
 assert.equal((await send(7,'PLA')).status,400);
 const solid=await exportFile(env,'lifetime',host,undefined,false,'PETG',7);
 assert.doesNotMatch(Buffer.from(await solid.arrayBuffer()).toString('utf8'),/gyroid|model_settings.config|Slic3r_PE_model.config/);
});

test('a placa da etiqueta em uma peça aceita a faixa de altura ampliada no 3MF',async t=>{
  const {env}=fixture(t);
  const send=(split,single=true)=>exportFile(env,'lifetime',host,{plate:'#be2252',relief:'#ffdd11',split},single);
  for(const height of [6.4,10.6,30.4])assert.equal((await send(height)).status,200);
  for(const height of [6.2,30.5])assert.equal((await send(height)).status,400);
  assert.equal((await send(30.4,false)).status,400);
});

test('3MF preserva os materiais da miniatura e rejeita cores e alturas inválidas',async t=>{
  const {env}=fixture(t);
  const inks={plate:'#f8e5bf',relief:'#8424bf',base:'#ed2b59',split:3};
  const send=(patch={})=>exportFile(env,'lifetime',host,{...inks,...patch});
  for(const invalid of [{base:null},{plate:'red'},{relief:'#123456"'},{plate:['#aa2233']},{split:0},{split:'4'}]){
    assert.equal((await send(invalid)).status,400);
  }
  const response=await send();
  assert.equal(response.status,200);
  const data=Buffer.from(await response.arrayBuffer()).toString('utf8');
  for(const color of [inks.plate,inks.relief,inks.base])assert.ok(data.includes('displaycolor="'+color.toUpperCase()+'"'));
  assert.ok(data.includes('<object id="1" type="model" pid="9" pindex="0">'));
  assert.ok(data.includes('<object id="2" type="model" pid="9" pindex="2">'));
  assert.equal(data.split('pid="9" p1="1"').length-1,3);
});

test('Resend recebe mensagem de teste apenas de administrador e falhas são reportadas',async t=>{
  const {env,db}=fixture(t);
  db.exec("INSERT INTO studio_admins(user_id) VALUES('lifetime')");
  env.STUDIO_EMAIL_PROVIDER='resend';
  env.RESEND_API_KEY='resend-local-fixture';
  const send=t.mock.method(globalThis,'fetch',async (url,options)=>{
    assert.equal(url,'https://api.resend.com/emails');
    assert.equal(options.headers.authorization,'Bearer resend-local-fixture');
    assert.match(options.headers['idempotency-key'],/^afstudio-[a-f0-9]+$/);
    const mail=JSON.parse(options.body);
    assert.deepEqual(mail.to,['lifetime@example.org']);
    assert.match(mail.subject,/Teste de e-mail/);
    return Response.json({id:'fixture'});
  });
  const post=user=>api.fetch(new Request(host+studioApi+'/admin/mail-test',{
    method:'POST', headers:{origin:host,...cookieHeaders(user)},body:new URLSearchParams({csrf:'f'.repeat(64)})
  }),env);
  assert.equal((await post('buyer')).status,403);
  assert.equal(send.mock.callCount(),0);
  assert.match(await (await post('lifetime')).text(),/Solicitação de envio aceita/);
  assert.equal(send.mock.callCount(),1);
  send.mock.mockImplementation(async ()=>Response.json({}, {status:503}));
  const failed=await post('lifetime');
  assert.equal(failed.status,503);
  assert.match(await failed.text(),/Falha no teste/);
});

test('a aba dinâmica do editor e as chamadas diretas usam a página oficial de planos',async()=>{
  const {connectPlanButtons}=await import('../editor.mjs');
  const source='function xt(F){hp()!==F&&window.history.pushState({},"",pp(F)),e(F)};'+
    'const link={href:pp(F),onClick:Tt=>{Tt.preventDefault(),xt(F)}};';
  const transformed=connectPlanButtons(source);
  assert.ok(transformed.includes('href:F==="/planos"?'+JSON.stringify(plans)));
  assert.ok(transformed.includes('onClick:F==="/planos"?void 0:'));
  assert.ok(transformed.includes('if(F==="/planos")return window.location.assign('+JSON.stringify(plans)+')'));
  assert.ok(transformed.includes('window.history.pushState({},"",pp(F))'));
});

test('menu do site, contexto do plano e contratação separada em cada conta',async t=>{
  const {env,enable}=fixture(t);enable();
  env.PUBLIC_REGISTRATION_ENABLED='true';
  const guest=await (await get(planos,plans,env)).text();
  const account='/estudio-3d/conta/';
  for(const [key,label] of [['weekly','Semanal'],['monthly','Mensal'],['annual','Anual']]){
    const query='?plano='+key;
    assert.ok(guest.includes('href="'+account+query+'">Entrar para contratar '+label));
    const login=await (await get(api,account+query,env)).text();
    assert.ok(login.includes('Plano '+label));
    for(const end of ['login','request','code'])assert.ok(login.includes('action="'+studioApi+'/auth/'+end+query+'"'));
    assert.ok(login.includes('href="'+account+'cadastro/'+query+'"'));
    const signedIn=await get(api,account+query,env,'buyer');
    assert.equal(signedIn.headers.get('location'),host+plans+query+'#'+key);
    const selection=await (await get(planos,plans+query,env,'buyer')).text();
    assert.ok(selection.includes('id="'+key+'" class="card selected"'));
    assert.ok(selection.includes('Contratar '+label+' · Mercado Pago'));
    const lifetime=await (await get(planos,plans+query,env,'lifetime')).text();
    assert.doesNotMatch(lifetime,/action="[^"]*checkout|card selected/);
  }
  const accountHtml=await (await get(api,account+'?plano=https%3A%2F%2Fexample.org',env)).text();
  const help=await (await get(central,'/estudio-3d/central/ajuda/',env)).text();
  assert.doesNotMatch(accountHtml,/example.org|Assinaturas indisponíveis|em homologação/);
  for(const html of [guest,accountHtml,help]){
    assert.ok(html.includes('href="/estudio-3d/" aria-current="location"'));
    assert.match(html,/aria-current="page"/);
    assert.match(html,/Crie com a gente/);
    assert.ok(html.includes('href="/arquivos-digitais/"'));
    assert.ok(html.indexOf('href="/#servicos"')<html.indexOf('href="/estudio-3d/"'));
    assert.ok(html.indexOf('href="/estudio-3d/"')<html.indexOf('href="/#quem-somos"'));
  }
});

test('cadastro, confirmação e login voltam à escolha sem criar pedido nem cobrança', async t=>{
  const {db,env,enable}=fixture(t);enable();
  let mail;
  env.PUBLIC_REGISTRATION_ENABLED='true';
  env.STUDIO_PASSWORD_PEPPER='1'.repeat(64);
  env.STUDIO_MAIL={async send(message){mail=message}};
  const visitor=crypto.randomUUID(),jobs=[];
  await event(env,visitor,'open');
  const email='checkout@example.org',password='local-fixture-1234';
  async function submit(html,endpoint,fields){
    const action=html.match(new RegExp('action="('+studioApi+'/auth/'+endpoint+'[^"]*)"'))?.[1];
    const csrf=html.match(/name="csrf" value="([a-f0-9]+)"/)?.[1];
    assert.ok(action&&csrf);
    return api.fetch(new Request(host+action,{method:'POST',headers:{...webHeaders(visitor),cookie:webHeaders(visitor).cookie+'; __Host-afstudio_csrf='+csrf},body:new URLSearchParams({...fields,csrf})}),env,{waitUntil:j=>jobs.push(j)});
  }
  const signup=await (await get(api,'/estudio-3d/conta/cadastro/?plano=annual',env)).text();
  const registration=await submit(signup,'register',{email,display_name:'Comprador teste',password,password_confirmation:password});
  assert.equal(registration.status,200);
  await Promise.all(jobs);
  const counts=()=>db.prepare("SELECT signups,verified FROM studio_metrics_sources WHERE period='today' AND source='facebook'").get();
  assert.equal(counts().signups,1);
  assert.equal(counts().verified,0);
  const link=new URL(mail.text.match(/https:\/\/\S+/)[0]);
  assert.equal(link.searchParams.get('plano'),'annual');
  const confirm=await (await get(api,link.pathname+link.search,env)).text();
  const activated=await submit(confirm,'verify',{token:link.searchParams.get('token')});
  assert.equal(activated.headers.get('location'),host+plans+'?plano=annual#annual');
  assert.equal(counts().verified,1);
  const login=await (await get(api,'/estudio-3d/conta/?plano=weekly',env)).text();
  const signedIn=await submit(login,'login',{email,password});
  assert.equal(signedIn.headers.get('location'),host+plans+'?plano=weekly#weekly');
  const codeLogin=await (await get(api,'/estudio-3d/conta/?plano=monthly',env)).text();
  const challenge=await (await submit(codeLogin,'request',{email})).text();
  const code=mail.text.match(/\b[0-9]{8}\b/)?.[0];
  assert.ok(code);
  const verified=await submit(challenge,'code',{email,code});
  assert.equal(verified.headers.get('location'),host+plans+'?plano=monthly#monthly');
  assert.equal(db.prepare('SELECT COUNT(*) n FROM studio_mp_checkout_intents').get().n,0);
});

function projectSetup(t,generator='cortador-carimbo'){
 const f=fixture(t);
 f.enable();
 const project={id:crypto.randomUUID(),generator,paths:[[[0,0],[1,1],[0,1]]],example:false};
 const fields={plan:'project',project_id:project.id,artwork_hash:sha(JSON.stringify([project.generator,project.paths,false]))};
 const order={id:'ORDPROJECT12345',status:'created',user_id:seller,currency:'BRL',total_amount:'9.90',integration_data:{application_id:application}};
 const payment={id:'PAYPROJ123456',status:'processed',status_detail:'accredited',amount:'9.90',paid_amount:'9.90'};
 const calls=[];
 f.remote.set('/v1/orders',opts=>{
  const data=JSON.parse(opts.body);
  calls.push(data);
  order.external_reference=data.external_reference;
  f.remote.set('/v1/orders/'+order.id,order);
  return Response.json({id:order.id},{status:201});
 });
 const approve=()=>Object.assign(order,{status:'processed',status_detail:'accredited',total_paid_amount:'9.90',
   last_updated_date:iso(current),transactions:{payments:[payment]}});
 return {...f,order,payment,fields,project,calls,approve,
  open:()=>f.db.exec('UPDATE studio_mp_project_config SET checkout_enabled=1'),
  notify:()=>notice(f.env,'order',order.id,{live_mode:true}),
  grant:()=>f.db.prepare('SELECT * FROM studio_mp_project_access').get()};
}

test('avulso só com projeto, sem recorrência, sem cobrança duplicada nem liberação pelo retorno',async t=>{
 const {env,open,fields,calls,order,approve,grant}=projectSetup(t);
 const start=(data=fields,user)=>form('/checkout',env,data,user);
 assert.equal((await start()).status,503);
 open();
 const guest=await (await get(planos,plans,env)).text();
 assert.ok(guest.includes('R$ 9,90')&&guest.includes('?plano=project'));
 assert.match(await (await get(api,'/estudio-3d/conta/?plano=project',env)).text(),/Projeto avulso/);
 assert.equal((await start({plan:'project'})).status,400);
 assert.equal((await start({...fields,artwork_hash:'x'})).status,400);
 assert.equal((await start({...fields,csrf:'x'})).status,403);
 assert.equal((await start(fields,'lifetime')).status,409);
 assert.equal(calls.length,0);
 const response=await start({...fields,amount:'0.01'});
 assert.equal(response.status,303);
 assert.ok(response.headers.get('location').endsWith('?order_id='+order.id));
 assert.equal(calls[0].total_amount,'9.90');
 assert.equal(calls[0].auto_recurring,undefined);
 assert.equal(calls[0].items[0].unit_price,'9.90');
 assert.equal((await start()).headers.get('location'),response.headers.get('location'));
 assert.match(await (await get(planos,plans,env,'buyer')).text(),/Continuar pagamento/);
 await start({plan:'weekly'});
 assert.equal(calls.length,1);
 await get(mercadoPago,mp+'/retorno?status=approved',env,'buyer');
 assert.ok(!grant());
 approve();
 await get(mercadoPago,mp+'/retorno',env,'other');
 assert.ok(!grant());
 await get(mercadoPago,mp+'/retorno',env,'buyer');
 assert.equal(grant().ends_at,current+86400);
 assert.equal((await start()).status,409);
 assert.equal(calls.length,1);
});

test('avulso exige pagamento válido, respeita conta, arte, prazo e estorno',async t=>{
 const {db,env,open,fields,order,approve,grant,notify,payment,project}=projectSetup(t);
 open();
 await form('/checkout',env,fields);
 approve();
 await notice(env,'order',order.id,{live_mode:false});
 assert.ok(!grant());
 for(const [key,value] of [['user_id','2333'],['currency','USD'],['total_amount','14.90'],['total_paid_amount','0.01'],['live_mode',false]]){
  const saved=order[key];order[key]=value;
  await notify();assert.ok(!grant());order[key]=saved;
 }
 payment.paid_amount='1.30';
 await notify();assert.ok(!grant());
 payment.paid_amount='9.90';
 await notify();
 assert.equal(grant().user_id,'buyer');
 order.last_updated_date=iso(current+10);
 await notify();
 assert.equal(grant().ends_at,current+86400);
 assert.equal(await access(env,'buyer'),false);
 assert.equal(await access(env,'lifetime'),true);
 assert.equal((await exportFile(env,'buyer')).status,403);
 const exportProject=(art=project,user='buyer',kind='3mf')=>api.fetch(new Request(host+studioApi+'/export/file',{method:'POST',
  headers:{origin:host,'content-type':'application/json',...cookieHeaders(user)},
  body:JSON.stringify({kind,filename:'projeto.'+kind,project:art,parts:[{id:'test',positions:[0,0,0,10,0,0,0,10,0,0,0,10],indices:[0,2,1,0,1,3,1,2,3,2,0,3]}]})}),env);
 assert.equal((await exportProject(project,'other')).status,403);
 assert.equal((await exportProject({...project,id:crypto.randomUUID()})).status,403);
 assert.equal((await exportProject({...project,paths:[[[0,0],[2,1],[1,3]]]})).status,403);
 for(const kind of ['3mf','stl','zip','3mf'])assert.equal((await exportProject(project,'buyer',kind)).status,200);
 assert.match(await (await get(planos,plans,env,'buyer')).text(),/Projeto avulso ativo/);
 assert.match(await (await get(api,'/estudio-3d/conta/',env,'buyer')).text(),/Projeto avulso/);
 db.exec("UPDATE studio_mp_project_orders SET starts_at=unixepoch()-86400,ends_at=unixepoch()");
 assert.equal((await exportProject()).status,403);
 db.exec("UPDATE studio_mp_project_orders SET starts_at=unixepoch()-10,ends_at=unixepoch()+86390");
 payment.status='refunded';
 await notify();
 assert.equal((await exportProject()).status,403);
 payment.status='processed';
 await notify();
 assert.ok(!grant());
 assert.equal(await access(env,'lifetime'),true);
});

function webHeaders(visitor){
 return {origin:host,'user-agent':'Mozilla/5.0 Chrome/127.0',cookie:'__Secure-afstudio_vid='+visitor};
}
function event(env,visitor,kind,fields={},headers={}){
 return central.fetch(new Request(host+'/estudio-3d/central/evento/',{
  method:'POST',headers:{...webHeaders(visitor),...headers},
  body:new URLSearchParams({event:kind,source:'facebook',id:crypto.randomUUID(),...fields})
 }),env);
}

test('origem restrita, cookie de visita, privacidade e filtros de pré-visualização',()=>{
 const req=(params='',headers={})=>new Request(host+'/estudio-3d/'+params,{headers:{'user-agent':'Mozilla/5.0',...headers}});
 for(const [referer,expected] of [['https://l.facebook.com/link','facebook'],['https://instagram.com/','instagram'],['https://www.google.com.br','google'],['https://instagram.com.invalid','other'],[host,'site']]){
  assert.equal(channel(req('',{referer})),expected);
 }
 assert.equal(channel(req('?utm_source=ig&fbclid=opaque')),'instagram');
 assert.equal(channel(req('?fbclid=opaque')),'meta');
 assert.equal(channel(req('?utm_source=untrusted')),'other');
 assert.equal(channel(req()),'direct');
 for(const headers of [{dnt:'1'},{'sec-gpc':'1'},{'sec-purpose':'prefetch'},{'user-agent':'Mozilla/5.0 meta-externalagent'},{'user-agent':'facebookexternalhit/1.1'}]){
  assert.equal(browserRequest(req('',headers)),false);
  assert.equal(identify(req('',headers),new Headers()),false);
 }
 const h=new Headers();
 assert.equal(identify(req(),h),true);
 assert.match(h.get('set-cookie'),/Max-Age=2592000; Path=\/estudio-3d\/; HttpOnly; Secure; SameSite=Lax/);
 const repeat=new Headers();
 identify(req('',{cookie:h.get('set-cookie').split(';')[0]}),repeat);
 assert.equal(repeat.has('set-cookie'),false);
});

test('Telegram usa o link já divulgado e aparece separado no painel, CSV e cadastro',async t=>{
 const {env,db}=fixture(t);
 const url=host+'/estudio-3d/?utm_source=telegram&utm_medium=organic&utm_campaign=estudio3d';
 const visit=new Request(url);
 assert.equal(channel(visit),'telegram');
 assert.equal(channel(new Request(url,{headers:{referer:'https://t.me/alphafest'}})),'telegram');
 for(const referer of ['https://t.me/alphafest','https://telegram.me/alphafest','https://web.telegram.org/a/']){
  assert.equal(channel(new Request(host+'/estudio-3d/',{headers:{referer}})),'telegram');
 }
 assert.equal(channel(new Request(host+'/estudio-3d/',{headers:{referer:'https://t.me.example.org/'}})),'other');
 assert.equal(channel(new Request(host+'/estudio-3d/?utm_source=wa',{headers:{referer:'https://t.me/alphafest'}})),'whatsapp');
 const visitor=crypto.randomUUID();
 // A categoria anterior continua a mesma, inclusive quando o mesmo navegador volta.
 assert.equal((await event(env,visitor,'open',{source:'other'})).status,204);
 assert.equal((await event(env,visitor,'open',{source:channel(visit)})).status,204);
 assert.equal((await event(env,visitor,'open',{source:'direct'})).status,204);
 const jobs=[];
 linkChannel({waitUntil:p=>jobs.push(p)},new Request(url,{headers:webHeaders(visitor)}),env,'signup','buyer');
 await Promise.all(jobs);
 assert.equal(db.prepare("SELECT source FROM studio_metrics_links WHERE kind='signup' AND reference='buyer'").get().source,'telegram');
 const summary=db.prepare("SELECT source,views,signups FROM studio_metrics_sources WHERE period='today' AND source IN ('other','telegram') ORDER BY source").all();
 assert.deepEqual(summary.map(r=>[r.source,r.views,r.signups]),[['other',1,0],['telegram',1,1]]);
 db.exec("INSERT INTO studio_admins(user_id) VALUES('lifetime')");
 const path='/estudio-3d/central/relatorios/';
 const html=await (await get(central,path+'?periodo=today',env,'lifetime')).text();
 assert.match(html,/<td>Telegram<div/);
 assert.match(html,/<td>Outros sites<div/);
 assert.ok(html.includes(url.replaceAll('&','&amp;')));
 const sheet=await (await get(central,path+'resultados.csv?periodo=today',env,'lifetime')).text();
 assert.match(sheet,/Telegram/);
 assert.match(sheet,/Outros sites/);
});

test('visitantes e projetos distintos, sem duplicação por repetição, vendas falsas ou vazamento pelo CSV',async t=>{
 const {env,db}=fixture(t);
 db.exec(metrics);db.exec(internal);
 const a=crypto.randomUUID(),b=crypto.randomUUID(),id=crypto.randomUUID(),project=crypto.randomUUID();
 assert.equal((await event(env,a,'open',{}, {origin:'https://example.org'})).status,403);
 assert.equal((await event(env,a,'open',{source:'<script>'})).status,400);
 assert.equal((await event(env,a,'sale')).status,400);
 assert.equal((await event(env,a,'generated',{project:'invalid'})).status,400);
 await event(env,a,'generated',{project});
 await event(env,a,'open',{}, {dnt:'1'});
 await event(env,b,'open',{}, {'user-agent':'Mozilla/5.0 HeadlessChrome'});
 await event(env,b,'open',{}, {cookie:''});
 assert.equal(db.prepare('SELECT count(*) n FROM studio_traffic_events').get().n,0);
 for(let i=0;i<2;i++){
  await event(env,a,'open',{id});
  await event(env,a,'engaged');
  await event(env,a,'generated',{project});
 }
 await event(env,b,'open',{source:'instagram'});
 await event(env,a,'open');
 const stats=db.prepare("SELECT * FROM studio_metrics_totals WHERE period='today'").get();
 assert.deepEqual([stats.visitors,stats.views,stats.engaged,stats.projects,stats.generations,stats.sales],[2,3,1,1,2,0]);
 const d=db.prepare('SELECT visitor,project_key FROM studio_traffic_events WHERE project_key IS NOT NULL').get();
 assert.notEqual(d.visitor,a);
 assert.notEqual(d.project_key,project);
 const path='/estudio-3d/central/relatorios/';
 db.exec("INSERT INTO studio_admins(user_id) VALUES('lifetime')");
 for(const suffix of ['','resultados.csv']){
  for(const user of [undefined,'buyer'])assert.equal((await get(central,path+suffix,env,user)).status,403);
  const report=await get(central,path+suffix+'?periodo=today',env,'lifetime');
  assert.equal(report.status,200);
  assert.match(report.headers.get('cache-control'),/private, no-store/);
  const content=await report.text();
  assert.match(content,/Instagram/);
  assert.match(content,/Facebook/);
  for(const term of ['buyer@example.org',a,d.visitor,d.project_key])assert.ok(!content.includes(term));
 }
 db.exec("UPDATE studio_traffic_events SET at_s=unixepoch()-32*86400");
 await cleanMetrics(env.STUDIO_DB);
 assert.equal(db.prepare('SELECT count(*) n FROM studio_traffic_events').get().n,0);
});

test('origem da contratação, aprovação avulsa, reentrega do webhook, reembolso e janela de Brasília',async t=>{
 const {db,env,fields,approve,notify,open,payment}=projectSetup(t);
 open();
 const visitor=crypto.randomUUID(),jobs=[];
 await event(env,visitor,'open',{source:'google'});
 await event(env,visitor,'open',{source:'direct'});
 const csrf=sha('afstudio-mp-v1:checkout:'+tokens.buyer);
 const response=await mercadoPago.fetch(new Request(host+mp+'/checkout',{method:'POST',
  headers:{...webHeaders(visitor),cookie:webHeaders(visitor).cookie+'; '+cookie('buyer')},
  body:new URLSearchParams({csrf,...fields})}),env,{waitUntil:p=>jobs.push(p)});
 await Promise.all(jobs);
 assert.equal(response.status,303);
 const counts=()=>db.prepare("SELECT * FROM studio_metrics_sources WHERE period='today' AND source='google'").get();
 assert.deepEqual([counts().attempts,counts().converted,counts().sales],[1,0,0]);
 approve();
 await notify();await notify();
 assert.deepEqual([counts().attempts,counts().converted,counts().sales,counts().revenue_cents],[1,1,1,990]);
 const w=db.prepare("SELECT * FROM studio_metrics_totals WHERE period='daily'").get();
 assert.equal(w.end_s-w.start_s,86400);
 assert.equal(new Date(w.end_s*1000).getUTCHours(),20);
 db.exec('SAVEPOINT daily');
 db.prepare('UPDATE studio_mp_project_orders SET created_at=?,verified_at=?').run(w.start_s,w.end_s);
 const closing=()=>db.prepare("SELECT * FROM studio_metrics_totals WHERE period='daily'").get();
 assert.deepEqual([closing().attempts,closing().sales,closing().converted],[1,0,0]);
 db.exec('UPDATE studio_mp_project_orders SET verified_at=verified_at-1');
 assert.deepEqual([closing().sales,closing().converted],[1,1]);
 db.exec('ROLLBACK TO daily; RELEASE daily');
 payment.status='refunded';
 await notify();
 assert.deepEqual([counts().attempts,counts().converted,counts().revenue_cents],[1,0,0]);
});

const generators=[ejector,silicone,miniature,pencil,keychain,thermo];
for(const tool of generators)test(tool.title+' mantém a autorização do avulso restrita ao gerador, arte e projeto contratados',async t=>{
 const {open,fields,project,env,approve,notify,db}=projectSetup(t,tool.id);
 open();
 const send=async (generator=tool.id,id=project.id,moldMaterial=undefined)=>api.fetch(new Request(host+studioApi+'/export/file',{
  method:'POST',headers:{origin:host,'content-type':'application/json',...cookieHeaders('buyer')},
  body:JSON.stringify({kind:'3mf',filename:tool.id+'.3mf',moldMaterial,project:{...project,generator,id},
   parts:tool.parts.map(({id})=>({id,positions:[0,0,0,10,0,0,0,10,0,0,0,10],indices:[0,2,1,0,1,3,1,2,3,2,0,3]}))})
 }),env);
 assert.equal((await send()).status,403);
 assert.equal((await form('/checkout',env,fields)).status,303);
 assert.equal((await send()).status,403);
 approve();await notify();
 const result=await send();
 assert.equal(result.status,200);
 assert.equal(result.headers.get('content-type'),'model/3mf');
 if(tool.parts.length===3){
  assert.equal((await send(tool.id,project.id,'PETG')).status,tool===thermo?200:403);
  assert.equal((await send(tool.id,project.id,'PLA')).status,400);
 }
 assert.equal((await send('cortador-carimbo')).status,403);
 for(const other of generators)if(other!==tool)assert.equal((await send(other.id)).status,403);
 assert.equal((await send('outro')).status,403);
 assert.equal((await send(tool.id,crypto.randomUUID())).status,403);
 assert.equal((await send()).status,200);
 db.exec('UPDATE studio_mp_project_orders SET starts_at=unixepoch()-86400,ends_at=unixepoch()');
 assert.equal((await send()).status,403);
 assert.equal(await access(env,'lifetime'),true);
});

test('ejetor usa três peças, exemplo estável e rejeita medidas incompatíveis antes de gerar',()=>{
 const model=flower();
 assert.equal(model.paths.length,9);
 assert.deepEqual(model,flower());
 assert.deepEqual(ejector.parts.map(x=>x.id),['cortador','carimbo','haste']);
 for(const bad of [{fit:1},{size:0},{clearance:.65,inset:.8},{tip:.2},{wallHeight:80},{relief:Infinity}]){
  assert.throws(()=>buildEjector({},{...model,settings:{...ejector.defaults,...bad}}),/ejetor|margem/);
 }
});

test('silicone usa exemplo estável, recusa medidas inválidas e preserva a contagem inteira de cópias',()=>{
 const model=heart();
 assert.deepEqual(model,heart());
 assert.equal(model.paths.length,1);
 assert.equal(silicone.defaults.mode,'caixa');
 assert.equal(silicone.defaults.rows*silicone.defaults.cols,4);
 for(const bad of [{size:0},{wall:0},{base:-1},{back:Infinity},{cols:2.5},{rows:7},
                   {smoothing:NaN},{gap:0},{mode:'outro'},{form:'outra'}]){
  assert.throws(()=>buildSilicone({},{...model,settings:{...silicone.defaults,...bad}}),/ajustes|medidas|inteiros/);
 }
 assert.throws(()=>buildSilicone({},{paths:[],settings:silicone.defaults}),/arte/);
});

test('miniatura recusa medidas e opções inválidas antes da geração',()=>{
 const model=rocket();
 assert.deepEqual(model,rocket());
 assert.deepEqual(miniature.parts.map(x=>x.id),['miniatura','pedestal']);
 for(const bad of [{size:0},{border:Infinity},{plate:-3},{relief:0},{clearance:-1},{foot:'outro'},
  {form:'outra'},{stand:'sim'},{footHeight:0},{autoFoot:false,footWidth:20},{autoFoot:false,footDepth:15}]){
  assert.throws(()=>buildMiniature({},{...model,settings:{...miniature.defaults,...bad}}),/medidas|ajustes|formato/);
 }
 assert.throws(()=>buildMiniature({},{paths:[],settings:miniature.defaults}),/arte/);
});

test('o nome e a fonte definem a arte da etiqueta, o ajuste de encaixe preserva o desenho',()=>{
 const tag=patch=>afNameArt({...pencil.defaults,text:'Ana Júlia',...patch});
 assert.deepEqual(tag(),tag({profile:'hex',style:'outline',border:2,diameter:12,wall:2,clearance:0,relief:.8,size:7}));
 assert.deepEqual(tag(),tag({text:'Ana Ju\u0301lia'}));
 assert.notDeepEqual(tag().paths,tag({font:'Chewy'}).paths);
 assert.notDeepEqual(tag().paths,tag({text:'Ana Luísa'}).paths);
 assert.ok(tag().paths.flat().every(p=>p.every(x=>x>=0&&x<=1)));
 for(const invalid of [{text:' '},{text:'☀'},{text:'A'.repeat(25)},{font:'__proto__'}]){
  assert.ok(tag(invalid).error);
  assert.deepEqual(tag(invalid).paths,[]);
 }
});

test('estilos da etiqueta preservam os acentos, a ordem e os projetos alinhados',()=>{
 const art=patch=>afNameArt({...pencil.defaults,text:'Ana Júlia',...patch});
 assert.deepEqual(art(),art({letterStyle:undefined,intensity:undefined}));
 assert.deepEqual(art(),art({intensity:100}));
 const variants=new Set([JSON.stringify(art().paths)]);
 for(const letterStyle of ['alternate','wave','dance']){
  const model=art({letterStyle});
  variants.add(JSON.stringify(model.paths));
  assert.deepEqual(model,art({letterStyle,text:'Ana Ju\u0301lia',profile:'hex',style:'cloud',diameter:10}));
  assert.notDeepEqual(model.paths,art({letterStyle,intensity:90}).paths);
  assert.ok(model.paths.flat().every(p=>p.every(x=>Number.isFinite(x)&&x>=0&&x<=1)));
 }
 assert.equal(variants.size,4);
 const n=art({text:'A'}).paths.length;
 const letters=art({letterStyle:'alternate',text:'A A A'}).paths;
 const top=i=>Math.min(...letters.slice(i*n,(i+1)*n).flat().map(p=>p[1]));
 assert.equal(letters.length,3*n);
 assert.equal(top(0),top(2));
 assert.ok(top(0)<top(1));
 for(const patch of [{letterStyle:'bad'},{letterStyle:'wave',intensity:0},{letterStyle:'alternate',intensity:Infinity}]){
  assert.ok(art(patch).error);
 }
});

test('o espaçamento altera a distância das letras, preserva acentos e mantém o desenho anterior em zero',()=>{
 for(const letterStyle of ['straight','alternate','wave','dance']){
  const tag=(letterSpacing,text='Í Í Í')=>afNameArt({...pencil.defaults,letterStyle,letterSpacing,text});
  assert.deepEqual(tag(0),tag(undefined));
  assert.deepEqual(tag(24,'I\u0301sis'),tag(24,'Ísis'));
  const ratio=spacing=>{
   const points=tag(spacing).paths.flat(),xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
   return (Math.max(...xs)-Math.min(...xs))/(Math.max(...ys)-Math.min(...ys));
  };
  assert.ok(ratio(-10)<ratio(0)&&ratio(0)<ratio(50));
  for(const value of [-11,51,Infinity,'a'])assert.ok(tag(value).error);
 }
});

test('equipe e conta de validação ficam fora do tráfego público apenas com sessão ativa',async t=>{
 const {env,db}=fixture(t);
 const id=crypto.randomUUID(),project=crypto.randomUUID(),visitor=crypto.randomUUID();
 const headers=user=>({cookie:webHeaders(visitor).cookie+'; '+cookie(user)});
 await event(env,visitor,'open',{id,segment:'admin'},headers('lifetime'));
 db.exec("INSERT INTO studio_admins(user_id) VALUES('lifetime')");
 db.prepare("INSERT INTO studio_mp_checkout_intents(reference,user_id,plan,expected_amount_cents,seller_id,application_id,created_at,expires_at) VALUES('test','buyer','weekly',1490,?,?,1797619963,1797621000)").run(seller,application);
 db.exec("INSERT INTO studio_mp_payments(provider_payment_id,user_id,plan,amount_cents,provider_status,live_mode,verified_at) VALUES('pay','buyer','weekly',1490,'approved',1,CURRENT_TIMESTAMP)");
 db.exec("INSERT INTO studio_mp_paid_periods(provider_payment_id,reference,starts_at,ends_at) VALUES('pay','test',1797620128,1798224928)");
 await event(env,visitor,'open',{id},headers('lifetime'));
 await event(env,visitor,'engaged',{},headers('lifetime'));
 await event(env,visitor,'open',{},headers('lifetime'));
 await event(env,visitor,'open',{},headers('buyer'));
 for(let i=0;i<2;i++)await event(env,visitor,'generated',{project},headers('buyer'));
 await event(env,visitor,'generated',{project},headers('other'));
 db.exec("UPDATE studio_sessions SET expires_at=0 WHERE user_id='lifetime'");
 await event(env,visitor,'open',{},headers('lifetime'));
 const counts=db.prepare("SELECT * FROM studio_metrics_totals WHERE period='today'").get();
 assert.deepEqual([counts.visitors,counts.views,counts.engaged,counts.projects,counts.generations],[1,2,0,1,1]);
 const grouped=db.prepare("SELECT segment,visitors,views,engaged,projects,generations FROM studio_metrics_internal WHERE period='today' ORDER BY segment").all();
 assert.deepEqual(grouped.map(r=>Object.values(r)),[['admin',1,1,1,0,0],['test',1,1,0,1,2]]);
 assert.equal(db.prepare("SELECT count(*) n FROM studio_traffic_events t JOIN studio_internal_events i USING(visitor)").get().n,0);
 db.exec("UPDATE studio_internal_events SET at_s=unixepoch()-32*86400");
 await cleanMetrics(env.STUDIO_DB);
 assert.equal(db.prepare('SELECT count(*) n FROM studio_internal_events').get().n,0);
});

test('prévia pública de termomoldagem e miniaturas preserva rotas anteriores e restringe a exportação',async t=>{
 const {env}=fixture(t);
 env.ASSETS={fetch:async()=>new Response('function wt(){};const qr=W=>W.reduce(()=>1),An={"cortador-carimbo":Fn};')};
 for(const model of ['modelos-estudio-v21.js','modelos-estudio-v20.js','modelos-estudio-v19.js','modelos-estudio-v18.js','modelos-estudio-v17.js','modelos-estudio-v16.js','modelos-estudio-v15.js','modelos-estudio-v14.js','modelos-estudio-v13.js','modelos-estudio-v12.js','modelos-estudio-v11.js','modelos-estudio-v10.js','modelos-estudio-v9.js','modelos-termo-v1.js','modelos-estudio-v8.js']){
  const response=await studioEditor.fetch(new Request(host+'/estudio-3d/'+model),env);
  assert.equal(response.status,200);
  const body=await response.text();
  assert.match(body,/An\.termomoldagem/);
  assert.match(body,/"miniatura-relevo"/);
  assert.match(body,/"chaveiro-nome"/);
  assert.match(body,/"marcador-taca"/);
  assert.match(body,/"placa-colorir"/);
 }
 assert.equal((await exportFile(env,'buyer',host,undefined,false,'PETG')).status,403);
});

test('arte de marcadores guarda os nomes do lote e aceita acentos', async()=>{
 const {glass,glassArt}=await import('../tacas.mjs');
 const {afNameArt}=await import('../lapis.mjs');
 const s={...glass.defaults,text:'Conceição, João\nLívia, D’Ávila'};
 const a=glassArt(s,afNameArt);
 assert.equal(a.error,undefined);
 assert.ok(a.paths.length>10);
 assert.deepEqual(a,glassArt({...s,clipGap:3,plate:3},afNameArt));
 assert.notDeepEqual(a.paths,glassArt({...s,text:'Conceição, João\nLívia, Sofia'},afNameArt).paths);
 assert.ok(glassArt({...s,text:Array(13).fill('Sofia').join(',')},afNameArt).error);
});


test('simplificação inicial da plaquinha é válida no formulário sem alterar o passo dos outros geradores', async()=>{
 const {coloring,coloringStudio}=await import('../colorir.mjs');
 const originalField='b("smoothing","Simplificação",0,.5,.01)';
 // Marcadores da versão do editor atualmente publicada.
 const source=[
  originalField,
  'w.createElement("button",{type:"button",className:S==="peca"',
  'label:(o.id==="termomoldagem"||o.id==="miniatura-relevo")?',
  'help:(o.id==="termomoldagem"||o.id==="miniatura-relevo")?',
  '"Contraste da arte ",w.createElement("output"',
  'w.createElement(mr,{label:"Inverter traço e fundo"'
 ].join('\n');
 const expression=coloringStudio(source).split('\n')[0];
 const field=id=>runInNewContext(expression,{o:{id},b:(key,label,min,max,step)=>({key,label,min,max,step})});
 const plaque=field('placa-colorir');
 assert.equal(plaque.key,'smoothing');
 assert.equal(plaque.min,0);assert.equal(plaque.max,.5);assert.equal(plaque.step,.005);
 assert.equal(coloring.defaults.smoothing,.045);
 assert.equal(Math.round(coloring.defaults.smoothing*1000)%Math.round(plaque.step*1000),0);
 for(const id of ['termomoldagem','miniatura-relevo','cortador-carimbo','marcador-taca','chaveiro-nome']){
  assert.equal(field(id).step,.01);
 }
 assert.throws(()=>coloringStudio(source.replace(originalField,'')),/Versão incompatível/);
});

test('plaquinhas preservam linhas de PNG transparente e detectam fronteiras RGB', async()=>{
 const {coloring,coloringTrace}=await import('../colorir.mjs');
 const w=48,h=48,d=new Uint8ClampedArray(w*h*4);
 for(let y=8;y<40;y++)for(let x=8;x<40;x++){
  const i=(y*w+x)*4;d[i]=x<24?240:20;d[i+1]=x<24?40:115;d[i+2]=x<24?40:200;d[i+3]=255;
 }
 const p={width:w,height:h,data:d},capture=x=>x.data;
 const lines=coloringTrace(p,145,false,'linhas',capture);
 assert.deepEqual([...lines.slice(0,4)],[255,255,255,255]);
 const edge=coloringTrace(p,145,false,'cores',capture);
 const at=(x,y)=>edge[(y*w+x)*4];
 assert.equal(at(12,24),255);
 assert.equal(at(24,24),0);
 assert.equal(at(8,24),0);
 assert.equal(at(0,0),255);
 assert.equal(coloring.defaults.plate+coloring.defaults.relief,2);
});


test('placa única para colorir exporta base fina sem relaxar acesso ou validações dos kits',async t=>{
 const {env}=fixture(t);
 const inks={plate:'#ffffff',relief:'#202020',split:1.2};
 for(const [user,status] of [[undefined,401],['other',403],['lifetime',200]]){
  const response=await exportFile(env,user,host,inks,true);
  assert.equal(response.status,status);
  if(status===200){
   assert.equal(response.headers.get('content-type'),'model/3mf');
   const zip=Buffer.from(await response.arrayBuffer()).toString('utf8');
   assert.match(zip,/displaycolor="#FFFFFF"/);
   assert.match(zip,/displaycolor="#202020"/);
  }
 }
 for(const split of [.8,1.2,1.6,4])assert.equal((await exportFile(env,'lifetime',host,{...inks,split},true)).status,200);
 for(const split of [0,.79,6.2,30.5])assert.equal((await exportFile(env,'lifetime',host,{...inks,split},true)).status,400);
 assert.equal((await exportFile(env,'lifetime',host,{...inks,base:'#ffffff'},false)).status,400);
});

test('Ferramentas: migração preserva eventos existentes e não permite classificação em aberturas',()=>{
 const db=new DatabaseSync(':memory:');
 try{
  db.exec(metrics);db.exec(internal);
  db.exec("INSERT INTO studio_traffic_events(event_id,visitor,source,kind,project_key) VALUES('event','visitor','direct','generated','project'); INSERT INTO studio_internal_events(event_id,visitor,source,kind,project_key) VALUES('test','visitor','test','generated','project')");
  db.exec(toolsMigration);
  for(const table of ['studio_traffic_events','studio_internal_events']){
   const r=db.prepare('SELECT kind,tool_id FROM '+table).get();
   assert.equal(r.kind,'generated');assert.equal(r.tool_id,null);
   assert.throws(()=>db.exec("UPDATE "+table+" SET tool_id='desconhecido'"));
   assert.throws(()=>db.exec("UPDATE "+table+" SET kind='open',project_key=NULL,tool_id='termomoldagem'"));
  }
 }finally{db.close()}
});

test('Ferramentas: todas as nove, histórico sem identificação, deduplicação, período, equipe e exportação CSV',async t=>{
 const {env,db}=fixture(t),visitor=crypto.randomUUID(),project=crypto.randomUUID();
 db.exec("UPDATE studio_metrics_config SET started_at=unixepoch()-3*86400; UPDATE studio_internal_config SET started_at=unixepoch()-3*86400");
 const catalog=Object.keys(toolNames);assert.equal(catalog.length,9);
 await event(env,visitor,'open');
 assert.equal((await event(env,visitor,'open',{tool:'termomoldagem'})).status,400);
 for(const tool of catalog)assert.equal((await event(env,visitor,'generated',{project,tool})).status,204);
 const id=crypto.randomUUID();
 await event(env,visitor,'generated',{project,id,tool:'termomoldagem'});
 await event(env,visitor,'generated',{project,id,tool:'termomoldagem'});
 await event(env,visitor,'generated',{project});
 await event(env,visitor,'generated',{project,tool:'<script>não guardar</script>'});
 // Contas internas usam a mesma validação e não entram nos números dos clientes.
 db.exec("INSERT INTO studio_admins(user_id) VALUES('lifetime')");
 const headers={cookie:webHeaders(visitor).cookie+'; '+cookie('lifetime')};
 await event(env,visitor,'generated',{project,tool:'placa-colorir'},headers);
 const counts=db.prepare("SELECT tool_id,count(*) n FROM studio_traffic_events WHERE kind='generated' GROUP BY 1").all();
 assert.equal(counts.length,10);
 assert.equal(counts.find(r=>r.tool_id==='termomoldagem').n,2);
 assert.equal(counts.find(r=>r.tool_id===null).n,2);
 assert.equal(db.prepare("SELECT tool_id FROM studio_internal_events WHERE kind='generated'").get().tool_id,'placa-colorir');
 const stats=db.prepare("SELECT projects,generations FROM studio_metrics_totals WHERE period='today'").get();
 assert.deepEqual([stats.projects,stats.generations],[1,12]);
 const page='/estudio-3d/central/relatorios/';
 const url=page+'?periodo=today';
 assert.equal((await get(central,url,env,'buyer')).status,403);
 const report=await (await get(central,url,env,'lifetime')).text();
 assert.match(report,/Ferramentas utilizadas/);
 for(const name of Object.values(toolNames))assert.ok(report.includes(name));
 assert.match(report,/<td>Termomoldagem<\/td><td>2<\/td><td>0<\/td><td>0<\/td>/);
 assert.match(report,/<td>Plaquinhas para colorir<\/td><td>1<\/td><td>1<\/td><td>0<\/td>/);
 assert.match(report,/<td>Sem identificação<\/td><td>2<\/td>/);
 assert.doesNotMatch(report,/não guardar/);
 const csv=await (await get(central,page+'resultados.csv?periodo=today',env,'lifetime')).text();
 const csvLine=csv.split('\r\n').find(l=>l.startsWith('Ferramenta · Público;Termomoldagem;')).split(';');
 assert.equal(csvLine.length,18);assert.equal(csvLine[9],'2');
 assert.ok(csv.split('\r\n').filter(l=>l.startsWith('Ferramenta ·')).every(l=>l.split(';').length===18));
 assert.doesNotMatch(csv,/não guardar/);
 db.exec("UPDATE studio_traffic_events SET at_s=unixepoch(date('now','-3 hours'),'+3 hours')-60 WHERE event_id='"+id+"'");
 const yesterday=await (await get(central,page+'?periodo=yesterday',env,'lifetime')).text();
 assert.match(yesterday,/<td>Termomoldagem<\/td><td>1<\/td><td>0<\/td><td>0<\/td>/);
});

test('Ferramentas: captura gerador no pedido manual concluído; ignora prévia, falha e resposta alheia',()=>{
 const events=[];
 const ctx={crypto,CustomEvent,document:{dispatchEvent:e=>events.push(e)}};
 const tracker=runInNewContext('('+trackModels.toString()+')()',ctx);
 const draft={generator:'termomoldagem',art:{}};
 tracker.finish({id:100,parts:[{}]});
 tracker.start(1,draft);draft.generator='placa-colorir';
 tracker.finish({id:1,parts:[]});
 tracker.finish({id:2,parts:[{}]});
 assert.equal(events.length,0);
 tracker.start(3,draft);tracker.finish({id:3,parts:[{}]});tracker.finish({id:3,parts:[{}]});
 tracker.start(4,{...draft,generator:'termomoldagem'});tracker.finish({id:4,parts:[{}]});
 assert.equal(events.length,2);
 assert.equal(events[0].detail,events[1].detail);
 assert.equal(events[0].afTool,'placa-colorir');assert.equal(events[1].afTool,'termomoldagem');
 const requests=[],listeners=new Map();
 const doc={visibilityState:'visible',addEventListener(type,fn){listeners.set(type,fn)},removeEventListener(type){listeners.delete(type)}};
 runInNewContext('('+measurePage.toString()+')("whatsapp")',{
   crypto,URLSearchParams,document:doc,navigator:{},fetch:async(url,opts)=>requests.push({url,body:opts.body})
 });
 listeners.get('af-editor-ready')();
 listeners.get('af-model-ok')(events[0]);
 // Uma aba com um script anterior continua a transmitir a chave, sem categoria.
 listeners.get('af-model-ok')({detail:events[0].detail});
 return new Promise(resolve=>setImmediate(resolve)).then(()=>{
  assert.deepEqual(requests.map(r=>r.body.get('event')),['open','generated','generated']);
  assert.equal(requests[1].body.get('tool'),'placa-colorir');
  assert.equal(requests[2].body.get('tool'),null);
  assert.equal(requests[1].body.get('project'),events[0].detail);
 });
});
