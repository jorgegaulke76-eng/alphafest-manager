import {toolNames} from './metricas.mjs';
const periods={launch:'Desde a divulgação',today:'Hoje',yesterday:'Ontem',week:'7 dias',month:'30 dias',daily:'Fechamento das 17h'};
const names={facebook:'Facebook',instagram:'Instagram',google:'Google',meta:'Meta sem canal',whatsapp:'WhatsApp',telegram:'Telegram',site:'Site AlphaFest',direct:'Direto ou sem referência',other:'Outros sites',unknown:'Origem desconhecida'};
const internalNames={admin:'Equipe',test:'Conta de teste'};
const planNames={project:'Projeto avulso',weekly:'Semanal',monthly:'Mensal',annual:'Anual'};
const num=v=>Number(v||0).toLocaleString('pt-BR');
const price=c=>Number((c||0)/100).toLocaleString('pt-BR',{style:'currency',currency:'BRL'});
const when=t=>new Date(t*1000).toLocaleString('pt-BR',{timeZone:'America/Sao_Paulo',day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'});
const rate=row=>row.attempts?(100*row.converted/row.attempts).toLocaleString('pt-BR',{maximumFractionDigits:1})+'%':'—';
const dayLabel=day=>day.split('-').reverse().join('/');
const sourceLabel=row=>Object.hasOwn(names,row.source)?names[row.source]:names.unknown;

async function data(req,db){
 const key=new URL(req.url).searchParams.get('periodo');
 const period=Object.hasOwn(periods,key)?key:'launch';
 const one=p=>db.prepare('SELECT * FROM studio_metrics_totals WHERE period=?').bind(p).first();
 const t=(await one(period))||await one('week');
 if(!t)throw Error('metrics_unavailable');
 const all=async name=>(await db.prepare('SELECT * FROM studio_metrics_'+name+' WHERE period=?').bind(t.period).all()).results;
 const [sources,rows,trend,internal,toolCounts]=await Promise.all([
  ...['sources','plans','trend','internal'].map(all),
  // Use exactly the selected period and the same internal separation as the KPIs.
  db.prepare(`SELECT coalesce(tool_id,'unknown') AS tool,segment,count(*) AS generations FROM (
   SELECT tool_id,'public' AS segment FROM studio_traffic_events
    WHERE kind='generated' AND at_s>=?1 AND at_s<?2
   UNION ALL
   SELECT e.tool_id,e.source AS segment FROM studio_internal_events e
    CROSS JOIN studio_internal_config c WHERE e.kind='generated'
    AND e.at_s>=?1 AND e.at_s<?2 AND e.at_s>=c.started_at
  ) GROUP BY 1,2`).bind(t.start_s,t.end_s).all().then(r=>r.results||[])
 ]);
 const tools=[...Object.entries(toolNames),['unknown','Sem identificação']].map(([id,label])=>{
  const count=segment=>toolCounts.filter(r=>r.segment===segment&&(r.tool===id||id==='unknown'&&!Object.hasOwn(toolNames,r.tool)))
    .reduce((sum,r)=>sum+Number(r.generations||0),0);
  return {id,label,public:count('public'),admin:count('admin'),test:count('test')};
 });
 const unknown=tools.pop();
 tools.sort((a,b)=>b.public-a.public||b.admin+b.test-a.admin-a.test||a.label.localeCompare(b.label,'pt-BR'));
 if(unknown.public||unknown.admin||unknown.test)tools.push(unknown);
 sources.sort((a,b)=>b.visitors-a.visitors||b.sales-a.sales||b.attempts-a.attempts);
 trend.sort((a,b)=>b.day.localeCompare(a.day));
 const plans=Object.keys(planNames).map(plan=>rows.find(r=>r.plan===plan)||{plan});
 return {t,sources,plans,trend,internal,tools};
}

export async function resultsCSV(req,db){
 const {t,sources,plans,trend,internal,tools}=await data(req,db);
 const columns=['Grupo','Item','Início (Brasília)','Fim exclusivo','Medição de visitas desde','Visitantes estimados','Aberturas','Com interação','Projetos','Gerações','Cadastros','E-mails confirmados','Tentativas','Convertidas','Conversão','Vendas','Renovações','Receita (R$)'];
 const row=(group,label,r,plan=false)=>[group,label,when(t.start_s),when(t.end_s),when(t.started_at),
  ...['visitors','views','engaged','projects','generations','signups','verified'].map((k,i)=>
   plan||i<5&&t.end_s<=t.started_at?'':Number(r[k]||0)),
  r.attempts||0,r.converted||0,rate(r),r.sales||0,r.renewals||0,((r.revenue_cents||0)/100).toFixed(2).replace('.',',')];
 const lines=[columns,row('Total',periods[t.period],t),
  ...internal.map(r=>['Uso interno',internalNames[r.segment],when(t.start_s),when(t.end_s),when(r.started_at),
    ...['visitors','views','engaged','projects','generations'].map(k=>t.end_s<=r.started_at?'':r[k]),...Array(8).fill('')]),
  ...tools.flatMap(r=>[['Público','public'],['Equipe','admin'],['Conta de teste','test']].map(([label,segment])=>
   ['Ferramenta · '+label,r.label,when(t.start_s),when(t.end_s),'','','','','',t.end_s<=t.started_at?'':r[segment],...Array(8).fill('')])),
  ...plans.map(r=>row('Plano',planNames[r.plan],r,true)),
  ...sources.map(r=>row('Origem',sourceLabel(r),r)),
  ...trend.map(r=>row('Dia com atividade',dayLabel(r.day),r))];
 return new Response('\ufeff'+lines.map(r=>r.join(';')).join('\r\n'),{headers:{
  'content-type':'text/csv;charset=utf-8','content-disposition':'attachment; filename="estudio-'+t.period+'.csv"',
  'cache-control':'private, no-store','x-content-type-options':'nosniff'}});
}

const css=`<style>
.af-report{font-variant-numeric:tabular-nums;line-height:1.45}
.af-report h2{font-size:19px;margin:0}
.af-report .sub{font-size:13px;color:#46627c;margin:4px 0 13px}
.af-report .row,.af-report .ranges{display:flex;align-items:center;gap:8px;flex-wrap:wrap;justify-content:space-between}
.af-report .ranges{justify-content:flex-start;gap:5px}
.af-report .row a{font-size:13px;font-weight:700;text-decoration:none;padding:8px 11px;border-radius:9px;color:#07518e;border:1px solid #c8dff3;background:white}
.af-report .row a:hover,.af-report .row [aria-current]{color:white;background:#0666bf;border-color:#0666bf}
.af-report .totals{margin:16px 0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}
.af-report .kpi,.af-report .block{padding:16px;background:white;border:1px solid #d6e6f6;border-radius:14px;box-shadow:0 3px 12px #11376c06}
.af-report .block{margin:14px 0;padding:19px}
.af-report .kpi{display:flex;flex-direction:column;justify-content:space-between;font-size:14px;font-weight:650}
.af-report .kpi b{font-size:clamp(21px,2.3vw,29px);line-height:1.2;margin:6px 0;color:#075aa6;overflow-wrap:anywhere}
.af-report .kpi small{font-size:12px;color:#496783;font-weight:400}
.af-report .amount{background:linear-gradient(120deg,#074ba0,#0575bf);border:0}
.af-report .amount,.af-report .amount b,.af-report .amount small{color:#fff}
.af-report td,.af-report th{text-align:right;white-space:nowrap;padding:11px 9px;font-size:13px}
.af-report td:first-child,.af-report th:first-child{position:sticky;left:0;text-align:left;font-weight:650;background:#fff}
.af-report th:first-child,.af-report th{background:#ebf5ff;color:#1c527e}
.af-report table{overflow:visible}
.af-report .bar{height:5px;background:#e5f2ff;border-radius:4px;min-width:112px;margin-top:4px}
.af-report .bar i{display:block;height:100%;background:#0a8be5;border-radius:inherit}
.af-report .empty{padding:18px 10px;background:#f4f9ff;border-radius:8px;text-align:center;font-size:14px;color:#425f76}
.af-report code{font-size:13px;word-break:break-all;color:#08569b}
.af-report details{font-size:14px;box-shadow:none}
.af-report .scroll,.af-archive{overflow-x:auto}
.af-report .scroll:focus{outline:2px solid #076bd1}
@media(max-width:800px){.af-report .totals{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.af-report .block,.af-report .kpi{padding:12px}.af-report .row a{padding:7px 9px}.af-report td,.af-report th{padding:9px 6px;font-size:12px}}
</style>`;
const box=(label,value,hint,style='')=>`<div class="kpi ${style}">${label}<b>${value}</b><small>${hint}</small></div>`;
const table=(headers,rows,title)=>`<div class="scroll" role="region" tabindex="0" aria-label="${title}"><table>
 <thead><tr>${headers.map(label=>'<th scope="col">'+label+'</th>').join('')}</tr></thead>
 <tbody>${rows.map(values=>'<tr>'+values.map(value=>'<td>'+value+'</td>').join('')+'</tr>').join('')}</tbody></table></div>`;

export async function resultsPanel(req,db){
 const {t,sources,plans,trend,internal,tools}=await data(req,db);
 const canMeasure=t.end_s>t.started_at;
 const measured=n=>canMeasure?num(n):'—';
 const showLaunch=t.end_s<=Date.parse('2027-01-17T20:23:00Z')/1000&&Date.now()<=Date.parse('2027-01-17T20:23:00Z');
 const options=Object.entries(periods).filter(([id])=>id!=='launch'||showLaunch)
  .map(([id,name])=>`<a href="?periodo=${id}"${id===t.period?' aria-current="page"':''}>${name}</a>`).join('');
 const coverage=t.start_s>=t.started_at?'':canMeasure?
  `<p class="note">Visitas, interações e projetos medidos a partir de <strong>${when(t.started_at)}</strong>. Os cadastros e pagamentos cobrem todo o período escolhido.</p>`:
  '<p class="note">Este período é anterior à medição de visitantes e projetos. Os traços indicam dados indisponíveis.</p>';
 const since=internal[0]?.started_at;
 const separated=since<t.end_s;
 const commonHeaders=['Visitantes','Interações¹','Projetos','Cadastros','Tentativas','Vendas','Receita'];
 const cells=r=>[measured(r.visitors),measured(r.engaged),measured(r.projects),num(r.signups),num(r.attempts),num(r.sales),price(r.revenue_cents)];
 const sourceRows=sources.map(r=>[sourceLabel(r)+`<div class="bar"><i style="width:${Math.round(100*r.visitors/Math.max(1,t.visitors))}%"></i></div>`,...cells(r)]);
 const planRows=plans.map(r=>[planNames[r.plan],num(r.attempts),num(r.converted),rate(r),num(r.sales),num(r.renewals),price(r.revenue_cents)]);
 return css+`<section class="af-report" aria-label="Resultados do Estúdio">
 <div class="row"><div class="ranges">${options}</div><a href="/estudio-3d/central/relatorios/resultados.csv?periodo=${t.period}">Baixar CSV ↓</a></div>
 <p class="sub">${when(t.start_s)} até ${when(t.end_s)} · Horário de Brasília</p>
 <div class="totals">
 ${box('Visitantes únicos',measured(t.visitors),measured(t.views)+' aberturas do editor')}
 ${box('Com interação',measured(t.engaged),'Navegadores com toque ou tecla')}
 ${box('Projetos gerados',measured(t.projects),measured(t.generations)+' gerações concluídas')}
 ${box('Novos cadastros',num(t.signups),num(t.verified)+' confirmações de e-mail')}
 ${box('Tentativas',num(t.attempts),'Pedidos iniciados')}
 ${box('Conversão',rate(t),num(t.converted)+' de '+num(t.attempts)+' pedidos pagos')}
 ${box('Novas vendas',num(t.sales),num(t.renewals)+' renovações à parte')}
 ${box('Receita bruta',price(t.revenue_cents),'Vendas e renovações','amount')}
 </div>${coverage}
 <section class="block"><h2>Ferramentas utilizadas</h2>
 <p class="sub">Gerações concluídas por ferramenta no período selecionado. O público não inclui usos identificados da equipe e da conta de teste. Registros antigos ou de versões sem esta medição aparecem como “Sem identificação”.</p>
 ${table(['Ferramenta','Público','Equipe','Conta de teste'],
  [...tools.map(r=>[r.label,measured(r.public),measured(r.admin),measured(r.test)]),
   ['<strong>Total</strong>',...['public','admin','test'].map(segment=>'<strong>'+measured(tools.reduce((sum,r)=>sum+r[segment],0))+'</strong>')]],'Gerações por ferramenta')}
 </section>
 <section class="block"><h2>Uso interno</h2>
 <p class="sub">${separated?`Desde ${when(since)}, o uso da equipe e da conta de teste com sessão ativa fica fora dos totais de visitantes, interações e projetos acima.`:'Neste período ainda não havia separação do uso interno.'}
 ${t.start_s<since?'Os registros anteriores podem incluir testes.':''}
 Visitas sem identificação ficam no público e podem incluir testes sem login.</p>
 ${separated?table(['Grupo','Visitantes','Aberturas','Com interação','Projetos','Gerações'],
  internal.map(r=>[internalNames[r.segment],num(r.visitors),num(r.views),num(r.engaged),num(r.projects),num(r.generations)]),'Atividade interna por grupo'):''}
 </section>
 <section class="block"><h2>De onde vieram os visitantes</h2>
 <p class="sub">As barras mostram a parcela de visitantes em cada canal. Um navegador pode aparecer em mais de um canal.</p>
 ${sources.length?table(['Origem',...commonHeaders],sourceRows,'Resultados por origem'):'<div class="empty">Ainda não há atividade registrada neste período.</div>'}
 <p class="sub">¹ Visitantes que interagiram pelo menos uma vez. A origem é estimada pelo link de campanha ou pelo site de referência.</p>
 </section>
 <section class="block"><h2>Vendas por plano</h2>
 <p class="sub">Mercado Pago em produção · O Pix interno de validação, os estornos e os testes ficam fora dos resultados comerciais.</p>
 ${table(['Plano','Tentativas','Convertidas','Conversão','Vendas','Renovações','Receita'],planRows,'Resultados por plano')}
 <p class="sub">A conversão considera os pedidos iniciados no período e pagos até o fechamento. Vendas e receita seguem a data de confirmação, mesmo para pedidos anteriores.</p></section>
 ${trend.length?`<details><summary>Atividade por dia</summary><p class="sub">Dias com registros no período. Cada dia conta seus próprios visitantes únicos.</p>${table(['Dia',...commonHeaders],trend.map(r=>[dayLabel(r.day),...cells(r)]),'Atividade diária')}</details>`:''}
 <details><summary>Como interpretar os números</summary>
 <p>Visitantes são uma estimativa de navegadores distintos com o editor aberto e visível. Bloqueios de rastreamento, troca de dispositivo e robôs podem afetar a contagem.</p>
 <p>Um projeto corresponde a um rascunho ou projeto salvo por página aberta. Repetir a geração soma gerações, mas não duplica o projeto na mesma página. A prévia automática e as falhas ficam de fora.</p>
 <p>Cadastros e confirmações de e-mail são contados nas respectivas datas. A origem do cadastro ou pedido usa o canal externo mais recente desse navegador em até sete dias. Sem essa informação, usamos a última abertura disponível nesse prazo.</p>
 <p>Uma tentativa corresponde a um pedido registrado. Uma venda é um primeiro pagamento confirmado. A receita é anterior às tarifas. A Stripe permanece no histórico administrativo.</p></details>
 <details><summary>Links para divulgar o Estúdio</summary><p>Copie o endereço do canal para identificar as próximas visitas mesmo quando o aplicativo omitir a origem.</p>
 ${['facebook','instagram','google','whatsapp','telegram'].map(c=>`<p><b>${names[c]}</b><br><code>https://alphafest.com.br/estudio-3d/?utm_source=${c}${c==='telegram'?'&amp;utm_medium=organic':''}&amp;utm_campaign=estudio3d</code></p>`).join('')}</details>
 </section>`;
}
