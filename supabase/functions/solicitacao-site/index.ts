import { withSupabase } from "npm:@supabase/server@1.10.0";

const origens = new Set(["https://alphafest.com.br", "https://www.alphafest.com.br"]);
const campanhas = new Map([
  ["baloes", "af-baloes"], ["empresas", "af-empresas"],
  ["criae", "af-criae"],
  ["topos-de-bolo", "af-topos-de-bolo"], ["papel-de-arroz", "af-papel-de-arroz"],
  ["impressao-3d", "af-impressao-3d"], ["catalogo", ""],
]);
const canais = new Set([
  "google-perfil", "google", "instagram", "facebook", "tiktok", "youtube",
  "whatsapp", "direto", "outro",
]);

function objeto(valor: unknown): Record<string, unknown> {
  return valor !== null && typeof valor === "object" && !Array.isArray(valor)
    ? valor as Record<string, unknown>
    : {};
}

function texto(valor: unknown, limite: number): string {
  if (typeof valor !== "string") return "";
  const limpo = valor.replaceAll("\r\n", "\n").trim();
  return limpo.length <= limite && !limpo.includes("\0") ? limpo : "";
}

function prepararDados(entrada: unknown) {
  const dados = objeto(entrada);
  const referencia = texto(dados.referencia, 150);
  const partes = /^Código do site: (AF-[A-F0-9]{16}) \| ([a-z0-9-]+) \| ([a-z-]+) \| ([a-z0-9-]+)$/.exec(referencia);
  if (!partes) return null;
  const [, codigo, pagina, canal, campanha] = partes;
  if (!campanhas.has(pagina) || !canais.has(canal) ||
      (campanha !== "-" && campanha !== campanhas.get(pagina))) return null;

  const nome = texto(dados.nome, 120).replace(/\s+/g, " ");
  const digitos = texto(dados.whatsapp, 28).replace(/\D/g, "");
  const whatsapp = /^[1-9]\d{9,10}$/.test(digitos) ? "55" + digitos : digitos;
  const mensagem = texto(dados.mensagem, 36000);
  if (nome.length < 2 || !/^55[1-9]\d{9,10}$/.test(whatsapp) || !mensagem) return null;

  const data = texto(dados.data, 10);
  if (data && (!/^\d{4}-\d{2}-\d{2}$/.test(data) || Number.isNaN(Date.parse(data)) ||
      new Date(data).toISOString().slice(0, 10) !== data)) return null;

  if (!Array.isArray(dados.itens) || dados.itens.length < 1 || dados.itens.length > 25) return null;
  const itens = [];
  for (const entradaItem of dados.itens) {
    const item = objeto(entradaItem);
    const produto = texto(item.produto, 180).replace(/\s+/g, " ");
    const quantidade = item.quantidade;
    if (!produto || typeof quantidade !== "number" || !Number.isInteger(quantidade) ||
        quantidade < 1 || quantidade > 100000) return null;
    itens.push({
      produto,
      quantidade,
      valor_unitario: 0,
      especificacoes: texto(item.especificacoes, 1800),
    });
  }

  return {
    origem: { codigo, pagina, canal, campanha: campanha === "-" ? "" : campanha },
    nome,
    whatsapp,
    data_desejada: data ? data.split("-").reverse().join("/") : "",
    mensagem,
    itens,
  };
}

const receber = withSupabase({ auth: "publishable" }, async (req, ctx) => {
  const corpo = await req.text();
  if (corpo.length > 90000) return Response.json({}, { status: 413 });
  let dados;
  try {
    dados = prepararDados(JSON.parse(corpo));
  } catch {
    return Response.json({}, { status: 400 });
  }
  if (!dados) return Response.json({}, { status: 400 });

  const { data, error } = await ctx.supabaseAdmin.rpc("receber_orcamento_site", { p_solicitacao: dados });
  if (error || !data) return Response.json({}, { status: 503 });
  switch (data) {
    case "recebido": return Response.json({ codigo: dados.origem.codigo });
    case "invalido": return Response.json({}, { status: 400 });
    case "conflito": return Response.json({}, { status: 409 });
    case "limite": return Response.json({}, { status: 429 });
    default: return Response.json({}, { status: 503 });
  }
});

Deno.serve(async (req) => {
  const origem = req.headers.get("origin") ?? "";
  if (!origens.has(origem)) return new Response(null, { status: 403 });
  const headers = new Headers({
    "Access-Control-Allow-Origin": origem,
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "apikey, content-type",
    "Cache-Control": "no-store",
    "Vary": "Origin",
  });
  if (req.method === "OPTIONS") return new Response(null, { status: 204, headers });
  if (req.method !== "POST") return new Response(null, { status: 405, headers });
  if (req.headers.get("content-type")?.split(";")[0] !== "application/json") {
    return new Response(null, { status: 415, headers });
  }
  const resposta = await receber(req);
  const responseHeaders = new Headers(resposta.headers);
  for (const [chave, valor] of headers) responseHeaders.set(chave, valor);
  return new Response(resposta.body, { status: resposta.status, headers: responseHeaders });
});
