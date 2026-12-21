import {test} from 'node:test';
import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import central from '../central.mjs';
import api from '../api.mjs';
import {processAdminAlerts} from '../admin-alertas.mjs';
const source=p=>readFileSync(new URL(p,import.meta.url),'utf8');
const sha=s=>createHash('sha256').update(s).digest('hex');
const token='a'.repeat(64);
const base='https://alphafest.com.br/estudio-3d/central/clientes/';
function fixture(t){
 const db=new DatabaseSync(':memory:');t.after(()=>db.close());db.exec(source('./schema.sql'));
 for(const p of ['001_merchant_pilot','002_3mf_deliveries','003_project','004_metricas','005_internos','006_admin_clientes','007_ferramentas'])db.exec(source('../migrations/'+p+'.sql'));
 db.exec("INSERT INTO studio_users(id,email,display_name,email_verified_at) VALUES('admin','admin@example.org','Admin',CURRENT_TIMESTAMP),('client','client@example.org','<script> Cliente',CURRENT_TIMESTAMP),('unverified','pending@example.org','Pendente',NULL); INSERT INTO studio_admins(user_id) VALUES('admin'); INSERT INTO studio_metrics_links(kind,reference,source) VALUES('signup','client','whatsapp');");
 db.prepare("INSERT INTO studio_sessions(session_hash,user_id,expires_at) VALUES(?,'admin',unixepoch()+86400),(?,'client',unixepoch()+86400)").run(sha(token),sha('b'.repeat(64)));
 db.exec("INSERT INTO studio_admin_alert_config(id,recipient,start_s,enabled) VALUES(1,'owner@example.org',unixepoch()-60,1)");
 const d1={prepare(sql){return {bind(...p){return {first:async()=>db.prepare(sql).get(...p),all:async()=>({results:db.prepare(sql).all(...p)}),run:async()=>({meta:db.prepare(sql).run(...p)})}},first:async()=>db.prepare(sql).get(),all:async()=>({results:db.prepare(sql).all()}),run:async()=>({meta:db.prepare(sql).run()})}}};
 return {db,env:{STUDIO_DB:d1,STUDIO_EMAIL_PROVIDER:'resend',RESEND_API_KEY:'mock-key',STUDIO_EMAIL_FROM:'test@example.org'}};
}
test('Clientes e cadastros somente para administrador, origem e nomes escapados',async t=>{
 const {env}=fixture(t);
 for(const cookie of ['', 'afstudio_session='+'b'.repeat(64)]){
  const r=await central.fetch(new Request(base,{headers:{cookie}}),env,{});assert.equal(r.status,403);
  assert.doesNotMatch(await r.text(),/client@example.org/);
 }
 const r=await central.fetch(new Request(base,{headers:{cookie:'afstudio_session='+token}}),env,{});
 assert.equal(r.status,200);assert.match(r.headers.get('cache-control'),/private, no-store/);
 const h=await r.text();assert.match(h,/client@example.org/);assert.match(h,/WhatsApp/);assert.match(h,/&lt;script&gt; Cliente/);assert.doesNotMatch(h,/<script> Cliente/);assert.match(h,/E-mail ainda não confirmado/);
 assert.match(h,/Nenhum pagamento confirmado/);
});
test('Aviso somente após confirmação, sem duplicar, e cron usa waitUntil',async t=>{
 const {db,env}=fixture(t);const calls=[];
 t.mock.method(globalThis,'fetch',async(url,opts)=>{calls.push(JSON.parse(opts.body));assert.match(opts.headers['idempotency-key'],/^afstudio-alert-/);return Response.json({id:'mock'})});
 let running;await api.scheduled({},env,{waitUntil(p){running=p}});await running;
 await processAdminAlerts(env);
 assert.equal(calls.length,1);assert.deepEqual(calls[0].to,['owner@example.org']);assert.match(calls[0].text,/client@example.org/);assert.match(calls[0].text,/WhatsApp/);
 assert.equal(db.prepare("SELECT count(*) n FROM studio_admin_alert_outbox WHERE state='sent'").get().n,1);
 assert.doesNotMatch(calls[0].text,/admin@example.org|pending@example.org/);
 db.exec("UPDATE studio_users SET email_verified_at=CURRENT_TIMESTAMP WHERE id='unverified'");
 await processAdminAlerts(env);assert.equal(calls.length,2);
});
test('Falha no provedor mantém fila, mesma chave, e quota reservada ao login',async t=>{
 const {db,env}=fixture(t);const keys=[];let failing=true;
 t.mock.method(globalThis,'fetch',async(u,o)=>{keys.push(o.headers['idempotency-key']);return Response.json({}, {status:failing?503:200})});
 await processAdminAlerts(env);
 assert.equal(db.prepare("SELECT state FROM studio_admin_alert_outbox").get().state,'queued');
 db.exec("UPDATE studio_admin_alert_outbox SET next_s=0; UPDATE studio_mail_daily SET attempts=60");
 await processAdminAlerts(env);assert.equal(keys.length,1);
 db.exec("UPDATE studio_admin_alert_outbox SET next_s=0; UPDATE studio_mail_daily SET attempts=0");failing=false;
 await processAdminAlerts(env);assert.equal(keys.length,2);assert.equal(keys[0],keys[1]);assert.equal(db.prepare("SELECT state FROM studio_admin_alert_outbox").get().state,'sent');
});
test('Financeiro: somente recibo comprovado e cancelamento de assinatura já paga',async t=>{
 const {db,env}=fixture(t);
 db.exec("INSERT INTO studio_mp_merchant_config(application_id,seller_id,settlement_enabled,checkout_enabled) VALUES('3748340846476421','188552618',1,1); INSERT INTO studio_mp_config(id,access_enabled) VALUES(1,1)");
 db.exec(`INSERT INTO studio_mp_checkout_intents(reference,user_id,plan,expected_amount_cents,seller_id,application_id,provider_subscription_id,created_at,expires_at,status) VALUES
 ('paid','client','monthly',3990,'188552618','3748340846476421','s-paid',unixepoch()-60,unixepoch()+86400,'completed'),
 ('open','client','monthly',3990,'188552618','3748340846476421','s-open',unixepoch()-60,unixepoch()+86400,'cancelled');
 INSERT INTO studio_mp_subscriptions(provider_subscription_id,user_id,plan,provider_status,cancel_at_period_end,live_mode,current_period_end) VALUES
 ('s-paid','client','monthly','cancelled',1,1,datetime('now','+30 days')),('s-open','client','monthly','cancelled',1,1,NULL);
 INSERT INTO studio_mp_payments(provider_payment_id,user_id,plan,amount_cents,provider_status,live_mode,verified_at) VALUES
 ('verified','client','monthly',3990,'approved',1,CURRENT_TIMESTAMP),('fake','client','monthly',3990,'approved',0,CURRENT_TIMESTAMP);
 INSERT INTO studio_mp_payment_links(provider_payment_id,reference,provider_invoice_id,provider_updated_at) VALUES('verified','paid','invoice',unixepoch()),('fake','paid','fake-invoice',unixepoch());
 INSERT INTO studio_mp_paid_periods(provider_payment_id,reference,provider_invoice_id,starts_at,ends_at) VALUES('verified','paid','invoice',unixepoch()-30,unixepoch()+2592000),('fake','paid','fake-invoice',unixepoch()-30,unixepoch()+2592000);`);
 const calls=[];t.mock.method(globalThis,'fetch',async(u,o)=>{calls.push(JSON.parse(o.body));return Response.json({id:'ok'})});
 await processAdminAlerts(env);await processAdminAlerts(env);
 assert.equal(calls.length,3);assert.equal(calls.filter(c=>c.subject.includes('Pagamento aprovado')).length,1);assert.equal(calls.filter(c=>c.subject.includes('cancelada')).length,1);
});
