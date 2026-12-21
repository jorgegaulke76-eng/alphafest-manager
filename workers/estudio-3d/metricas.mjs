const key='__Secure-afstudio_vid';
const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const taggedChannels=['instagram','facebook','google','whatsapp','meta','telegram'];
const channels=[...taggedChannels,'site','direct','other'];
// Somente identificadores fixos do catálogo, nunca texto, arte ou parâmetros do cliente.
export const toolNames=Object.freeze({
 'cortador-carimbo':'Cortador + Carimbo',
 'ejetor-brigadeiro':'Ejetor de brigadeiro',
 'forma-silicone':'Forma para silicone',
 'termomoldagem':'Termomoldagem',
 'miniatura-relevo':'Miniaturas',
 'etiqueta-lapis':'Etiqueta para lápis',
 'chaveiro-nome':'Chaveiro com nome',
 'marcador-taca':'Marcador de taça',
 'placa-colorir':'Plaquinhas para colorir'
});

export function browserRequest(req){
 const ua=req.headers.get('User-Agent')||'';
 return /Mozilla\/5\.0/i.test(ua)&&!/(bot|crawler|spider|headless|lighthouse|preview|externalhit|meta-external|slurp|fetcher|monitor|scanner|pagespeed)/i.test(ua)
   && req.headers.get('DNT')!=='1'&&req.headers.get('Sec-GPC')!=='1'
   && !/prefetch|prerender/i.test([req.headers.get('Purpose'),req.headers.get('Sec-Purpose')].join(' '));
}
function id(req){
 const value=(req.headers.get('Cookie')||'').split(/;\s*/).find(p=>p.startsWith(key+'='))?.slice(key.length+1);
 return uuid.test(value)?value:null;
}
export function identify(req,headers){
 if(!browserRequest(req))return false;
 if(!id(req))headers.append('Set-Cookie',key+'='+crypto.randomUUID()+'; Max-Age=2592000; Path=/estudio-3d/; HttpOnly; Secure; SameSite=Lax');
 return true;
}
export function channel(req){
 const q=new URL(req.url).searchParams;
 const tag=(q.get('utm_source')||'').trim().toLowerCase();
 const match={fb:'facebook',ig:'instagram',wa:'whatsapp',google_business:'google',gmb:'google'};
 if(Object.hasOwn(match,tag))return match[tag];
 if(taggedChannels.includes(tag))return tag;
 let host='';
 try{host=new URL(req.headers.get('Referer')).hostname}catch{}
 if(/(^|\.)instagram\.com$/.test(host))return 'instagram';
 if(/(^|\.)(facebook\.com|fb\.com|messenger\.com)$/.test(host))return 'facebook';
 if(/(^|\.)(google\.com(\.br|\.ar)?|google\.pt|g\.page|googlequicksearchbox)$/.test(host)||q.has('gclid'))return 'google';
 if(/(^|\.)(wa\.me|whatsapp\.com)$/.test(host))return 'whatsapp';
 if(/(^|\.)(t\.me|telegram\.me|telegram\.org)$/.test(host))return 'telegram';
 if(q.has('igsh'))return 'instagram';
 if(q.has('fbclid'))return 'meta';
 if(/(^|\.)alphafest\.com\.br$/.test(host))return 'site';
 return host||tag?'other':'direct';
}
async function hash(value){
 const bytes=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(value));
 return Array.from(new Uint8Array(bytes),b=>b.toString(16).padStart(2,'0')).join('');
}
export async function cleanMetrics(db){
 await Promise.all(['studio_traffic_events','studio_metrics_links','studio_internal_events'].map(t=>
   db.prepare("DELETE FROM "+t+" WHERE at_s<unixepoch()-31*86400").bind().run()));
}
// O grupo vem da sessão da requisição. Um plano vitalício, por si só, não indica teste.
async function internalGroup(req,db){
 const session=(req.headers.get('Cookie')||'').match(/(?:^|;\s*)afstudio_session=([a-f0-9]{64})(?:;|$)/);
 if(!session)return null;
 const row=await db.prepare(`SELECT CASE
  WHEN EXISTS(SELECT 1 FROM studio_admins a WHERE a.user_id=s.user_id) THEN 'admin'
  WHEN EXISTS(SELECT 1 FROM studio_mp_checkout_intents i
    JOIN studio_mp_paid_periods p ON p.reference=i.reference
    WHERE i.user_id=s.user_id AND i.application_id='3748340846476421'
      AND i.seller_id='188552618' AND i.plan='weekly'
      AND i.created_at=1797619963 AND p.starts_at=1797620128) THEN 'test'
  END AS segment
  FROM studio_sessions s WHERE s.session_hash=? AND s.expires_at>unixepoch() LIMIT 1`)
  .bind(await hash(session[1])).first();
 return row?.segment;
}
export async function traffic(req,env,params,ctx){
 const reply=status=>new Response(null,{status,headers:{'Cache-Control':'no-store'}});
 const visitor=id(req),kind=params.get('event'),source=params.get('source'),event=params.get('id'),project=params.get('project');
 if(!browserRequest(req)||!visitor)return reply(204);
 const requestedTool=params.get('tool');
 if(!channels.includes(source)||!uuid.test(event)||!['open','engaged','generated'].includes(kind)
    ||(kind==='generated'?!uuid.test(project):project!==null||requestedTool!==null))return reply(400);
 // Um cliente antigo ou gerador futuro ainda conta no total, sem inventar a categoria.
 const tool=kind==='generated'&&Object.hasOwn(toolNames,requestedTool)?requestedTool:null;
 const db=env.STUDIO_DB;
 const segment=await internalGroup(req,db);
 const table=segment?'studio_internal_events':'studio_traffic_events';
 const other=segment?'studio_traffic_events':'studio_internal_events';
 const v=await hash(visitor),internal=await hash('internal:'+visitor);
 const p=project?await hash((segment?'internal:':'')+visitor+project):null;
 // O limite e a abertura valem mesmo quando há login ou saída com o editor aberto.
 await db.prepare(`INSERT OR IGNORE INTO ${table}(event_id,visitor,source,kind,project_key,tool_id)
  SELECT ?1,?2,?3,?4,?5,?8 WHERE NOT EXISTS(SELECT 1 FROM ${other} WHERE event_id=?1)
  AND (SELECT count(*) FROM studio_traffic_events WHERE visitor=?6 AND at_s>unixepoch()-86400)
    + (SELECT count(*) FROM studio_internal_events WHERE visitor=?7 AND at_s>unixepoch()-86400)<500
  AND (?4='open' OR EXISTS(SELECT 1 FROM studio_traffic_events WHERE visitor=?6 AND kind='open' AND at_s>unixepoch()-86400)
    OR EXISTS(SELECT 1 FROM studio_internal_events WHERE visitor=?7 AND kind='open' AND at_s>unixepoch()-86400))`)
  .bind(event,segment?internal:v,segment||source,kind,p,v,internal,tool).run();
 if(kind==='open'&&ctx)ctx.waitUntil(cleanMetrics(db).catch(()=>{}));
 return reply(204);
}

// O evento comercial sempre vem do registro original. Aqui só guardamos o canal de origem.
export function linkChannel(ctx,req,env,kind,reference){
 if(!ctx||!browserRequest(req)||!id(req))return;
 async function record(){
  const visitor=await hash(id(req));
  await env.STUDIO_DB.prepare(`INSERT OR IGNORE INTO studio_metrics_links(kind,reference,source)
   SELECT ?,?,source FROM studio_traffic_events WHERE visitor=? AND kind='open' AND at_s>=unixepoch()-7*86400
   ORDER BY source IN('direct','site'),at_s DESC,rowid DESC LIMIT 1`).bind(kind,reference,visitor).run();
 }
 ctx.waitUntil(record().catch(()=>{}));
}
