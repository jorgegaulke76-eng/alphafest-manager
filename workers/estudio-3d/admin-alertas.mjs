import {channelLabel,planLabel} from './admin-clientes.mjs';
const TZ='America/Sao_Paulo';
const ROOT='https://alphafest.com.br/estudio-3d/central/clientes/';
const enc=new TextEncoder();
const key=async s=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',enc.encode(s))),x=>x.toString(16).padStart(2,'0')).join('');
const now=()=>Math.floor(Date.now()/1000);
const valid=v=>typeof v==='string'&&v.length<=254&&/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v);
function message(row,email){
 const time=new Date(row.event_s*1000).toLocaleString('pt-BR',{timeZone:TZ});
 const title=row.kind==='signup'?'Novo cadastro confirmado':row.kind==='cancel'?'Renovação de assinatura cancelada':row.kind==='renewal'?'Renovação paga confirmada':'Pagamento aprovado';
 const subject='[Estúdio 3D] '+title;
 const lines=[title, 'E-mail do cliente: '+email,'Data: '+time+' (Brasília)','Origem: '+channelLabel(row.source)];
 if(row.plan)lines.push('Plano: '+planLabel(row.plan));
 if(row.amount_cents!=null)lines.push('Valor: '+(row.amount_cents/100).toLocaleString('pt-BR',{style:'currency',currency:'BRL'}));
 if(row.kind==='signup')lines.push('O cliente confirmou o e-mail; isto não representa uma venda.');
 if(row.kind==='payment'||row.kind==='renewal')lines.push('Pagamento confirmado nos registros de produção. Consulte o acesso vigente no painel.');
 if(row.kind==='cancel')lines.push('A renovação automática foi cancelada; o período já pago pode continuar válido.');
 lines.push('Consultar clientes e cadastros: '+ROOT);
 return {subject,body:lines.join('\n')};
}

export async function processAdminAlerts(env){
 const db=env.STUDIO_DB;
 const c=await db.prepare("SELECT recipient,start_s FROM studio_admin_alert_config WHERE id=1 AND enabled=1").first();
 if(!c||!valid(c.recipient)||env.STUDIO_EMAIL_PROVIDER!=='resend'||!env.RESEND_API_KEY)return;
 // Queue only verifiable events. Reserve the existing daily quota for login/verification: alerts stop at 60 of 90 attempts.
 await db.prepare(`INSERT OR IGNORE INTO studio_admin_alert_outbox(event_key,kind,user_id,plan,amount_cents,event_s,source)
 SELECT e.event_key,e.kind,e.user_id,e.plan,e.amount_cents,e.event_s,e.source FROM studio_admin_alert_events e
 WHERE e.event_s>=? AND e.event_s<=unixepoch() AND NOT EXISTS(SELECT 1 FROM studio_admin_alert_outbox o WHERE o.event_key=e.event_key)
 ORDER BY e.event_s,e.event_key LIMIT 100`).bind(c.start_s).run();
 const jobs=(await db.prepare(`SELECT event_key FROM studio_admin_alert_outbox WHERE (state='queued' AND next_s<=unixepoch())
 OR (state='sending' AND lease_s<=unixepoch()) ORDER BY event_s,event_key LIMIT 10`).all()).results||[];
 for(const job of jobs){
  const row=await db.prepare(`UPDATE studio_admin_alert_outbox SET state='sending',lease_s=unixepoch()+120
   WHERE event_key=? AND ((state='queued' AND next_s<=unixepoch()) OR (state='sending' AND lease_s<=unixepoch())) RETURNING *`).bind(job.event_key).first();
  if(!row)continue;
  const update=async(state,delay)=>db.prepare("UPDATE studio_admin_alert_outbox SET state=?,next_s=?,lease_s=0,body=CASE WHEN ?='failed' THEN NULL ELSE body END,subject=CASE WHEN ?='failed' THEN NULL ELSE subject END,recipient=CASE WHEN ?='failed' THEN NULL ELSE recipient END WHERE event_key=? AND state='sending' AND lease_s=?").bind(state,now()+delay,state,state,state,row.event_key,row.lease_s).run();
  try{
   if(row.attempts>=5||(row.first_send_s!=null&&row.first_send_s<now()-23*3600)){await update('failed',0);continue}
   // Abort if the event was revoked before first send or the original account vanished.
   if(!(await db.prepare('SELECT 1 AS ok FROM studio_admin_alert_events WHERE event_key=?').bind(row.event_key).first())){await update('failed',0);continue}
   let recipient=row.recipient,subject=row.subject,body=row.body;
   if(!subject){
    const u=await db.prepare('SELECT email FROM studio_users WHERE id=?').bind(row.user_id).first();
    if(!u||!valid(u.email)){await update('failed',0);continue}
    const m=message(row,u.email);recipient=c.recipient;subject=m.subject;body=m.body;
    await db.prepare('UPDATE studio_admin_alert_outbox SET recipient=?,subject=?,body=? WHERE event_key=? AND state=\'sending\' AND lease_s=?').bind(recipient,subject,body,row.event_key,row.lease_s).run();
   }
   // Stored delivery recipient/body keep retries idempotent; a disabled/reconfigured recipient is never used.
   if(recipient!==c.recipient){await update('failed',0);continue}
   const day=new Date().toLocaleDateString('en-CA',{timeZone:TZ});
   const quota=await db.prepare("INSERT INTO studio_mail_daily(day,attempts) VALUES(?,1) ON CONFLICT(day) DO UPDATE SET attempts=attempts+1 WHERE attempts<60 RETURNING attempts").bind(day).first();
   if(!quota){await update('queued',3600);break}
   const attempts=row.attempts+1;
   await db.prepare("UPDATE studio_admin_alert_outbox SET attempts=?,first_send_s=coalesce(first_send_s,unixepoch()) WHERE event_key=? AND state='sending' AND lease_s=?").bind(attempts,row.event_key,row.lease_s).run();
   const response=await fetch('https://api.resend.com/emails',{
    method:'POST',headers:{'content-type':'application/json','authorization':'Bearer '+env.RESEND_API_KEY,'idempotency-key':'afstudio-alert-'+(await key(row.event_key)).slice(0,48)},
    body:JSON.stringify({from:String(env.STUDIO_EMAIL_FROM||'AlphaFest Estúdio <acesso@studio-mail.alphafest.com.br>'),to:[recipient],subject,text:body}),signal:AbortSignal.timeout(12000)
   });
   if(response.ok){
    await db.prepare("UPDATE studio_admin_alert_outbox SET state='sent',sent_s=unixepoch(),lease_s=0,body=NULL,subject=NULL,recipient=NULL WHERE event_key=? AND state='sending' AND lease_s=?").bind(row.event_key,row.lease_s).run();
   }else{await update(attempts>=5||response.status===400||response.status===401||response.status===403?'failed':'queued',Math.min(3600,60*2**attempts));}
  }catch{
   await update(row.attempts>=4?'failed':'queued',Math.min(3600,120*2**row.attempts));
   console.error('studio_admin_alert_attempt_failed');
  }
 }
}
