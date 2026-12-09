"""Formulários de orçamento do piloto público, usando o WhatsApp existente."""
from __future__ import annotations

import json

from site_quote_import_service import SITE_END


def quote_form_script(telefone: str, pagina: str) -> str:
    config = json.dumps({"telefone": telefone, "pagina": pagina, "rodape": SITE_END}, ensure_ascii=False)
    return r'''<script>
(() => {
  const config = __CONFIG__;
  const form = document.getElementById('corp-form');
  const tipo = ({
    empresas: {intro: 'Olá, AlphaFest! Gostaria de um orçamento empresarial.', produto: 'Orçamento corporativo'},
    baloes: {intro: 'Olá, AlphaFest! Gostaria de um orçamento de balões personalizados.', produto: 'Orçamento de balões'},
    'topos-de-bolo': {intro: 'Olá, AlphaFest! Gostaria de um orçamento de topo de bolo personalizado.', produto: 'Orçamento de topo de bolo'},
    'papel-de-arroz': {intro: 'Olá, AlphaFest! Gostaria de um orçamento de papel de arroz para bolo.', produto: 'Orçamento de papel de arroz'},
    'impressao-3d': {intro: 'Olá, AlphaFest! Gostaria de um orçamento de impressão 3D personalizada.', produto: 'Orçamento de impressão 3D'}
  })[config.pagina] || {intro: 'Olá, AlphaFest! Gostaria de um orçamento de balões personalizados.', produto: 'Orçamento de balões'};
  let mensagemAnterior = '';
  let referencia = '';
  form.addEventListener('submit', (evento) => {
    evento.preventDefault();
    if (!form.reportValidity()) return;
    if (!config.telefone) {
      alert('WhatsApp indisponível. Entre em contato pelo site.');
      return;
    }
    const valor = (id) => document.getElementById(id).value.trim();
    const detalhes = valor('corp-detalhes').replace(/\s+/g, ' ');
    const data = valor('corp-data');
    const faixa = document.getElementById('corp-faixa')?.value;
    const notas = [
      data ? 'Data desejada: ' + data.split('-').reverse().join('/') : '',
      faixa ? 'Orçamento pretendido: ' + faixa : '',
      detalhes,
    ].filter(Boolean);
    const linhas = [
      tipo.intro,
      '',
      '1. ' + valor('corp-item'),
      'Quantidade: ' + valor('corp-qtd'),
    ];
    if (notas.length) linhas.push('Personalização/observações: ' + notas.join('\n'));
    linhas.push('', config.rodape);
    const mensagem = linhas.join('\n');
    if (mensagem !== mensagemAnterior) {
      referencia = window.alphafestQuoteReference?.(config.pagina) || '';
      mensagemAnterior = mensagem;
    }
    if (referencia) linhas.push('', referencia);
    window.dispatchEvent(new CustomEvent('alphafest:metric', {detail: {
      type: 'whatsapp_click',
      product: tipo.produto,
      context: config.pagina,
    }}));
    const url = 'https://wa.me/' + config.telefone + '?text=' + encodeURIComponent(linhas.join('\n'));
    window.open(url, '_blank', 'noopener,noreferrer');
  });
})();
</script>'''.replace('__CONFIG__', config)
