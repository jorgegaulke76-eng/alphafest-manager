"""Insere o envio direto de orçamentos nas páginas de produção."""
from __future__ import annotations

import json
import re

from site_alphafest.site_metrics_service import public_config


_SCRIPT = r'''
<script id="alphafest-quote-intake">
(() => {
  if (!['alphafest.com.br', 'www.alphafest.com.br'].includes(location.hostname) ||
      location.protocol !== 'https:') return;
  const config = __CONFIG__;

  window.alphafestQuoteIntake = (container, {pagina, ler, botao, id}) => {
    const painel = document.createElement('div');
    painel.className = 'af-intake';
    painel.innerHTML =
      '<label for="' + id + '-nome">Seu nome</label>' +
      '<input id="' + id + '-nome" maxlength="120" autocomplete="name">' +
      '<label for="' + id + '-telefone">Seu WhatsApp com DDD</label>' +
      '<input id="' + id + '-telefone" type="tel" maxlength="28" autocomplete="tel" placeholder="(11) 99999-9999">' +
      '<p>Usamos seus dados para responder ao orçamento. <a href="/privacidade/">Política de Privacidade</a>.</p>' +
      '<p class="af-intake-status" role="status" hidden></p>';
    if (botao) container.insertBefore(painel, botao);
    else {
      botao = document.createElement('button');
      botao.type = 'button';
      botao.className = 'afquote-primary';
      container.append(painel, botao);
    }
    botao.textContent = 'Enviar solicitação';
    const nome = painel.querySelector('#' + id + '-nome');
    const telefone = painel.querySelector('#' + id + '-telefone');
    const estado = painel.querySelector('.af-intake-status');
    let anterior = '', referencia = '', enviado = '', enviando = false;

    function informar(mensagem, invalido = false) {
      estado.textContent = mensagem;
      estado.hidden = !mensagem;
      estado.classList.toggle('af-intake-error', invalido);
    }

    function atualizar() {
      const dados = ler();
      const conteudo = dados ? JSON.stringify({...dados, nome: nome.value.trim(), whatsapp: telefone.value.trim()}) : '';
      botao.disabled = enviando || !conteudo || conteudo === enviado;
      if (conteudo !== enviado && !enviando) {
        if (estado.dataset.recebido === 'sim') informar('');
        delete estado.dataset.recebido;
      }
      return conteudo;
    }

    async function enviar() {
      const conteudo = atualizar();
      if (!conteudo || enviando || conteudo === enviado) return;
      const dados = JSON.parse(conteudo);
      if (dados.nome.length < 2) {
        informar('Informe seu nome para enviarmos o retorno.', true);
        nome.focus();
        return;
      }
      if (!/^(?:55)?[1-9]\d{9,10}$/.test(dados.whatsapp.replace(/\D/g, ''))) {
        informar('Informe um número de WhatsApp válido com DDD.', true);
        telefone.focus();
        return;
      }
      if (conteudo !== anterior || !referencia) {
        referencia = window.alphafestQuoteReference?.(pagina) || '';
        anterior = conteudo;
      }
      if (!referencia) {
        informar('O envio pelo site está indisponível. Use a opção de WhatsApp.', true);
        return;
      }
      enviando = true;
      botao.disabled = true;
      informar('Enviando sua solicitação…');
      const controle = new AbortController();
      const tempo = setTimeout(() => controle.abort(), 15000);
      try {
        const resposta = await fetch(config.url + '/functions/v1/solicitacao-site', {
          method: 'POST',
          headers: {'apikey': config.key, 'Content-Type': 'application/json'},
          body: JSON.stringify({...dados, referencia}),
          signal: controle.signal
        });
        if (!resposta.ok) throw new Error(String(resposta.status));
        const resultado = await resposta.json();
        const codigo = referencia.match(/AF-[A-F0-9]{16}/)?.[0];
        if (!codigo || resultado.codigo !== codigo) throw new Error('recibo');
        enviado = conteudo;
        estado.dataset.recebido = 'sim';
        informar('Solicitação recebida. A AlphaFest responde pelo WhatsApp. Código ' + codigo + '.');
      } catch (erro) {
        if (erro.message === '409') referencia = '';
        informar('Não conseguimos confirmar o envio. Tente novamente ou use a opção de WhatsApp.', true);
      } finally {
        clearTimeout(tempo);
        enviando = false;
        atualizar();
      }
    }

    painel.addEventListener('input', atualizar);
    if (botao.type === 'button') botao.addEventListener('click', enviar);
    return {
      enviar, atualizar,
      referencia: () => {
        const dados = ler();
        return dados && JSON.stringify({...dados, nome: nome.value.trim(), whatsapp: telefone.value.trim()}) === anterior
          ? referencia : '';
      }
    };
  };
})();
</script>
<style>
.af-intake label{display:block;font-weight:600;margin:.8rem 0 .3rem}
.af-intake input{display:block;width:100%;box-sizing:border-box;font:inherit;padding:.65rem .75rem;border:1px solid #8bafd1;border-radius:.55rem;background:#fff;color:#15334d}
.af-intake a{color:inherit;text-decoration:underline}
.af-intake p{font-size:.9rem;line-height:1.45;margin:.55rem 0}
.af-intake .af-intake-status{color:#175634;font-weight:600}
.af-intake .af-intake-error{color:#8f2530}
.af-intake-wa{margin-top:.55rem}
</style>
'''


def inject_quote_intake(page: str) -> str:
    if 'id="alphafest-quote-intake"' in page or '</head>' not in page:
        return page
    config = public_config()
    if not re.fullmatch(r"https://[a-z0-9]+\.supabase\.co", config["url"]):
        return page
    if not re.fullmatch(r"sb_publishable_[A-Za-z0-9_-]+", config["key"]):
        return page
    script = _SCRIPT.replace("__CONFIG__", json.dumps(config))
    return page.replace("</head>", script + "</head>", 1)
