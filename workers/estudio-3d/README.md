# AlphaFest Estúdio 3D

Fontes dos Workers existentes no domínio alphafest.com.br.

| Arquivo | Worker | Rota |
| --- | --- | --- |
| `mercado-pago.mjs` | `alphafest-estudio-mercadopago-novo` | `/estudio-3d/mercadopago-novo/` |
| `planos.mjs` | `alphafest-estudio-billing` | `/estudio-3d/pagamentos/planos/` |
| `api.mjs` | `alphafest-estudio-api` | `/estudio-3d/api/` e `/estudio-3d/conta/` |
| `central.mjs` | `alphafest-estudio-central` | `/estudio-3d/central/` |
| `editor.mjs` | `alphafest-estudio-3d` | `/estudio-3d/` |

Execute `node --test workers/estudio-3d/test/integration.test.mjs` com Node.js 24. A suíte usa SQLite em memória, o esquema D1 e respostas simuladas dos provedores. Ela cobre a compra e o reembolso semanal, os ciclos mensal e anual, cancelamento, acesso vitalício, entrega autenticada de 3MF e o envio administrativo pelo Resend.

## Homologação e abertura

A contratação pública depende de `checkout_enabled` e `settlement_enabled` no registro da conta nova em `studio_mp_merchant_config`. Mantenha `checkout_enabled=0` até que os pagamentos em produção e a entrega estejam validados. Aplique `migrations/001_merchant_pilot.sql` e `migrations/002_3mf_deliveries.sql` antes da atualização dos Workers. O teste privado exige `settlement_enabled=1` e uma autorização vigente em `studio_mp_merchant_pilot` vinculada à aplicação, ao comprador e ao plano. A autorização antiga em `studio_mp_pilot` pertence ao fluxo anterior. O retorno semanal consulta o pedido da sessão diretamente no Mercado Pago e os eventos assinados seguem o mesmo processo de conferência. A expiração local por si só não desfaz um pedido no Mercado Pago.

Use a conta compradora legítima no checkout hospedado e confira o evento assinado, a conferência do pagamento pela API, o período na conta e a exportação com sessão. Confira o recebimento do teste em uma caixa autorizada pelo painel Resend. A confirmação administrativa de envio indica aceitação pela API. O estado de entrega deve ser verificado no Resend ou na caixa de entrada. Os estados das assinaturas devem ser conferidos incluindo um novo ciclo, cancelamento e o término do acesso pago.

A Stripe conserva as assinaturas existentes e o portal. A opção de contratação na Stripe usa sua configuração existente como alternativa quando o checkout público do Mercado Pago estiver fechado. As credenciais ficam nos bindings já configurados na Cloudflare.

## Navegação do Estúdio

Os Workers de editor, planos, conta e central importam `./navegacao.mjs`. Ao publicar no Cloudflare, inclua o arquivo de entrada como `main.js` e `navegacao.mjs` como segundo módulo JavaScript no mesmo envio. Preserve os bindings existentes. O Worker do Mercado Pago continua independente.

O destino de contratação é `/estudio-3d/pagamentos/planos/`. Os links antigos com `#planos` e a aba dinâmica do editor apontam para essa página. Ao atualizar o pacote do editor, confira os marcadores em `connectPlanButtons` e teste o clique em Planos a partir de Editor 3D e Meus projetos, inclusive em tela pequena.

O parâmetro `plano` aceita somente `project`, `weekly`, `monthly` e `annual`. Serve para destacar a escolha após a autenticação. A criação de pedido continua dependendo do envio do formulário pelo comprador.

## Projeto avulso

Aplique `migrations/003_project.sql` antes de atualizar os Workers. O novo registro em `studio_mp_project_config` começa com vendas desligadas. O valor 1 de `checkout_enabled` nessa tabela permite a venda quando a conta do Mercado Pago também está aberta. Voltar para 0 oculta novas compras e preserva a conciliação dos pedidos e os direitos adquiridos.

O preço é R$ 9,90 por um projeto durante 24 horas a partir da aprovação, sem renovação. O checkout recebe o identificador do projeto salvo localmente e o SHA-256 da arte e do gerador. O pedido usa a API Orders da conta atual, com referência própria. A autorização em `studio_mp_project_access` não concede Studio completo. A revisão de uma compra deve conferir o vínculo com o usuário, a duração de 86.400 segundos, o identificador do pedido, a transação confirmada e a situação de estorno.

O comprador deve reabrir o projeto no mesmo navegador em Meus projetos. Ajustes de medidas e parâmetros de impressão preservam a arte. Arquivos STL, ZIP e 3MF do avulso passam pela autorização do servidor a cada exportação. A API verifica o identificador e recalcula a assinatura da arte enviada. A geração da malha continua a cargo do editor no dispositivo do cliente.

## Cabeçalho da loja

O Worker `alphafest-navegacao` usa `site/site.mjs` como entrada, `estudio-3d/navegacao.mjs` como módulo relativo e o serviço `MAIN_SITE` vinculado a `alphafest-novo`. O catálogo permanece sob a publicação do Manager. Na zona, mantenha as regras mais específicas do Estúdio e a exceção dos recursos estáticos em `/assets/*`. Para alterações visuais, publique a mesma versão do cabeçalho na loja e nos quatro Workers do Estúdio.
