# HF216 — Saúde do Manager e verificação opcional do site

A tela existente **Configurações → Núcleo Profissional → Saúde do sistema**
passa a separar melhor o que foi realmente verificado do que permanece
desconhecido, sem alterar pedidos, clientes, publicações ou backups.

## Melhorias reais

- A leitura do status Supabase continua usando o `connection_test()` já
  existente no Manager; ela é **um indicador interno** e não significa que
  todas as operações de banco, autenticação e gravações estão saudáveis.
- Falhas de integração e problemas de integridade deixam de exibir
  diretamente mensagens brutas de backend, que podem carregar URLs,
  tokens, parâmetros privados ou dados de clientes. No lugar, a tela
  apresenta estados conservadores e **quantidade de problemas**, com
  orientação para a auditoria administrativa.
- Flags textuais, números inválidos, ausência de observações e datas
  anômalas não aparecem como indicadores positivos.
- Mantém **HF167**: registro recente de backup interno não comprova que
  o backup seja íntegro ou recuperável.
- Cloudflare, Telegram e Analytics aparecem como **não verificados**, sem
  sugerir que houve sondagem autenticada.
- Acrescenta um botão manual para verificar **somente o retorno HTTP** da
  URL pública fixa `https://alphafest.com.br/`, timeout de 4 segundos,
  sem cookies, chaves, cabeçalhos de autenticação ou leitura do corpo.
  Bloqueia redirects automáticos para outros hosts; os resultados
  mostram apenas uma categoria e código HTTP, sem exceções brutas.

## Limites

A verificação HTTP 200 não prova que o carrinho, formulários, catálogo,
WhatsApp, pagamentos ou todo o site estejam funcionando. O indicador
de Supabase já executado pelo Manager não é um teste transacional.
Nenhuma outra integração é testada na HF216.

A nova rotina nunca roda no boot: apenas no clique explícito do botão
administrativo. Não cria scripts de monitoramento permanente, não envia
mensagens, não modifica configurações e não ativa serviços pagos.
O PR tem testes artificiais de erros, estados inválidos, disponibilidade
HTTP e ausência de vazamento de mensagens sensíveis; deve ser aprovado
pelo CI antes de entrar na `main`.
