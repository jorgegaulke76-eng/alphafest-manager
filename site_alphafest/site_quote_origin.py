"""Contrato do código de solicitação entre o site público e o Manager."""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping
from copy import deepcopy
import json
import re

from propostas.proposal_status_service import snapshot_status


PILOTOS = {
    "baloes": ("Balões", "af-baloes"),
    "empresas": ("Empresas", "af-empresas"),
    "criae": ("Criaê", "af-criae"),
    "topos-de-bolo": ("Topos de bolo", "af-topos-de-bolo"),
    "papel-de-arroz": ("Papel de arroz", "af-papel-de-arroz"),
    "impressao-3d": ("Impressão 3D", "af-impressao-3d"),
    "catalogo": ("Catálogo", ""),
}
CANAIS = {
    "google-perfil": "Perfil da Empresa no Google",
    "google": "Google",
    "instagram": "Instagram",
    "facebook": "Facebook",
    "tiktok": "TikTok",
    "youtube": "YouTube",
    "whatsapp": "WhatsApp",
    "direto": "Direto",
    "outro": "Outro / sem origem",
}
MARCADOR = re.compile(r"Código do site: (AF-[A-F0-9]{16}) \| ([a-z0-9-]+) \| ([a-z-]+) \| ([a-z0-9-]+)")


def ler_origem(texto):
    """Lê somente uma referência válida, declarada na mensagem do cliente."""
    candidatos = [linha.strip() for linha in texto.splitlines() if linha.strip().startswith("Código do site:")]
    if len(candidatos) != 1:
        return {}
    encontrado = MARCADOR.fullmatch(candidatos[0])
    if not encontrado:
        return {}
    codigo, pagina, canal, campanha = encontrado.groups()
    if pagina not in PILOTOS or canal not in CANAIS or campanha not in ("-", PILOTOS[pagina][1]):
        return {}
    return {"codigo": codigo, "pagina": pagina, "canal": canal, "campanha": "" if campanha == "-" else campanha}


class SolicitacaoJaSalva(Exception):
    """O histórico já tem uma proposta para este código."""


def proposta_da_solicitacao(historico, codigo):
    if not codigo:
        return None
    if not isinstance(historico, list):
        raise ValueError("Histórico de propostas inválido.")
    for proposta in historico:
        origem = proposta.get("origem_site") if isinstance(proposta, Mapping) else None
        if isinstance(origem, Mapping) and origem.get("codigo") == codigo:
            return proposta
    return None


def inserir_proposta_site(historico, proposta):
    """Verifica a unicidade no mesmo snapshot usado para gravar a proposta."""
    if proposta_da_solicitacao(historico, proposta["origem_site"]["codigo"]) is not None:
        raise SolicitacaoJaSalva
    return [deepcopy(proposta), *historico]


def resumo_propostas_site(historico):
    """Conta propostas únicas com referência e as etapas registradas no Manager."""
    referencias = [(p, p.get("origem_site")) for p in historico if isinstance(p, Mapping)]
    numeros = Counter(str(p.get("numero_proposta") or "").strip() for p, _ in referencias)
    codigos = Counter(o.get("codigo") for _, o in referencias if isinstance(o, Mapping) and isinstance(o.get("codigo"), str))
    totais = defaultdict(lambda: {"Propostas salvas": 0, "Envios registrados": 0, "Aprovadas": 0})
    for proposta, origem in referencias:
        numero = str(proposta.get("numero_proposta") or "").strip()
        if not numero or numeros[numero] != 1 or not isinstance(origem, Mapping):
            continue
        codigo, pagina = origem.get("codigo"), origem.get("pagina")
        canal, campanha = origem.get("canal"), origem.get("campanha")
        if not all(isinstance(v, str) for v in (codigo, pagina, canal, campanha)):
            continue
        if codigos[codigo] != 1 or not ler_origem(f"Código do site: {codigo} | {pagina} | {canal} | {campanha or '-'}"):
            continue
        linha = totais[(pagina, canal, campanha)]
        linha["Propostas salvas"] += 1
        linha["Envios registrados"] += bool(proposta.get("ultimo_envio_em") or proposta.get("enviado_em"))
        linha["Aprovadas"] += snapshot_status(proposta)["aprovado"]
    return [
        {"Página": PILOTOS[pagina][0], "Canal informado": CANAIS[canal], "Campanha": campanha or "—", **valores}
        for (pagina, canal, campanha), valores in sorted(totais.items())
    ]


def inject_quote_origin(page: str) -> str:
    if 'id="alphafest-quote-origin"' in page:
        return page
    canais = json.dumps(list(CANAIS))
    campanhas = json.dumps({pagina: dado[1] for pagina, dado in PILOTOS.items()})
    script = r'''<script id="alphafest-quote-origin">
(() => {
  const canais = __CANAIS__;
  const campanhas = __CAMPANHAS__;
  const chave = 'af_quote_attribution_v1';
  const agora = Date.now();
  const params = new URLSearchParams(location.search);
  const utm = (params.get('utm_source') || '').toLowerCase();
  const campanha = (params.get('utm_campaign') || '').toLowerCase();
  let referido = '';
  let interno = false;
  try {
    const ref = new URL(document.referrer);
    interno = ref.origin === location.origin;
    if (/^(www\.)?google\.(com|com\.br)$/.test(ref.hostname)) referido = 'google';
    for (const rede of ['instagram', 'facebook', 'tiktok', 'youtube', 'whatsapp']) {
      if (ref.hostname === rede + '.com' || ref.hostname.endsWith('.' + rede + '.com')) referido = rede;
    }
    if (ref.hostname === 'wa.me') referido = 'whatsapp';
  } catch (_) {}
  let origem = {canal: referido || (document.referrer ? 'outro' : 'direto'), campanha: ''};
  if (canais.includes(utm)) {
    origem = {canal: utm, campanha: campanha && Object.values(campanhas).includes(campanha) ? campanha : ''};
  } else if (interno || !document.referrer) {
    try {
      const anterior = JSON.parse(sessionStorage.getItem(chave));
      if (anterior && anterior.expira > agora && canais.includes(anterior.canal)) origem = anterior;
    } catch (_) {}
  }
  try { sessionStorage.setItem(chave, JSON.stringify({...origem, expira: agora + 45 * 60 * 1000})); } catch (_) {}

  window.alphafestQuoteReference = (pagina) => {
    if (!Object.hasOwn(campanhas, pagina) || !window.crypto?.getRandomValues) return '';
    const bytes = window.crypto.getRandomValues(new Uint8Array(8));
    const codigo = Array.from(bytes, n => n.toString(16).padStart(2, '0')).join('').toUpperCase();
    const rotulo = origem.campanha && origem.campanha === campanhas[pagina] ? origem.campanha : '-';
    return `Código do site: AF-${codigo} | ${pagina} | ${origem.canal} | ${rotulo}`;
  };
})();
</script>'''.replace('__CANAIS__', canais).replace('__CAMPANHAS__', campanhas)
    return page.replace('</body>', script + '</body>', 1) if '</body>' in page else page + script
