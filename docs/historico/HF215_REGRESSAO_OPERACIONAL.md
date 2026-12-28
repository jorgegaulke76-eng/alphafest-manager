# HF215 — regressões operacionais do site e dos pedidos

Até HF214, o fluxo de segurança de backups cresceu muito. A HF215
introduz um teste de regressão diretamente relacionado ao **uso diário
do Manager e do site AlphaFest**, sem tocar nos dados reais.

O GitHub Actions usa somente fixtures sintéticas e verifica:

1. **Depoimentos**: disposição responsiva e preservação dos textos.
2. **Mobile**: criação de imagens WebP apropriadas ao celular, com
   fallback de desktop intacto e sem recuperar imagens privadas.
3. **Pedidos**: conferência de aprovados, entregues, pagos,
   duplicidades e valores inconsistentes sem alterar a Fonte Única.

O workflow é ativado quando esses módulos, seus testes ou o próprio gate
forem alterados em pull requests para `main`, e em pushes da branch
de implementação. Faz checkout sem credenciais persistentes e deixa
variáveis Supabase/Cloudflare vazias.

**Não é teste end-to-end de produção:** não abre o Manager publicado,
não usa dados de clientes e não verifica o funcionamento real da
Cloudflare, do Telegram ou de outros serviços externos. Evita regressões
simples antes do merge, mas não substitui homologação visual.
