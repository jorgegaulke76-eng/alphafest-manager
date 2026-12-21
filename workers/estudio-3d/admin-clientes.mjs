const ROOT='/estudio-3d/central';
const TZ='America/Sao_Paulo';
const escape=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const channelLabels={whatsapp:'WhatsApp',facebook:'Facebook',instagram:'Instagram',google:'Google',telegram:'Telegram',meta:'Meta',site:'Site AlphaFest',direct:'Direto ou sem referência',other:'Outros',unknown:'Não identificada'};
const planLabels={weekly:'Semanal',monthly:'Mensal',annual:'Anual',project:'Projeto avulso',lifetime:'Vitalício',legacy:'Studio (legado)',free:'Gratuito'};
export const channelLabel=s=>Object.hasOwn(channelLabels,s)?channelLabels[s]:channelLabels.unknown;
export const planLabel=p=>Object.hasOwn(planLabels,p)?planLabels[p]:planLabels.free;
const dt=v=>{if(!v)return '—';const d=new Date(typeof v==='number'?v*1000:String(v).replace(' ','T').replace(/(Z|[+-]\d\d:\d\d)$/,'$1')+(String(v).match(/(?:Z|[+-]\d\d:\d\d)$/)?'':'Z'));return Number.isFinite(d.getTime())?d.toLocaleString('pt-BR',{timeZone:TZ,day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit'}):'—'};
const money=v=>Number(v/100).toLocaleString('pt-BR',{style:'currency',currency:'BRL'});

export async function customersPage(req,db){
 const page= Math.min(10000,Math.max(1,Math.floor(Number(new URL(req.url).searchParams.get('pagina'))||1)));
 const limit=40;
 const [totals,data,config,alerts]=await Promise.all([
  db.prepare("SELECT count(*) AS total,count(*) FILTER(WHERE email_verified_at IS NOT NULL) AS verified FROM studio_users").first(),
  db.prepare(`WITH base AS (
    SELECT u.id,u.email,u.display_name,u.created_at,u.email_verified_at,
      coalesce(l.source,'unknown') AS source,
      CASE WHEN EXISTS(SELECT 1 FROM studio_admins a WHERE a.user_id=u.id) THEN 'Equipe'
        WHEN EXISTS(SELECT 1 FROM studio_mp_checkout_intents i JOIN studio_mp_paid_periods p ON p.reference=i.reference
          WHERE i.user_id=u.id AND i.application_id='3748340846476421' AND i.seller_id='188552618'
          AND i.plan='weekly' AND i.created_at=1797619963 AND p.starts_at=1797620128) THEN 'Teste'
        ELSE 'Cliente' END AS segment,
      CASE WHEN EXISTS(SELECT 1 FROM studio_entitlements e WHERE e.user_id=u.id AND e.access_level='lifetime' AND e.revoked_at IS NULL) THEN 'lifetime'
       WHEN EXISTS(SELECT 1 FROM studio_mp_valid_access a WHERE a.user_id=u.id) THEN
         (SELECT plan FROM studio_mp_valid_access a WHERE a.user_id=u.id ORDER BY ends_at DESC LIMIT 1)
       WHEN EXISTS(SELECT 1 FROM studio_subscriptions s JOIN studio_price_map p ON p.stripe_price_id=s.stripe_price_id AND p.active=1 WHERE s.user_id=u.id AND s.status IN('active','trialing') AND unixepoch(s.current_period_end)>unixepoch()) OR
         EXISTS(SELECT 1 FROM studio_weekly_passes s WHERE s.user_id=u.id AND s.status='active' AND s.expires_at>unixepoch()) THEN 'legacy'
       WHEN EXISTS(SELECT 1 FROM studio_mp_project_access p WHERE p.user_id=u.id) THEN 'project' ELSE 'free' END AS plan,
      (SELECT max(ends_at) FROM studio_mp_valid_access a WHERE a.user_id=u.id) AS until_s,
      (SELECT max(ends_at) FROM studio_mp_project_access p WHERE p.user_id=u.id) AS project_until,
      EXISTS(SELECT 1 FROM studio_mp_subscriptions s JOIN studio_mp_checkout_intents i ON i.provider_subscription_id=s.provider_subscription_id AND i.user_id=s.user_id
        WHERE s.user_id=u.id AND s.live_mode=1 AND s.provider_status='cancelled' AND s.cancel_at_period_end=1 AND unixepoch(s.current_period_end)>unixepoch()
        AND i.application_id='3748340846476421' AND i.seller_id='188552618') AS canceled,
      EXISTS(SELECT 1 FROM studio_mp_checkout_intents i WHERE i.user_id=u.id AND i.application_id='3748340846476421' AND i.seller_id='188552618' AND i.status IN('pending','created','review') AND i.expires_at>unixepoch()) OR
      EXISTS(SELECT 1 FROM studio_mp_project_orders i WHERE i.user_id=u.id AND i.application_id='3748340846476421' AND i.seller_id='188552618' AND i.status IN('pending','created','review') AND i.expires_at>unixepoch()) AS pending
    FROM studio_users u LEFT JOIN studio_metrics_links l ON l.reference=u.id AND l.kind='signup'
    ORDER BY u.created_at DESC,u.id DESC LIMIT ? OFFSET ?
   )
   SELECT b.*,(SELECT amount_cents FROM studio_admin_paid_receipts r WHERE r.user_id=b.id ORDER BY event_s DESC,event_key DESC LIMIT 1) AS last_amount,
     (SELECT max(event_s) FROM studio_admin_paid_receipts r WHERE r.user_id=b.id) AS last_paid
   FROM base b ORDER BY b.created_at DESC,b.id DESC`).bind(limit,(page-1)*limit).all(),
  db.prepare("SELECT enabled,start_s FROM studio_admin_alert_config WHERE id=1").first(),
  db.prepare("SELECT count(*) FILTER(WHERE state='sent') AS sent,count(*) FILTER(WHERE state IN('queued','sending')) AS pending,count(*) FILTER(WHERE state='failed') AS failed FROM studio_admin_alert_outbox").first()
 ]);
 const rows=data.results||[];
 const list=rows.map(r=>{
  const status=r.last_paid?'Último pagamento aprovado: '+money(r.last_amount)+' • '+dt(r.last_paid)+(r.plan==='free'?' (sem acesso vigente)':''):r.pending?'Pedido em andamento — pagamento não confirmado':'Nenhum pagamento confirmado';
  const expiry=r.plan==='project'?dt(r.project_until):['weekly','monthly','annual'].includes(r.plan)?dt(r.until_s):'—';
  return '<tr><td><strong>'+escape(r.display_name||'Sem nome')+'</strong><br>'+escape(r.email)+'<br><small>'+escape(r.segment)+'</small></td><td>'+escape(dt(r.created_at))+'<br><small>'+(r.email_verified_at?'E-mail confirmado em '+escape(dt(r.email_verified_at)):'E-mail ainda não confirmado')+'</small></td><td>'+escape(channelLabel(r.source))+'</td><td><strong>'+escape(planLabel(r.plan))+'</strong><br><small>Vencimento: '+escape(expiry)+'</small>'+(r.canceled?'<br><small>Renovação cancelada</small>':'')+'</td><td>'+escape(status)+'</td></tr>';
 }).join('');
 const max=Math.max(1,Math.ceil(totals.total/limit));
 const nav='<p>'+(page>1?'<a class="btn secondary" href="?pagina='+(page-1)+'">Anterior</a> ':'')+'Página '+page+' de '+max+(page<max?' <a class="btn secondary" href="?pagina='+(page+1)+'">Próxima</a>':'')+'</p>';
 return '<div class="cards"><div class="card"><small>Contas cadastradas</small><strong>'+Number(totals.total)+'</strong></div><div class="card"><small>E-mails confirmados</small><strong>'+Number(totals.verified)+'</strong></div><div class="card"><small>Notificações aceitas pelo envio</small><strong>'+Number(alerts.sent)+'</strong><small>'+Number(alerts.pending)+' em fila · '+Number(alerts.failed)+' com falha</small></div></div>'+
 '<div class="note"><strong>Notificações:</strong> '+(config?.enabled?'Ativas desde '+escape(dt(config.start_s)):'Desativadas')+'. Apenas cadastros verificados e eventos comerciais confirmados. Uma aceitação de envio não garante entrega na caixa de entrada.</div>'+
 '<p class="muted">Área restrita. A origem mostra o canal registrado no cadastro, quando disponível; a retenção das métricas é limitada. Contas internas também aparecem identificadas. O acesso vigente é independente do histórico de pagamento.</p>'+
 '<div style="overflow-x:auto"><table><thead><tr><th>Cliente</th><th>Cadastro e confirmação</th><th>Origem</th><th>Plano e acesso</th><th>Pagamento</th></tr></thead><tbody>'+(list||'<tr><td colspan="5">Nenhuma conta nesta página.</td></tr>')+'</tbody></table></div>'+nav;
}
