"""Formulários públicos de orçamento e opção de contato pelo WhatsApp."""
from __future__ import annotations

import json

from site_alphafest.site_quote_import_service import SITE_END


def quote_form_script(telefone: str, pagina: str) -> str:
    config = json.dumps({"telefone": telefone, "pagina": pagina, "rodape": SITE_END}, ensure_ascii=False)
    return r'''<script>
(() => {
  const config = __CONFIG__;
  const form = document.getElementById('corp-form');
  const tipo = ({
    empresas: {intro: 'Olá, AlphaFest! Gostaria de um orçamento empresarial.', produto: 'Orçamento corporativo'},
    criae: {intro: 'Olá, AlphaFest! Gostaria de contratar o Criaê para um evento.', produto: 'Criaê - Oficina em eventos'},
    baloes: {intro: 'Olá, AlphaFest! Gostaria de um orçamento de balões personalizados.', produto: 'Orçamento de balões'},
    'topos-de-bolo': {intro: 'Olá, AlphaFest! Gostaria de um orçamento de topo de bolo personalizado.', produto: 'Orçamento de topo de bolo'},
    'papel-de-arroz': {intro: 'Olá, AlphaFest! Gostaria de um orçamento de papel de arroz para bolo.', produto: 'Orçamento de papel de arroz'},
    'impressao-3d': {intro: 'Olá, AlphaFest! Gostaria de um orçamento de impressão 3D personalizada.', produto: 'Orçamento de impressão 3D'}
  })[config.pagina] || {intro: 'Olá, AlphaFest! Gostaria de um orçamento de balões personalizados.', produto: 'Orçamento de balões'};
  let mensagemAnterior = '';
  let referencia = '';
  function ler() {
    const valor = (id) => document.getElementById(id).value.trim();
    const detalhes = valor('corp-detalhes').replace(/\s+/g, ' ');
    const data = valor('corp-data');
    const faixa = document.getElementById('corp-faixa')?.value;
    const extraCriae = (config.pagina === 'criae') ? [
      ['Evento', 'criae-evento'],
      ['Peça desejada', 'criae-peca'],
      ['Tipo de criação', 'criae-modalidade'],
      ['Cidade do evento', 'criae-cidade'],
    ].map(([rotulo, id]) => {
      const texto = document.getElementById(id)?.value?.trim() || '';
      return texto ? rotulo + ': ' + texto : '';
    }).filter(Boolean) : [];
    const notas = [
      ...extraCriae,
      data ? 'Data desejada: ' + data.split('-').reverse().join('/') : '',
      faixa ? 'Orçamento pretendido: ' + faixa : '',
      detalhes,
    ].filter(Boolean);
    const produto = valor('corp-item'), quantidade = Number(valor('corp-qtd'));
    const linhas = [tipo.intro, '', '1. ' + produto, 'Quantidade: ' + quantidade];
    if (notas.length) linhas.push('Personalização/observações: ' + notas.join('\n'));
    linhas.push('', config.rodape);
    return {data, mensagem: linhas.join('\n'),
      itens: [{produto, quantidade, especificacoes: notas.join('\n')}]};
  }
  function abrirWhatsApp() {
    if (!form.reportValidity()) return;
    if (!config.telefone) {
      alert('WhatsApp indisponível. Entre em contato pelo site.');
      return;
    }
    const mensagem = ler().mensagem;
    if (mensagem !== mensagemAnterior) {
      referencia = window.alphafestQuoteReference?.(config.pagina) || '';
      mensagemAnterior = mensagem;
    }
    const codigo = envio?.referencia() || referencia;
    const texto = codigo ? mensagem + '\n\n' + codigo : mensagem;
    window.dispatchEvent(new CustomEvent('alphafest:metric', {detail: {
      type: 'whatsapp_click',
      product: tipo.produto,
      context: config.pagina,
    }}));
    const url = 'https://wa.me/' + config.telefone + '?text=' + encodeURIComponent(texto);
    window.open(url, '_blank', 'noopener,noreferrer');
  }
  const botao = form.querySelector('button[type="submit"]');
  const rodape = botao.nextElementSibling;
  const envio = window.alphafestQuoteIntake?.(form, {pagina: config.pagina, ler, botao, id: 'corp-contato'});
  if (envio) {
    if (rodape) rodape.hidden = true;
    const whatsapp = document.createElement('button');
    whatsapp.type = 'button';
    whatsapp.className = 'af-intake-wa';
    whatsapp.textContent = 'Prefiro pedir pelo WhatsApp';
    whatsapp.addEventListener('click', abrirWhatsApp);
    botao.after(whatsapp);
    form.addEventListener('input', envio.atualizar);
  }
  form.addEventListener('submit', (evento) => {
    evento.preventDefault();
    if (!form.reportValidity()) return;
    if (envio) envio.enviar();
    else abrirWhatsApp();
  });
})();
</script>'''.replace('__CONFIG__', config)
