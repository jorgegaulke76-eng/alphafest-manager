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
