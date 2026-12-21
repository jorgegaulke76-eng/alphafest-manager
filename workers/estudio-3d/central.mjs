import {customersPage} from './admin-clientes.mjs';
import {traffic,cleanMetrics} from './metricas.mjs';
import {resultsPanel,resultsCSV} from './painel.mjs';
import {studioHeader,headerStyle} from './navegacao.mjs';
// AlphaFest Studio — Central de ajuda e relatorios. Sem serviços pagos extras.
const ROOT='/estudio-3d/central';
const TZ='America/Sao_Paulo';
const COOKIE='afstudio_session';
const txt=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const today=()=>new Date().toLocaleDateString('en-CA',{timeZone:TZ});
const num=n=>Number(n||0).toLocaleString('pt-BR');
const stamp=s=>String(s||'').replace('T',' ').slice(0,19);
const toHex=buffer=>Array.from(new Uint8Array(buffer)).map(v=>v.toString(16).padStart(2,'0')).join('');
const digest=async v=>toHex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(v)));
const cookieValue=req=>(req.headers.get('Cookie')||'').split(';').map(x=>x.trim()).find(x=>x.startsWith(COOKIE+'='))?.slice(COOKIE.length+1)||'';
function sameOrigin(req){
 const host=new URL(req.url).origin;
 const o=req.headers.get('Origin'),r=req.headers.get('Referer'),f=req.headers.get('Sec-Fetch-Site');
 if(f==='cross-site')return false;
 if(f==='same-origin')return true;
 if(o)return o===host;
 try{return !!r&&new URL(r).origin===host}catch{return false}
}
const html=(title,body,status=200)=>new Response('<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+txt(title)+' — AlphaFest 3D</title><style>:root{--blue:#076bd1;--ink:#15334f;--soft:#edf7ff;--line:#dceafa;--green:#0b8a55}*{box-sizing:border-box}body{margin:0;background:#f3f8fd;color:var(--ink);font:15px/1.55 Inter,Arial,Helvetica,sans-serif}header{color:#075ea8;padding:24px 0 0}main,header .in,footer .in{max-width:1060px;margin:auto;padding:0 20px}header h1{font-size:27px;line-height:1.2;margin:8px 0}header p{opacity:.93;margin:0}nav{display:flex;gap:16px;flex-wrap:wrap;margin-top:14px}header nav a{color:#075ea8;font-weight:700;text-decoration:none}main{padding-top:26px;padding-bottom:45px}h2{font-size:21px}h3{font-size:16px;margin:5px 0}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}.card,details,form.box{background:#fff;border:1px solid var(--line);border-radius:13px;padding:17px;box-shadow:0 3px 14px #074b8911}.card small,.muted{color:#59748b}.card strong{font-size:27px;color:#0863b7;display:block}details{margin:9px 0}summary{font-weight:700;cursor:pointer}details p{margin:10px 0 0}label{display:block;font-weight:650;margin:12px 0 3px}input,select,textarea{width:100%;border:1px solid #aecbe5;border-radius:8px;padding:11px;font:inherit;background:#fff}textarea{min-height:100px;resize:vertical}button,.btn{border:0;background:#086bc7;color:#fff;border-radius:9px;padding:11px 18px;cursor:pointer;font:700 14px system-ui;text-decoration:none;display:inline-block;margin-top:12px}.secondary{background:#e8f4ff;color:#095b9e}.note{border-left:3px solid var(--blue);background:#eaf6ff;padding:12px 15px;margin:15px 0;border-radius:8px}.success{background:#e9faf1;border-color:#18a668}table{border-collapse:collapse;width:100%;background:white;border-radius:12px;overflow:hidden}td,th{padding:10px;text-align:left;border-bottom:1px solid #e4edf6;font-size:13px}th{background:#e9f5ff}footer{border-top:1px solid #dde8f3;padding:20px;color:#667f98}.split{display:grid;grid-template-columns:1.2fr 1fr;gap:25px}.hidden{display:none}@media(max-width:720px){.split{grid-template-columns:1fr}header h1{font-size:24px}}a{color:#086bc7}</style>'+headerStyle+'</head><body>'+studioHeader(title==='Relatórios do Estúdio 3D'?'Relatórios':'Ajuda')+'<header><div class="in"><h1>'+txt(title)+'</h1>'+(title==='Relatórios do Estúdio 3D'?'':'<nav><a href="'+ROOT+'/relatorios/">Relatórios</a></nav>')+'</div></header><main>'+body+'</main><footer><div class="in">AlphaFest • <a href="https://wa.me/5511974225044" rel="noopener noreferrer" target="_blank">Suporte pelo WhatsApp</a></div></footer></body></html>',{status,headers:{'content-type':'text/html; charset=utf-8','cache-control':'private, no-store, max-age=0','x-content-type-options':'nosniff','referrer-policy':'strict-origin-when-cross-origin','x-frame-options':'DENY','content-security-policy':"default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"}});
async function admin(req,env){
 const raw=cookieValue(req);
 if(!/^[a-f0-9]{64}$/.test(raw))return false;
 const h=await digest(raw);
 const row=await env.STUDIO_DB.prepare("SELECT u.id FROM studio_sessions s JOIN studio_users u ON u.id=s.user_id JOIN studio_admins a ON a.user_id=u.id WHERE s.session_hash=? AND s.expires_at>unixepoch('now') AND u.email_verified_at IS NOT NULL LIMIT 1").bind(h).first();
 return !!row;
}
async function bump(env,kind){
 try{await env.STUDIO_DB.prepare("INSERT INTO studio_usage_daily(day,event_type,total) VALUES(?,?,1) ON CONFLICT(day,event_type) DO UPDATE SET total=total+1").bind(today(),kind).run()}catch(e){console.error('studio-central-counter-error',e?.name||'unknown')}
}
function help(req){
 const ok=new URL(req.url).searchParams.get('enviado')==='1';
 const questions=[
 ['O que é o Estúdio 3D AlphaFest?','É uma ferramenta online para criar e personalizar modelos disponíveis no editor, com acesso direto pelo navegador.'],
 ['Posso experimentar gratuitamente?','Você pode acessar o Estúdio e conhecer a interface. Os downloads dos arquivos dependem de um plano habilitado.'],
 ['Como personalizar a escrita na termomoldagem?','Em Nome, selecione uma das 24 fontes ou abra Fontes do computador. Autorize a leitura das fontes instaladas em um navegador compatível ou escolha um arquivo TTF ou OTF. Ajuste o estilo, a intensidade, o espaçamento e a altura do nome em milímetros. Para preencher a área disponível, ative Ajustar nome à placa. Confira a altura gravada na prévia.'],
 ['Como criar um enfeite termomoldado?','Abra Termomoldagem e escolha Nome ou Imagem ou SVG. Para seguir a silhueta da arte, abra Essencial e escolha Contorno da imagem em Formato do enfeite. Ajuste a borda de 1 a 6 mm e o furo opcional. A vista Curva simula a dobra. Imprima a placa plana e, se desejar, o par de moldes. Para o projeto avulso, finalize a arte ou o nome, a fonte, o estilo, a intensidade e o espaçamento antes de comprar. Você pode ajustar a curvatura e as medidas depois.'],
 ['Posso usar o mesmo molde para a frente e o verso?','Sim. No Duplo 3D, se o contorno coincidir ao espelhar, use o mesmo macho e a mesma fêmea vazada nas duas etapas. Veja Encaixe e 2º encaixe na prévia. Em desenhos assimétricos o Estúdio mantém dois berços para alinhar as metades. A profundidade automática busca 27% da maior medida do contorno por lado. Desative essa opção em Essencial para ajustar em milímetros. O limite inicial de altura da fêmea é 30 mm. O relevo do macho acompanha a profundidade útil da fêmea, descontando a espessura da placa, a folga e 2 mm livres até a mesa. A base do macho fica fora do encaixe. O relevo acompanha o desenho e diminui nas áreas estreitas. A borda de apoio e as abas das presilhas ficam planas. Para dar mais espaço a detalhes finos, aumente o tamanho ou a borda da arte. Confira as medidas em Como o macho se ajusta à fêmea, abaixo da prévia. Em Essencial, ajuste Altura máxima da fêmea e gere o conjunto completo novamente. Faça uma prova de moldagem antes de produzir em série.'],
 ['Como imprimir as placas do enfeite em tela?','Em Duplo 3D, ative Tela no 3MF em Essencial e escolha a densidade do giroide de 10% a 50%. O padrão é 25%. Valores maiores fecham mais a tela. A prévia se atualiza após o ajuste. O 3MF guarda a densidade nas duas placas. Abra o 3MF como projeto no Bambu Studio ou PrusaSlicer, com os objetos separados. No Estúdio, veja a simulação da tela em Frente e Verso e gire o enfeite moldado em Fechado. O tamanho das aberturas pode variar com o bico, as camadas e a moldagem. Confira os fios na prévia do fatiador. Para STL ou se o fatiador ignorar os ajustes, selecione somente a frente e o verso e use 2 paredes, preenchimento giroide (Gyroid) na porcentagem escolhida, 0 camadas sólidas de topo e 0 de fundo. Zere as respectivas espessuras mínimas, se houver. Confira na prévia fatiada se há aberturas e teste o encaixe após moldar. Use o perfil normal nos moldes e nas presilhas.'],
 ['Como fechar um enfeite duplo com três presilhas?','Em Termomoldagem, escolha Duplo 3D e envie a imagem ou o SVG. Em Essencial, confira o contorno e a posição das presilhas. O Estúdio distribui os encaixes em torno da borda e espelha a outra metade, inclusive a gravação. Clique em Gerar modelos. Confira as medidas e faça uma prova a frio com as gravações para baixo. Se aparecer um único berço, molde a frente e depois o verso no mesmo par. Se houver dois, posicione a frente à direita e o verso à esquerda. Preserve a borda plana durante a moldagem. Depois de esfriar, una as bordas com as cavidades para dentro e deslize as presilhas até as travas encaixarem nas janelas. A alça opcional fica na primeira presilha. Teste a retenção antes de pendurar. Mantenha as peças pequenas longe de crianças.'],
 ['Que material usar nos moldes de termomoldagem?','Use PETG no mínimo. PLA é proibido nos moldes. Confira a temperatura e a resistência sob pressão indicadas pelo fabricante. Na vista Encaixe, confira o posicionamento da placa na fêmea. Faça uma prova a frio e uma impressão de teste antes de produzir em série.'],
 ['Como criar um chaveiro com nome?','Escolha Chaveiro com nome. Na aba Nome, escolha fonte, estilo, espaçamento e formato. Na aba Argola, ajuste o lado, o furo, a parede da alça e a espessura da base. Use o diâmetro do arame com uma pequena folga. Confira o resultado em Gerar modelos. Imprima com as letras para cima e teste a argola antes de fazer várias peças.'],
 ['Como ajustar a etiqueta para lápis ou caneta?','Abra Etiqueta para lápis. Em Nome, escreva o texto e escolha a fonte. Em Encaixe, meça o diâmetro da parte redonda ou a distância entre duas faces opostas da parte sextavada. A folga total é somada uma vez. Para um furo exato de 8 mm, use 8 mm e folga zero. Escolha as cores, gere a peça e imprima uma unidade para conferir o ajuste.'],
 ['Como usar as cores da miniatura na impressão?','Abra Miniaturas e clique em Cores. Toque na amostra de cada parte ou escolha a paleta Azul, Rosa ou Verde. A prévia muda na hora. O arquivo 3MF guarda os materiais de referência. Alguns fatiadores ignoram as cores ou exigem que você associe cada cor a um filamento. Para trocar o filamento por camada, confira no fatiador onde o relevo começa. Imprima a base separadamente se necessário. Os STLs, inclusive no ZIP, guardam apenas a geometria.'],
 ['Como criar uma miniatura em relevo?','Escolha Miniaturas e envie uma imagem com bom contraste ou um SVG. Em Essencial, ajuste a altura da arte, o contorno e o relevo. Desative Incluir base de encaixe para fazer uma peça de verso plano. Clique em Gerar modelos e confira as medidas finais. A altura da arte é medida sem o contorno e a base.'],
 ['Como imprimir e montar a miniatura?','Na aba Base, escolha o formato e a folga por lado. Com a base ativada, a prévia Montada mostra o resultado e Impressão 3D mostra as duas peças separadas. Imprima a miniatura deitada com o relevo para cima e a base com a abertura para cima. Encaixe a lingueta sem forçar. Se o encaixe ficar apertado, aumente a folga. Na aba Cores, escolha os tons da placa, do relevo e da base. Salve o projeto para guardar suas escolhas.'],
 ['Como criar uma forma para silicone?','No editor, escolha Forma para silicone e envie uma imagem ou um SVG. Selecione Forma com paredes para fazer cavidades no silicone. Defina o tamanho e a altura da arte, as linhas e as colunas. Em Estrutura, ajuste a base, a margem, as paredes e a espessura do fundo de silicone. Gere os modelos e confira as duas prévias.'],
 ['Qual a diferença entre a forma e a matriz positiva?','A forma tem paredes para conter o silicone. A matriz positiva imprime a arte em relevo sem paredes, para usar numa caixa à parte. Desative a base plana para imprimir só a arte se todos os traços estiverem unidos.'],
 ['Quanto silicone devo usar?','A estimativa em mL desconta o volume dos relevos e deixa 1,5 mm livres no topo da forma. A aba Silicone simula o molde depois de virado. O arquivo para impressão contém a forma. Confira a vedação e a compatibilidade dos materiais e siga as instruções do fabricante.'],
 ['Como faço um ejetor de brigadeiro?','No editor, escolha Ejetor de brigadeiro e envie uma arte com contorno definido. Ajuste o tamanho do aplique e a altura da marca. Clique em Gerar modelos. Confira o cortador, o êmbolo e a haste na prévia. Veja as instruções em Montagem e uso. Faça um teste de encaixe antes de usar.'],
 ['Como montar o ejetor?','Passe a haste pela guia do cortador e encaixe o pino quadrado no verso do êmbolo. Puxe a haste antes de cortar. Pressione para marcar e soltar o aplique. A folga por lado regula o deslizamento, e a folga do pino regula a fixação. Para contato com alimentos, use um processo e material adequados.'],
 ['Quais arquivos posso baixar?','O plano Studio permite baixar peças em STL, todos os STLs em ZIP e o projeto em 3MF.'],
 ['O arquivo 3MF é oferecido?','Sim. Entre com a conta que tem acesso Studio, gere os modelos e selecione Baixar arquivos e depois Baixar projeto em 3MF.'],
 ['Como uso o projeto avulso?','Salve o projeto no editor antes da compra. Em Planos, escolha Avulso, entre na sua conta e selecione a arte salva. Após a aprovação, abra Meus projetos no mesmo navegador. Por 24 horas você pode ajustar medidas e configurações e baixar novamente em STL, ZIP e 3MF. A licença vale para a arte escolhida. Não apague os dados do navegador.'],
 ['Quais são os planos?','O projeto avulso custa R$ 9,90 por 24 horas, sem renovação. O passe Semanal custa R$ 14,90 por 7 dias, sem renovação. O Mensal custa R$ 39,90 por mês e o Anual custa R$ 399,00 por ano, com renovação automática. Confira os planos disponíveis em Planos Studio.'],
 ['Como faço para cancelar um plano?','Acesse Minha conta e Gerenciar plano. Para assinaturas do Mercado Pago, selecione Cancelar renovação automática. O acesso continua até o fim do período pago. Para a Stripe, use o portal da assinatura.'],
 ['Esqueci minha senha. O que faço?','Acesse Minha conta e depois Recuperar senha. Um código enviado por e-mail permite criar uma nova senha.'],
 ['O arquivo não baixou. E agora?','Confira sua conexão, o plano e a sessão no Estúdio. Se continuar, descreva o problema abaixo ou fale com o suporte pelo WhatsApp.']
 ];
 const faq=questions.map(([q,a])=>'<details><summary>'+txt(q)+'</summary><p>'+txt(a)+'</p></details>').join('');
 const topics=['Dúvida sobre ferramentas','Problema no download','Planos e assinaturas','Acesso ou senha','Sugestão de melhoria','Outros'];
 const choices=topics.map(t=>'<option>'+txt(t)+'</option>').join('');
 return html('Central de ajuda e dúvidas',(ok?'<div class="note success"><strong>Mensagem recebida!</strong> Sua dúvida entrou para análise da AlphaFest. Para retorno imediato, use o WhatsApp.</div>':'')+'<div class="split"><section><h2>Perguntas frequentes</h2><p class="muted">Respostas rápidas sobre modelos, planos e arquivos.</p>'+faq+'<p><a class="btn secondary" href="/estudio-3d/conta/recuperar/">Recuperar acesso</a></p></section><section><h2>Envie sua dúvida</h2><p class="muted">A mensagem é registrada na Central. Não envie senhas ou informações de cartão.</p><form class="box" method="post" action="'+ROOT+'/perguntar/"><label for="tema">Assunto</label><select id="tema" name="topic" required>'+choices+'</select><label for="nome">Nome</label><input id="nome" name="name" minlength="2" maxlength="80" required placeholder="Seu nome"><label for="contato">E-mail ou WhatsApp (opcional)</label><input id="contato" name="contact" maxlength="150" placeholder="Para responder sua mensagem"><label for="msg">Sua pergunta</label><textarea id="msg" name="message" minlength="10" maxlength="2000" required placeholder="Conte como podemos ajudar"></textarea><div class="hidden" aria-hidden="true"><label for="website">Website</label><input id="website" name="website" autocomplete="off" tabindex="-1"></div><label style="font-weight:normal"><input type="checkbox" name="consent" value="yes" required style="width:auto"> Autorizo a AlphaFest a usar estes dados apenas para responder a esta solicitação.</label><button type="submit">Enviar pergunta</button></form><p><a class="btn secondary" target="_blank" rel="noopener noreferrer" href="https://wa.me/5511974225044?text=Ol%C3%A1%2C%20tenho%20uma%20d%C3%BAvida%20sobre%20o%20Est%C3%BAdio%203D.">Perguntar pelo WhatsApp</a></p></section></div>');
}
async function question(req,env){
 if(!sameOrigin(req))return html('Solicitação bloqueada','<p>Abra a Central de Ajuda e tente novamente.</p>',403);
 const length=Number(req.headers.get('content-length')||0);
 if(length>8500)return html('Mensagem extensa','<p>Reduza o texto para até 2.000 caracteres.</p>',413);
 let form;try{form=await req.formData()}catch{return html('Erro no formulário','<p>Atualize a página e tente novamente.</p>',400)}
 if(form.get('website'))return Response.redirect(new URL(ROOT+'/ajuda/?enviado=1',req.url),303);
 const topics=new Set(['Dúvida sobre ferramentas','Problema no download','Planos e assinaturas','Acesso ou senha','Sugestão de melhoria','Outros']);
 const topic=String(form.get('topic')||''),name=String(form.get('name')||'').trim(),contact=String(form.get('contact')||'').trim(),message=String(form.get('message')||'').trim();
 if(!topics.has(topic)||name.length<2||name.length>80||contact.length>150||message.length<10||message.length>2000||form.get('consent')!=='yes')return html('Dados inválidos','<p>Preencha os campos obrigatórios e confirme a autorização para contato.</p><p><a href="'+ROOT+'/ajuda/">Voltar</a></p>',400);
 const ip=req.headers.get('CF-Connecting-IP')||'unknown',ua=(req.headers.get('User-Agent')||'').slice(0,120);
 const key=await digest('af-studio-help|'+today()+'|'+ip+'|'+ua);
 const up=await env.STUDIO_DB.prepare("INSERT INTO studio_question_limits(day,fingerprint,count) VALUES(?,?,1) ON CONFLICT(day,fingerprint) DO UPDATE SET count=count+1 RETURNING count").bind(today(),key).first();
 if(!up||up.count>5)return html('Limite diário atingido','<p>Use o WhatsApp para entrar em contato com nosso suporte.</p>',429);
 await env.STUDIO_DB.prepare('INSERT INTO studio_questions(id,topic,name,message,contact) VALUES(?,?,?,?,?)').bind(crypto.randomUUID(),topic,name,message,contact||null).run();
 return Response.redirect(new URL(ROOT+'/ajuda/?enviado=1',req.url),303);
}
const card=(name,value,sub='')=>'<div class="card"><small>'+txt(name)+'</small><strong>'+num(value)+'</strong><small>'+txt(sub)+'</small></div>';

async function studioMember(req,env){
 const raw=cookieValue(req);if(!/^[a-f0-9]{64}$/.test(raw))return null;
 const h=await digest(raw);
 return await env.STUDIO_DB.prepare("SELECT u.id,CASE WHEN e.access_level='lifetime' AND e.revoked_at IS NULL THEN 'lifetime' WHEN EXISTS(SELECT 1 FROM studio_subscriptions s JOIN studio_price_map pm ON pm.stripe_price_id=s.stripe_price_id AND pm.active=1 WHERE s.user_id=u.id AND s.status IN ('active','trialing') AND s.current_period_end IS NOT NULL AND unixepoch(s.current_period_end)>unixepoch('now')) OR EXISTS(SELECT 1 FROM studio_weekly_passes p WHERE p.user_id=u.id AND p.status='active' AND p.expires_at>unixepoch('now')) OR EXISTS(SELECT 1 FROM studio_mp_valid_access mp WHERE mp.user_id=u.id) OR EXISTS(SELECT 1 FROM studio_mp_project_access WHERE user_id=u.id) THEN 'paid' ELSE 'free' END AS segment FROM studio_sessions ss JOIN studio_users u ON u.id=ss.user_id LEFT JOIN studio_entitlements e ON e.user_id=u.id WHERE ss.session_hash=? AND ss.expires_at>unixepoch('now') AND u.email_verified_at IS NOT NULL LIMIT 1").bind(h).first();
}
async function editorActivity(req,env,ctx){
 const deny=()=>new Response(null,{status:403,headers:{'cache-control':'no-store'}});
 if(!sameOrigin(req))return deny();
 if(!String(req.headers.get('content-type')||'').includes('application/x-www-form-urlencoded'))return new Response(null,{status:415});
 if(Number(req.headers.get('content-length')||0)>512)return new Response(null,{status:413});
 const reader=req.body?.getReader();if(!reader)return new Response(null,{status:400});
 const chunks=[];let total=0;
 while(true){const part=await reader.read();if(part.done)break;total+=part.value.byteLength;if(total>512){reader.cancel().catch(()=>{});return new Response(null,{status:413})}chunks.push(part.value)}
 const bytes=new Uint8Array(total);let offset=0;for(const chunk of chunks){bytes.set(chunk,offset);offset+=chunk.length}
 const params=new URLSearchParams(new TextDecoder().decode(bytes));
 const action=params.get('event')||'';
 if(['open','engaged','generated'].includes(action))return traffic(req,env,params,ctx);
 if(!['generate_click','export_stl_click','export_zip_click'].includes(action))return new Response(null,{status:400});
 const member=await studioMember(req,env);
 if(!member)return new Response(null,{status:204,headers:{'cache-control':'no-store'}});
 if(action!=='generate_click'&&member.segment==='free')return new Response(null,{status:204,headers:{'cache-control':'no-store'}});
 const day=today();
 const lim=await env.STUDIO_DB.prepare("INSERT INTO studio_activity_limits(day,user_id,total) VALUES(?,?,1) ON CONFLICT(day,user_id) DO UPDATE SET total=total+1 RETURNING total").bind(day,member.id).first();
 if(!lim||lim.total>300)return new Response(null,{status:429,headers:{'cache-control':'no-store'}});
 await env.STUDIO_DB.prepare("INSERT INTO studio_editor_actions(day,event_type,segment,total) VALUES(?,?,?,1) ON CONFLICT(day,event_type,segment) DO UPDATE SET total=total+1").bind(day,action,member.segment).run();
 return new Response(null,{status:204,headers:{'cache-control':'no-store'}});
}
async function exportCSV(env){
 const sql="SELECT d.day,SUM(CASE WHEN d.event_type='studio_visit' THEN d.total ELSE 0 END) AS studio_views,SUM(CASE WHEN d.event_type='help_visit' THEN d.total ELSE 0 END) AS help_views,(SELECT COALESCE(SUM(s.total),0) FROM studio_visit_segments s WHERE s.day=d.day AND s.segment IN ('paid','lifetime')) AS paid_views,(SELECT COUNT(*) FROM studio_daily_members m WHERE m.day=d.day) AS logged_users,(SELECT COALESCE(SUM(a.total),0) FROM studio_editor_actions a WHERE a.day=d.day AND a.event_type='generate_click') AS generate_clicks,(SELECT COALESCE(SUM(a.total),0) FROM studio_editor_actions a WHERE a.day=d.day AND a.event_type='export_stl_click') AS stl_clicks,(SELECT COALESCE(SUM(a.total),0) FROM studio_editor_actions a WHERE a.day=d.day AND a.event_type='export_zip_click') AS zip_clicks FROM studio_usage_daily d GROUP BY d.day ORDER BY d.day DESC LIMIT 365";
 const r=await env.STUDIO_DB.prepare(sql).all();
 const fields=['day','studio_views','help_views','paid_views','logged_users','generate_clicks','stl_clicks','zip_clicks'];
 const safe=v=>{let s=String(v??'');if(/^[=+\-@\t\r]/.test(s))s="'"+s;return '"'+s.replace(/"/g,'""')+'"'};
 const csv='\ufeff'+[fields.map(safe).join(';'),...(r.results||[]).map(row=>fields.map(k=>safe(row[k])).join(';'))].join('\r\n')+'\r\n';
 return new Response(csv,{status:200,headers:{'content-type':'text/csv; charset=utf-8','content-disposition':'attachment; filename="alphafest-estudio-relatorio.csv"','cache-control':'private, no-store','x-content-type-options':'nosniff'}});
}
function contactLink(contact){
 const raw=String(contact||'').trim();
 if(/^[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+$/.test(raw))return '<a href="mailto:'+encodeURIComponent(raw)+'?subject=D%C3%BAvida%20Est%C3%BAdio%203D">Responder por e-mail</a>';
 const digits=raw.replace(/\D/g,'');
 if(/^(?:55)?\d{10,11}$/.test(digits)){const phone=digits.startsWith('55')&&digits.length>=12?digits:'55'+digits;return '<a target="_blank" rel="noopener noreferrer" href="https://wa.me/'+phone+'">Responder pelo WhatsApp</a>'}
 return '';
}

async function dashboard(env,req){
 const sql=`SELECT
   (SELECT COUNT(*) FROM studio_users) users,
   (SELECT COUNT(*) FROM studio_users WHERE email_verified_at IS NOT NULL) verified,
   (SELECT COUNT(*) FROM studio_entitlements WHERE access_level='lifetime' AND revoked_at IS NULL) lifetime,
   (SELECT COUNT(*) FROM (
     SELECT user_id FROM studio_subscriptions WHERE status='active' AND unixepoch(current_period_end)>unixepoch('now')
     UNION SELECT user_id FROM studio_mp_valid_access WHERE plan IN ('monthly','annual')
   )) subscriptions_active,
   (SELECT COUNT(DISTINCT user_id) FROM studio_subscriptions WHERE status='trialing' AND unixepoch(current_period_end)>unixepoch('now')) trials,
   (SELECT COUNT(*) FROM (
     SELECT user_id FROM studio_weekly_passes WHERE status='active' AND expires_at>unixepoch('now')
     UNION SELECT user_id FROM studio_mp_valid_access WHERE plan='weekly'
   )) weekly_active,
   (SELECT COUNT(*) FROM studio_mp_project_access) project_active,
   (SELECT COUNT(*) FROM studio_mp_project_orders WHERE status='approved') +
   (SELECT COUNT(*) FROM studio_checkout_sessions WHERE payment_status='paid') +
   (SELECT COUNT(DISTINCT l.reference) FROM studio_mp_payment_links l
     JOIN studio_mp_payments p USING(provider_payment_id)
     WHERE l.terminal=0 AND p.live_mode=1 AND p.provider_status='approved' AND p.refunded_at IS NULL) paid_checkouts,
   (SELECT COUNT(*) FROM studio_sessions WHERE expires_at>unixepoch('now')) active_sessions,
   (SELECT COUNT(*) FROM studio_questions WHERE status='new') open_questions,
   (SELECT COUNT(*) FROM studio_questions) total_questions,
   (EXISTS(SELECT 1 FROM studio_billing_config WHERE id=1 AND checkout_enabled=1)
    OR EXISTS(SELECT 1 FROM studio_mp_merchant_config WHERE application_id='3748340846476421'
     AND seller_id='188552618' AND checkout_enabled=1 AND settlement_enabled=1)) checkout_enabled`;
 const totals=await env.STUDIO_DB.prepare(sql).first();
 const stats=await env.STUDIO_DB.prepare("SELECT (SELECT COALESCE(SUM(total),0) FROM studio_usage_daily WHERE event_type='studio_visit') AS visits_total,(SELECT COALESCE(SUM(total),0) FROM studio_usage_daily WHERE event_type='help_visit') AS help_total,(SELECT COALESCE(SUM(total),0) FROM studio_visit_segments WHERE segment='paid') AS paid_visits,(SELECT COALESCE(SUM(total),0) FROM studio_visit_segments WHERE segment='lifetime') AS lifetime_visits,(SELECT COUNT(DISTINCT user_id) FROM studio_daily_members) AS distinct_members,(SELECT COUNT(DISTINCT user_id) FROM studio_daily_members WHERE segment IN ('paid','lifetime')) AS distinct_members_paid,(SELECT COALESCE(SUM(total),0) FROM studio_editor_actions WHERE event_type='generate_click') AS generated_clicks,(SELECT COALESCE(SUM(total),0) FROM studio_editor_actions WHERE event_type='export_stl_click') AS stl_clicks,(SELECT COALESCE(SUM(total),0) FROM studio_editor_actions WHERE event_type='export_zip_click') AS zip_clicks").first();
 const v=await env.STUDIO_DB.prepare("SELECT d.day,SUM(CASE WHEN d.event_type='studio_visit' THEN d.total ELSE 0 END) AS studio_views,SUM(CASE WHEN d.event_type='help_visit' THEN d.total ELSE 0 END) AS help_views,(SELECT COALESCE(SUM(s.total),0) FROM studio_visit_segments s WHERE s.day=d.day AND s.segment IN ('paid','lifetime')) AS paid_views,(SELECT COUNT(*) FROM studio_daily_members m WHERE m.day=d.day) AS logged_members,(SELECT COALESCE(SUM(a.total),0) FROM studio_editor_actions a WHERE a.day=d.day AND a.event_type='generate_click') AS generate_clicks,(SELECT COALESCE(SUM(a.total),0) FROM studio_editor_actions a WHERE a.day=d.day AND a.event_type='export_stl_click') AS stl_clicks,(SELECT COALESCE(SUM(a.total),0) FROM studio_editor_actions a WHERE a.day=d.day AND a.event_type='export_zip_click') AS zip_clicks FROM studio_usage_daily d GROUP BY d.day ORDER BY d.day DESC LIMIT 30").all();
 const support=await env.STUDIO_DB.prepare("SELECT id,topic,name,message,contact,status,created_at FROM studio_questions WHERE status='new' ORDER BY created_at DESC LIMIT 4").all();
 let testing={checkout_paid:0,subscriptions_total:0,passes:0,events:0,refunded:0,canceled:0};
 let testError=false;
 try{testing=await env.STUDIO_TEST_DB.prepare("SELECT (SELECT COUNT(*) FROM studio_checkout_sessions WHERE payment_status='paid') checkout_paid,(SELECT COUNT(*) FROM studio_subscriptions) subscriptions_total,(SELECT COUNT(*) FROM studio_weekly_passes) passes,(SELECT COUNT(*) FROM studio_stripe_events) events,(SELECT COUNT(*) FROM studio_weekly_passes WHERE status='refunded') refunded,(SELECT COUNT(*) FROM studio_stripe_events WHERE event_type='customer.subscription.deleted') canceled").first()||testing}catch{testError=true}
 const counts='<h2>Histórico completo, incluindo a compra de validação</h2><div class="cards">'+card('Aberturas do Estúdio',stats.visits_total,'Aberturas de páginas desde o início da coleta')+card('Visitas de planos pagos',Number(stats.paid_visits||0)+Number(stats.lifetime_visits||0),'Contas logadas, inclusive vitalícias')+card('Contas distintas ativas',stats.distinct_members,'Identificadas desde o início da coleta')+card('Contas pagas que acessaram',stats.distinct_members_paid,'Inclui acesso vitalício')+card('Contas cadastradas',totals.users)+card('Contas verificadas',totals.verified)+card('Sessões conectadas',totals.active_sessions,'Sessões válidas, não usuários únicos')+card('Acessos vitalícios',totals.lifetime)+card('Assinantes mensais/anuais',totals.subscriptions_active)+card('Projetos avulsos ativos',totals.project_active)+card('Passes semanais ativos',totals.weekly_active)+card('Períodos experimentais',totals.trials)+card('Checkouts pagos',totals.paid_checkouts)+card('Perguntas pendentes',totals.open_questions)+'</div><h2>Uso do editor 3D</h2><div class="cards">'+card('Cliques em Gerar modelos',stats.generated_clicks)+card('Pedidos de STL',stats.stl_clicks)+card('Pedidos de ZIP',stats.zip_clicks)+'</div><p class="muted">Interações de contas logadas, registradas a partir desta atualização. Cliques não comprovam geração concluída ou download finalizado. Ações de visitantes anônimos não entram nessa contagem.</p>';
 const delivered=await env.STUDIO_DB.prepare(`
  SELECT COALESCE(SUM(CASE WHEN format='stl' THEN total ELSE 0 END),0) AS stl,
   COALESCE(SUM(CASE WHEN format='zip' THEN total ELSE 0 END),0) AS zip,
   (SELECT COALESCE(SUM(total),0) FROM studio_3mf_deliveries) AS projects
  FROM studio_export_deliveries
 `).first();
 const serverBlock='<h2>Arquivos gerados pelo servidor</h2><div class="cards">'+card('3MF',delivered.projects)+card('STL',delivered.stl)+card('ZIP',delivered.zip)+'</div><p class="muted">Respostas de download autorizadas pela API. Os desenhos são processados em memória. <a href="/estudio-3d/?af_export=server">Abrir o modo piloto para STL e ZIP</a>.</p>';
 const test='<h2>Homologação — Stripe Sandbox</h2><p class="muted">Estas movimentações são testes, não receita de vendas reais.</p><div class="cards">'+card('Pagamentos simulados',testing.checkout_paid)+card('Assinaturas de teste',testing.subscriptions_total)+card('Passes de teste',testing.passes)+card('Eventos de teste',testing.events)+card('Reembolsos de teste',testing.refunded)+card('Cancelamentos testados',testing.canceled)+'</div>'+(testError?'<p class="note">Leitura da base de testes indisponível.</p>':'');
 const checks=await env.STUDIO_DB.prepare("SELECT COUNT(*) AS total,SUM(CASE WHEN result='aprovado' THEN 1 ELSE 0 END) AS passed,SUM(CASE WHEN result='pendente' THEN 1 ELSE 0 END) AS pending,SUM(CASE WHEN result='falhou' THEN 1 ELSE 0 END) AS failed FROM studio_qa_checks").first();
 const qaBlock='<h2>Registro de testes do projeto</h2><div class="cards">'+card('Testes registrados',checks.total)+card('Aprovados',checks.passed)+card('Pendentes',checks.pending)+card('Falharam',checks.failed)+'</div><p><a class="btn secondary" href="'+ROOT+'/testes/">Ver e registrar testes</a></p><p class="muted">Registros manuais e verificações históricas do projeto, separados das interações do editor.</p>';
 const launchBlock='<h2>Pagamentos e acesso</h2><p>Os totais de passes e assinaturas incluem o Mercado Pago e a Stripe. Cada contratação paga conta uma vez, mesmo após renovações.</p><p><a class="btn secondary" href="/estudio-3d/pagamentos/planos/">Ver planos</a> <a class="btn secondary" href="/estudio-3d/api/admin/mail-status">Diagnóstico de e-mail</a></p>';
 const history='<h2>Atividade diária</h2><p class="muted">Últimos 30 dias com registros. Visitas são aberturas de página, não visitantes únicos. Não há histórico anterior à instalação.</p><p><a class="btn secondary" href="'+ROOT+'/relatorios/exportar.csv">Baixar relatório CSV (até 365 dias)</a></p><div style="overflow:auto"><table><thead><tr><th>Dia</th><th>Estúdio</th><th>Ajuda</th><th>Visitas pagas*</th><th>Contas logadas</th><th>Gerar</th><th>STL</th><th>ZIP</th></tr></thead><tbody>'+((v.results||[]).length?(v.results||[]).map(r=>'<tr><td>'+txt(r.day)+'</td><td>'+num(r.studio_views)+'</td><td>'+num(r.help_views)+'</td><td>'+num(r.paid_views)+'</td><td>'+num(r.logged_members)+'</td><td>'+num(r.generate_clicks)+'</td><td>'+num(r.stl_clicks)+'</td><td>'+num(r.zip_clicks)+'</td></tr>').join(''):'<tr><td colspan="8">A coleta começa após a publicação.</td></tr>')+'</tbody></table></div><p class="muted">*Visitas de contas com plano ativo ou vitalício.</p>';
 const pending='<h2>Últimas dúvidas</h2>'+(support.results?.length?support.results.map(r=>'<div class="card"><small>'+txt(r.topic)+' • '+txt(stamp(r.created_at))+'</small><h3>'+txt(r.name)+'</h3><p>'+txt(r.message).slice(0,360)+'</p></div>').join(''):'<p class="muted">Nenhuma pergunta pendente.</p>')+'<a class="btn" href="'+ROOT+'/perguntas/">Ver todas as dúvidas</a>';
 const panel=await resultsPanel(req,env.STUDIO_DB).catch(()=>'<p class="note">Não foi possível carregar os resultados comerciais. Tente novamente em instantes.</p>');
 return html('Relatórios do Estúdio 3D','<p><a class="btn" href="'+ROOT+'/clientes/">Clientes e cadastros</a></p>'+panel+'<details><summary>Histórico administrativo, entregas e testes</summary><div class="af-archive">'+'<div class="note"><strong>Área administrativa</strong> • Produção: '+(totals.checkout_enabled?'Cobranças habilitadas':'Cobranças desativadas')+'. Dados reais e sandbox apresentados separadamente.</div>'+counts+serverBlock+test+qaBlock+launchBlock+history+'</div></details>'+pending);
}
async function questions(env){
 const r=await env.STUDIO_DB.prepare("SELECT id,topic,name,message,contact,status,created_at,answered_at,answer_text FROM studio_questions ORDER BY CASE WHEN status='new' THEN 0 ELSE 1 END,created_at DESC LIMIT 100").all();
 const cards=(r.results||[]).map(q=>'<div class="card" style="margin:12px 0"><small>'+txt(q.created_at)+' • '+txt(q.topic)+' • '+(q.status==='new'?'Pendente':'Respondida')+'</small><h3>'+txt(q.name)+'</h3><p>'+txt(q.message)+'</p>'+(q.contact?'<p><strong>Contato:</strong> '+txt(q.contact)+'</p><p>'+contactLink(q.contact)+'</p>':'')+(q.answer_text?'<p><strong>Resposta registrada:</strong> '+txt(q.answer_text)+'</p>':'')+'<form method="post" action="'+ROOT+'/responder/"><input type="hidden" name="id" value="'+txt(q.id)+'"><label>Resposta / observação</label><textarea name="answer" maxlength="2000" required>'+txt(q.answer_text||'')+'</textarea><button type="submit">Marcar como respondida</button></form></div>').join('');
 return html('Perguntas recebidas','<p class="muted">Acesso restrito à administração. As respostas ficam registradas aqui; o contato com o cliente deve ser feito pelo canal informado ou pelo WhatsApp.</p>'+(cards||'<p>Não há perguntas recebidas ainda.</p>'));
}
async function answer(req,env){
 if(!sameOrigin(req)||!await admin(req,env))return html('Acesso restrito','<p>Você precisa entrar como administrador.</p>',403);
 const f=await req.formData(),id=String(f.get('id')||''),text=String(f.get('answer')||'').trim();
 if(!/^[a-f0-9-]{36}$/.test(id)||text.length<2||text.length>2000)return html('Resposta inválida','<p>Revise os campos.</p>',400);
 await env.STUDIO_DB.prepare("UPDATE studio_questions SET status='answered',answer_text=?,answered_at=CURRENT_TIMESTAMP WHERE id=?").bind(text,id).run();
 return Response.redirect(new URL(ROOT+'/perguntas/',req.url),303);
}

async function qaPage(env,req){
 const list=await env.STUDIO_DB.prepare("SELECT id,title,area,environment,result,notes,source,created_at FROM studio_qa_checks ORDER BY CASE result WHEN 'pendente' THEN 0 WHEN 'falhou' THEN 1 ELSE 2 END,created_at DESC LIMIT 150").all();
 const status=new URL(req.url).searchParams.get('registrado')==='1'?'<div class="note success">Teste registrado no histórico.</div>':'';
 const areas=['acesso','exportacao','pagamento','reembolso','cadastro','seguranca','suporte'];
 const choose=areas.map(s=>'<option value="'+s+'">'+txt(s)+'</option>').join('');
 const optResult=['aprovado','falhou','pendente'].map(s=>'<option value="'+s+'">'+txt(s)+'</option>').join('');
 const items=(list.results||[]).map(v=>'<div class="card" style="margin:12px 0"><small>'+txt(v.environment.toUpperCase())+' • '+txt(v.area)+' • '+txt(stamp(v.created_at))+' • '+(v.source==='historico'?'Histórico confirmado':'Registrado no painel')+'</small><h3>'+txt(v.title)+'</h3><p><strong>Resultado: '+txt(v.result)+'</strong></p>'+(v.notes?'<p>'+txt(v.notes)+'</p>':'')+'</div>').join('');
 const form='<h2>Registrar verificação</h2><form class="box" method="post" action="'+ROOT+'/testes/registrar/"><label for="t">Teste realizado</label><input name="title" id="t" minlength="6" maxlength="120" placeholder="Ex.: Criar nome 3D e baixar STL" required><label for="a">Área</label><select name="area" id="a">'+choose+'</select><label for="e">Ambiente</label><select name="environment" id="e"><option value="sandbox">Homologação (sandbox)</option><option value="producao">Produção</option></select><label for="r">Resultado</label><select name="result" id="r">'+optResult+'</select><label for="n">Observações (sem senhas ou cartões)</label><textarea name="notes" id="n" maxlength="700"></textarea><button type="submit">Salvar teste</button></form>';
 return html('Verificações e testes',status+'<div class="split"><section><h2>Histórico de verificações</h2><p class="muted">Os registros informados anteriormente foram identificados como históricos. Este painel não realiza testes automatizados nem substitui logs de produção.</p>'+(items||'<p>Nenhum teste registrado.</p>')+'</section><section>'+form+'<p><a href="'+ROOT+'/relatorios/">Voltar aos relatórios</a></p></section></div>');
}
async function registerQA(req,env){
 if(!sameOrigin(req)||!await admin(req,env))return html('Acesso restrito','<p>Entre como administrador.</p>',403);
 if(Number(req.headers.get('content-length')||0)>3500)return html('Texto extenso','<p>Reduza as observações.</p>',413);
 const form=await req.formData();
 const title=String(form.get('title')||'').trim(),area=String(form.get('area')||''),environment=String(form.get('environment')||''),result=String(form.get('result')||''),notes=String(form.get('notes')||'').trim();
 if(title.length<6||title.length>120||notes.length>700||!['acesso','exportacao','pagamento','reembolso','cadastro','seguranca','suporte'].includes(area)||!['sandbox','producao'].includes(environment)||!['aprovado','falhou','pendente'].includes(result))return html('Dados inválidos','<p>Revise os campos e tente novamente.</p>',400);
 await env.STUDIO_DB.prepare("INSERT INTO studio_qa_checks(id,title,area,environment,result,notes,source) VALUES(?,?,?,?,?,?,'manual')").bind(crypto.randomUUID(),title,area,environment,result,notes||null).run();
 return Response.redirect(new URL(ROOT+'/testes/?registrado=1',req.url),303);
}

export default {async fetch(req,env,ctx){
 try{
  const path=new URL(req.url).pathname;
  if((path===ROOT||path===ROOT+'/')&&req.method==='GET')return Response.redirect(new URL(ROOT+'/ajuda/',req.url),302);
  if((path===ROOT+'/ajuda'||path===ROOT+'/ajuda/')&&req.method==='GET'){if(ctx&&!/(?:bot|crawler|spider|headless|lighthouse|preview)/i.test(req.headers.get('User-Agent')||''))ctx.waitUntil(bump(env,'help_visit'));return help(req)}
  if((path===ROOT+'/perguntar'||path===ROOT+'/perguntar/')&&req.method==='POST')return question(req,env);
  if((path===ROOT+'/evento'||path===ROOT+'/evento/')&&req.method==='POST')return editorActivity(req,env,ctx);
  if(path===ROOT+'/relatorios/resultados.csv'&&req.method==='GET'){
   if(!await admin(req,env))return html('Acesso restrito','<p>Faça login como administrador para baixar relatórios.</p>',403);
   return resultsCSV(req,env.STUDIO_DB);
  }
  if(path===ROOT+'/relatorios/exportar.csv'&&req.method==='GET'){if(!await admin(req,env))return html('Acesso restrito','<p>Faça login como administrador para baixar relatórios.</p>',403);return exportCSV(env)}
  if((path===ROOT+'/relatorios'||path===ROOT+'/relatorios/')&&req.method==='GET'){if(!await admin(req,env))return html('Acesso restrito','<p>Entre na sua conta administrativa para acessar o painel.</p><p><a class="btn" href="/estudio-3d/conta/">Entrar na conta</a></p>',403);if(ctx){ctx.waitUntil(Promise.allSettled([cleanMetrics(env.STUDIO_DB),env.STUDIO_DB.prepare("DELETE FROM studio_question_limits WHERE day<date('now','-31 days')").run(),env.STUDIO_DB.prepare("DELETE FROM studio_activity_limits WHERE day<date('now','-31 days')").run()]));}return dashboard(env,req)}
  if((path===ROOT+'/clientes'||path===ROOT+'/clientes/')&&req.method==='GET'){
   if(!await admin(req,env))return html('Acesso restrito','<p>Entre na conta administrativa.</p><p><a class="btn" href="/estudio-3d/conta/">Entrar na conta</a></p>',403);
   return html('Clientes e cadastros','<p><a class="btn secondary" href="'+ROOT+'/relatorios/">Relatórios</a> · <a class="btn secondary" href="'+ROOT+'/perguntas/">Perguntas recebidas</a></p>'+await customersPage(req,env.STUDIO_DB));
  }
  if((path===ROOT+'/testes'||path===ROOT+'/testes/')&&req.method==='GET'){if(!await admin(req,env))return html('Acesso restrito','<p>Entre na conta administrativa.</p>',403);return qaPage(env,req)}
  if((path===ROOT+'/testes/registrar'||path===ROOT+'/testes/registrar/')&&req.method==='POST')return registerQA(req,env);
  if((path===ROOT+'/perguntas'||path===ROOT+'/perguntas/')&&req.method==='GET'){if(!await admin(req,env))return html('Acesso restrito','<p>Entre na conta administrativa.</p>',403);return questions(env)}
  if((path===ROOT+'/responder'||path===ROOT+'/responder/')&&req.method==='POST')return answer(req,env);
  return html('Página não encontrada','<p><a href="'+ROOT+'/ajuda/">Abrir Central de Ajuda</a></p>',404);
 }catch(e){console.error('studio-central-error',e?.name||'unknown');return html('Serviço temporariamente indisponível','<p>O Estúdio e seu acesso permanecem preservados. Volte à página principal.</p>',503)}
}};
