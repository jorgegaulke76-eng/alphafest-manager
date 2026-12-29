// publicar-editor.mjs
// Publicação controlada do Worker alphafest-estudio-3d (Estúdio 3D).
//
// O bundle do editor vive nos assets do Worker (binding ASSETS) e NÃO está
// no repositório. Por isso este script NÃO usa wrangler deploy: ele baixa
// os módulos atuais pela API da Cloudflare, preserva todos eles, troca só
// main.js (fonte: editor.mjs do repo), ejetor.mjs e termo.mjs (correção
// da cadeia de transformações, PR #320), adiciona novos.mjs, e faz PUT de
// volta com os metadados montados a partir das configurações atuais do
// Worker.
//
// Correção HF326: o GET /workers/scripts/{nome} devolve SÓ os módulos
// (multipart sem parte "metadata") — a primeira versão deste script
// esperava metadados nesse download e parou sem publicar. A configuração
// (bindings, compatibility_date/flags, observability etc.) vem de
// GET /workers/scripts/{nome}/settings. Os assets não aparecem em
// settings: são preservados com "keep_assets": true no metadata do PUT
// (herda o bundle e o assets.config da versão mais recente), junto do
// binding {type: "assets", name: "ASSETS"}.
//
// Uso: CLOUDFLARE_API_TOKEN=... node workers/estudio-3d/tools/publicar-editor.mjs
// (rodado pelo workflow .github/workflows/deploy-estudio.yml, manual)
//
// Se qualquer conferência falhar, o script para SEM publicar.

import {readFileSync} from 'node:fs';
import {dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';

const ACCOUNT_ID = '8370522ee6f40b6b869ea33e09b85502'; // ID público da conta
const SCRIPT_NAME = 'alphafest-estudio-3d';
const MARCADOR = '20261228novos-geradores';
const API = `https://api.cloudflare.com/client/v4/accounts/${ACCOUNT_ID}/workers/scripts/${SCRIPT_NAME}`;
const BINDINGS_OBRIGATORIOS = {
  ASSETS: 'assets',
  MAIN_SITE: 'service',
  STUDIO_DB: 'd1',
  STUDIO_MAIL: 'send_email',
};

const token = process.env.CLOUDFLARE_API_TOKEN;
if (!token) {
  console.error('ERRO: CLOUDFLARE_API_TOKEN não está no ambiente. Nada foi publicado.');
  process.exit(1);
}
const cabecalhos = {Authorization: `Bearer ${token}`};

const aqui = dirname(fileURLToPath(import.meta.url)); // workers/estudio-3d/tools
const raizEstudio = join(aqui, '..'); // workers/estudio-3d

function lerDoRepo(nome) {
  try {
    return readFileSync(join(raizEstudio, nome), 'utf8');
  } catch {
    console.error(`ERRO: não consegui ler ${nome} do repositório. Nada foi publicado.`);
    process.exit(1);
  }
}

const editorNovo = lerDoRepo('editor.mjs');
const ejetorNovo = lerDoRepo('ejetor.mjs');
const termoNovo = lerDoRepo('termo.mjs');
const novosNovo = lerDoRepo('novos.mjs');

if (!editorNovo.includes(MARCADOR)) {
  console.error(`ERRO: editor.mjs não contém o marcador '${MARCADOR}'. ` +
    'A main pode estar desatualizada. Nada foi publicado.');
  process.exit(1);
}
if (!ejetorNovo.includes("from './novos.mjs'")) {
  console.error("ERRO: ejetor.mjs não importa './novos.mjs'. Nada foi publicado.");
  process.exit(1);
}
if (!termoNovo.includes('afNovosNoImage')) {
  console.error("ERRO: termo.mjs não contém 'afNovosNoImage' (correção da cadeia " +
    'do PR #320). A main pode estar desatualizada. Nada foi publicado.');
  process.exit(1);
}

// --- Baixa os módulos atuais (multipart só com módulos, sem metadata) ---
const respGet = await fetch(API, {headers: cabecalhos});
if (!respGet.ok) {
  console.error(`ERRO: download do script atual falhou (HTTP ${respGet.status}). Nada foi publicado.`);
  process.exit(1);
}
const contentType = respGet.headers.get('content-type') || '';
const boundaryMatch = /boundary=(.+)$/.exec(contentType);
if (!boundaryMatch) {
  console.error(`ERRO: resposta sem boundary multipart (${contentType}). Nada foi publicado.`);
  process.exit(1);
}
const boundary = boundaryMatch[1].replace(/^"|"$/g, '');
const corpo = Buffer.from(await respGet.arrayBuffer());

// Parse simples do multipart (partes separadas por --boundary).
function parseMultipart(buffer, boundary) {
  const separador = Buffer.from(`--${boundary}`);
  const partes = [];
  let inicio = buffer.indexOf(separador);
  while (inicio !== -1) {
    const proximo = buffer.indexOf(separador, inicio + separador.length);
    if (proximo === -1) break;
    let trecho = buffer.subarray(inicio + separador.length, proximo);
    // Remove CRLF inicial e final do trecho.
    if (trecho[0] === 13 && trecho[1] === 10) trecho = trecho.subarray(2);
    if (trecho[trecho.length - 2] === 13 && trecho[trecho.length - 1] === 10) {
      trecho = trecho.subarray(0, trecho.length - 2);
    }
    const fimCabecalho = trecho.indexOf('\r\n\r\n');
    if (fimCabecalho !== -1) {
      const cabecalho = trecho.subarray(0, fimCabecalho).toString('utf8');
      const dados = trecho.subarray(fimCabecalho + 4);
      const nomeMatch = /name="([^"]+)"/.exec(cabecalho);
      const tipoMatch = /Content-Type:\s*([^\r\n]+)/i.exec(cabecalho);
      if (nomeMatch) {
        partes.push({nome: nomeMatch[1], tipo: tipoMatch ? tipoMatch[1].trim() : '', dados});
      }
    }
    inicio = proximo;
  }
  return partes;
}

const partes = parseMultipart(corpo, boundary);
// O download traz só módulos; se um dia vier uma parte "metadata", ela é
// ignorada — a fonte da configuração é o /settings, logo abaixo.
const modulosAtuais = new Map(
  partes.filter(p => p.nome !== 'metadata').map(p => [p.nome, p])
);

for (const esperado of ['main.js', 'ejetor.mjs', 'termo.mjs']) {
  if (!modulosAtuais.has(esperado)) {
    console.error(`ERRO: módulo esperado '${esperado}' não existe na versão ativa ` +
      `(módulos: ${[...modulosAtuais.keys()].join(', ')}). Nada foi publicado.`);
    process.exit(1);
  }
}

// --- Busca a configuração atual (bindings, compatibility, etc.) ---
const respSettings = await fetch(`${API}/settings`, {headers: cabecalhos});
if (!respSettings.ok) {
  console.error(`ERRO: leitura das configurações falhou (HTTP ${respSettings.status}). Nada foi publicado.`);
  process.exit(1);
}
let settings;
try {
  const json = await respSettings.json();
  settings = json?.result;
} catch {
  settings = null;
}
if (!settings || typeof settings !== 'object') {
  console.error('ERRO: configurações ilegíveis (sem "result"). Nada foi publicado.');
  process.exit(1);
}

const bindingsAtuais = settings.bindings;
if (!Array.isArray(bindingsAtuais) || bindingsAtuais.length === 0) {
  console.error('ERRO: bindings não vieram nas configurações. Nada foi publicado.');
  process.exit(1);
}
for (const [nome, tipo] of Object.entries(BINDINGS_OBRIGATORIOS)) {
  const achado = bindingsAtuais.find(b => b.name === nome);
  if (!achado) {
    console.error(`ERRO: binding esperado '${nome}' ausente nas configurações ` +
      `(vieram: ${bindingsAtuais.map(b => b.name).join(', ')}). Nada foi publicado.`);
    process.exit(1);
  }
  if (achado.type !== tipo) {
    console.error(`ERRO: binding '${nome}' veio com tipo '${achado.type}', ` +
      `esperado '${tipo}'. Nada foi publicado.`);
    process.exit(1);
  }
}

// Prepara os bindings para o PUT, a partir dos atuais:
// - secret_text/secret_key: settings não devolve o valor; reenviar sem
//   valor poderia apagar o segredo. Vira binding "inherit" (copia da
//   versão mais recente, version_id "latest").
// - d1: settings traz database_id (e o "id" depreciado); mantém só
//   database_id, que é o campo atual aceito no upload.
// - demais tipos (assets, service, send_email, plain_text etc.) vão
//   como vieram, removendo valores nulos.
function limparNulos(obj) {
  const saida = {};
  for (const [chave, valor] of Object.entries(obj)) {
    if (valor === null || valor === undefined) continue;
    saida[chave] = (valor && typeof valor === 'object' && !Array.isArray(valor))
      ? limparNulos(valor)
      : valor;
  }
  return saida;
}

const bindingsPut = bindingsAtuais.map(b => {
  if (b.type === 'secret_text' || b.type === 'secret_key') {
    return {type: 'inherit', name: b.name, version_id: 'latest'};
  }
  const copia = limparNulos({...b});
  if (copia.type === 'd1') {
    if (copia.database_id) delete copia.id;
    else if (copia.id) { copia.database_id = copia.id; delete copia.id; }
  }
  return copia;
});

// --- Monta o metadata do PUT a partir das configurações ---
// Campos aceitos no metadata do PUT multipart (documentação Cloudflare
// "Multipart upload metadata"): main_module, assets/keep_assets,
// bindings, keep_bindings, placement, compatibility_date/flags,
// migrations, logpush, tail_consumers, tags, annotations. Também são
// aceitos observability e limits (mesmos campos que o Wrangler envia).
// Ficam de fora, por serem só de leitura ou não aceitos no PUT:
// annotations antigas (workers/triggered_by é do servidor; a mensagem
// nova vai abaixo), cache_options, exports_reconciliation e usage_model.
const metadataPut = {
  main_module: 'main.js',
  // Herda o bundle de assets (onde vive o editor) e o assets.config da
  // versão mais recente, sem precisar reenviar arquivos.
  keep_assets: true,
  bindings: bindingsPut,
  annotations: {
    'workers/message': 'AlphaFest | Estudio 3D - 6 ferramentas novas',
  },
};

if (settings.compatibility_date) {
  // settings pode devolver ISO completo ("2026-01-01T00:00:00Z"); o PUT
  // espera só a data ("2026-01-01").
  metadataPut.compatibility_date = String(settings.compatibility_date).slice(0, 10);
}
if (Array.isArray(settings.compatibility_flags) && settings.compatibility_flags.length) {
  metadataPut.compatibility_flags = settings.compatibility_flags;
}
if (settings.placement && Object.keys(settings.placement).length) {
  metadataPut.placement = limparNulos(settings.placement);
}
if (typeof settings.logpush === 'boolean') {
  metadataPut.logpush = settings.logpush;
}
if (Array.isArray(settings.tail_consumers) && settings.tail_consumers.length) {
  metadataPut.tail_consumers = settings.tail_consumers;
}
if (Array.isArray(settings.tags) && settings.tags.length) {
  metadataPut.tags = settings.tags;
}
if (settings.observability && typeof settings.observability === 'object') {
  metadataPut.observability = limparNulos(settings.observability);
}
if (settings.limits && Object.keys(settings.limits).length) {
  metadataPut.limits = limparNulos(settings.limits);
}

console.log(`Módulos antes (${modulosAtuais.size}): ${[...modulosAtuais.keys()].join(', ')}`);
console.log(`Bindings preservados: ${bindingsAtuais.map(b => `${b.name} (${b.type})`).join(', ')}`);
console.log(`compatibility_date atual: ${metadataPut.compatibility_date || '(não informada)'}`);
console.log('Assets: keep_assets=true (bundle e config herdados da versão atual)');

// --- Monta o novo conjunto de módulos ---
const modulosNovos = new Map(modulosAtuais);
const trocar = (nome, conteudo) => modulosNovos.set(nome, {
  nome,
  tipo: 'application/javascript+module',
  dados: Buffer.from(conteudo, 'utf8'),
});
trocar('main.js', editorNovo);
trocar('ejetor.mjs', ejetorNovo);
trocar('termo.mjs', termoNovo);
trocar('novos.mjs', novosNovo);

console.log(`Módulos depois (${modulosNovos.size}): ${[...modulosNovos.keys()].join(', ')}`);

// --- PUT multipart ---
const form = new FormData();
form.append('metadata', new Blob([JSON.stringify(metadataPut)], {type: 'application/json'}));
for (const modulo of modulosNovos.values()) {
  form.append(modulo.nome, new Blob([modulo.dados], {type: 'application/javascript+module'}), modulo.nome);
}

const respPut = await fetch(API, {
  method: 'PUT',
  headers: cabecalhos,
  body: form,
});
const textoPut = await respPut.text();
if (!respPut.ok) {
  console.error(`ERRO: PUT falhou (HTTP ${respPut.status}): ${textoPut.slice(0, 1000)}`);
  console.error('A versão anterior continua ativa. Se algo estranhar, reverta em ' +
    'Cloudflare → Workers → alphafest-estudio-3d → Deployments → Rollback.');
  process.exit(1);
}

let resultado = {};
try { resultado = JSON.parse(textoPut); } catch { /* mantém vazio */ }
console.log('Publicado com sucesso.');
if (resultado?.result?.id) console.log(`Worker: ${resultado.result.id}`);
if (resultado?.result?.modified_on) console.log(`modified_on: ${resultado.result.modified_on}`);

// Conferência pós-publicação: os 4 bindings continuam lá?
try {
  const respConfere = await fetch(`${API}/settings`, {headers: cabecalhos});
  const jsonConfere = await respConfere.json();
  const nomesDepois = (jsonConfere?.result?.bindings || []).map(b => b.name);
  const faltando = Object.keys(BINDINGS_OBRIGATORIOS).filter(n => !nomesDepois.includes(n));
  if (faltando.length) {
    console.error(`ATENÇÃO: depois de publicar, faltam os bindings ${faltando.join(', ')}. ` +
      'Reverta em Cloudflare → Workers → alphafest-estudio-3d → Deployments → Rollback.');
    process.exit(1);
  }
  console.log(`Conferência pós-publicação OK: bindings ${nomesDepois.join(', ')}`);
} catch {
  console.log('Não consegui conferir os bindings depois de publicar; confira no painel.');
}

console.log('Confira o Estúdio em https://alphafest.com.br/estudio-3d/ e teste as ferramentas novas.');
