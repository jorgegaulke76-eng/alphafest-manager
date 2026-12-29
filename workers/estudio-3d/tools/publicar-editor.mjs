// publicar-editor.mjs
// Publicação controlada do Worker alphafest-estudio-3d (Estúdio 3D).
//
// O bundle do editor vive nos assets do Worker (binding ASSETS) e NÃO está
// no repositório. Por isso este script NÃO usa wrangler deploy: ele baixa o
// script atual pela API da Cloudflare, preserva todos os módulos e os
// metadados/bindings existentes, troca só main.js (fonte: editor.mjs do
// repo) e ejetor.mjs, adiciona novos.mjs, e faz PUT de volta.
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

const token = process.env.CLOUDFLARE_API_TOKEN;
if (!token) {
  console.error('ERRO: CLOUDFLARE_API_TOKEN não está no ambiente. Nada foi publicado.');
  process.exit(1);
}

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

// --- Baixa o script atual (multipart: metadata + módulos) ---
const respGet = await fetch(API, {headers: {Authorization: `Bearer ${token}`}});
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
const parteMetadata = partes.find(p => p.nome === 'metadata');
if (!parteMetadata) {
  console.error('ERRO: metadados não vieram no download. Nada foi publicado.');
  process.exit(1);
}
let metadata;
try {
  metadata = JSON.parse(parteMetadata.dados.toString('utf8'));
} catch {
  console.error('ERRO: metadados ilegíveis (JSON inválido). Nada foi publicado.');
  process.exit(1);
}

const modulosAtuais = new Map(
  partes.filter(p => p.nome !== 'metadata').map(p => [p.nome, p])
);

for (const esperado of ['main.js', 'ejetor.mjs']) {
  if (!modulosAtuais.has(esperado)) {
    console.error(`ERRO: módulo esperado '${esperado}' não existe na versão ativa ` +
      `(módulos: ${[...modulosAtuais.keys()].join(', ')}). Nada foi publicado.`);
    process.exit(1);
  }
}

const bindings = metadata.bindings;
if (!Array.isArray(bindings) || bindings.length === 0) {
  console.error('ERRO: bindings não vieram nos metadados. Nada foi publicado.');
  process.exit(1);
}
const nomesBindings = bindings.map(b => b.name);
for (const esperado of ['ASSETS', 'MAIN_SITE', 'STUDIO_DB', 'STUDIO_MAIL']) {
  if (!nomesBindings.includes(esperado)) {
    console.error(`ERRO: binding esperado '${esperado}' ausente nos metadados ` +
      `(vieram: ${nomesBindings.join(', ')}). Nada foi publicado.`);
    process.exit(1);
  }
}

console.log(`Módulos antes (${modulosAtuais.size}): ${[...modulosAtuais.keys()].join(', ')}`);
console.log(`Bindings preservados: ${nomesBindings.join(', ')}`);
console.log(`compatibility_date atual: ${metadata.compatibility_date || '(não informada)'}`);

// --- Monta o novo conjunto de módulos ---
const modulosNovos = new Map(modulosAtuais);
const trocar = (nome, conteudo) => modulosNovos.set(nome, {
  nome,
  tipo: 'application/javascript+module',
  dados: Buffer.from(conteudo, 'utf8'),
});
trocar('main.js', editorNovo);
trocar('ejetor.mjs', ejetorNovo);
trocar('novos.mjs', novosNovo);

console.log(`Módulos depois (${modulosNovos.size}): ${[...modulosNovos.keys()].join(', ')}`);

// Metadados de volta: preserva tudo que veio (bindings, assets, flags,
// observability...), removendo só campos de leitura que a API não aceita
// no PUT, e garantindo o módulo principal.
const metadataPut = {...metadata};
for (const campo of ['id', 'etag', 'created_on', 'modified_on', 'deployment_id', 'script_name']) {
  delete metadataPut[campo];
}
metadataPut.main_module = 'main.js';

// --- PUT multipart ---
const form = new FormData();
form.append('metadata', new Blob([JSON.stringify(metadataPut)], {type: 'application/json'}));
for (const modulo of modulosNovos.values()) {
  form.append(modulo.nome, new Blob([modulo.dados], {type: 'application/javascript+module'}), modulo.nome);
}

const respPut = await fetch(API, {
  method: 'PUT',
  headers: {Authorization: `Bearer ${token}`},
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
console.log('Confira o Estúdio em https://alphafest.com.br/estudio-3d/ e teste as ferramentas novas.');
