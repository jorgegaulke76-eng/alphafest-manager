const key='__Secure-afstudio_vid';
const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
const channels=['instagram','facebook','google','whatsapp','meta','site','direct','other'];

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
 if(channels.slice(0,5).includes(tag))return tag;
 let host='';
 try{host=new URL(req.headers.get('Referer')).hostname}catch{}
 if(/(^|\.)instagram\.com$/.test(host))return 'instagram';
 if(/(^|\.)(facebook\.com|fb\.com|messenger\.com)$/.test(host))return 'facebook';
 if(/(^|\.)(google\.com(\.br|\.ar)?|google\.pt|g\.page|googlequicksearchbox)$/.test(host)||q.has('gclid'))return 'google';
 if(/(^|\.)(wa\.me|whatsapp\.com)$/.test(host))return 'whatsapp';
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
 await Promise.all(['studio_traffic_events','studio_metrics_links'].map(t=>
   db.prepare("DELETE FROM "+t+" WHERE at_s<unixepoch()-31*86400").bind().run()));
}
export async function traffic(req,env,params,ctx){
 const reply=status=>new Response(null,{status,headers:{'Cache-Control':'no-store'}});
 const visitor=id(req),kind=params.get('event'),source=params.get('source'),event=params.get('id'),project=params.get('project');
 if(!browserRequest(req)||!visitor)return reply(204);
 if(!channels.includes(source)||!uuid.test(event)||!['open','engaged','generated'].includes(kind)
    ||(kind==='generated'?!uuid.test(project):project!==null))return reply(400);
 const db=env.STUDIO_DB;
 const v=await hash(visitor),p=project?await hash(visitor+project):null;
 // Somente o navegador que abriu a página pode registrar atividade. Limite por janela móvel.
 await db.prepare(`INSERT OR IGNORE INTO studio_traffic_events(event_id,visitor,source,kind,project_key)
  SELECT ?,?,?,?,? WHERE (SELECT count(*) FROM studio_traffic_events WHERE visitor=? AND at_s>unixepoch()-86400)<500
  AND (?='open' OR EXISTS(SELECT 1 FROM studio_traffic_events WHERE visitor=? AND kind='open' AND at_s>unixepoch()-86400))`)
  .bind(event,v,source,kind,p,v,kind,v).run();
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
