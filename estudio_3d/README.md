# AlphaFest Studio 3D

O primeiro gerador é Cortador + Carimbo. O navegador converte a arte em contornos e monta as peças com Manifold. A prévia usa Three.js e oferece renderização em Canvas quando WebGL está indisponível. O plano Grátis permite gerar modelos, visualizar as peças e guardar projetos no navegador. O plano Studio acrescenta arquivos STL em milímetros, exportação em ZIP e uma biblioteca na conta.

## Executar

Use Node.js 24 ou mais recente.

```sh
npm ci
npm run dev
```

Para servir a versão compilada:

```sh
npm run build
npm start
```

A porta padrão é 3000. As contas e os projetos na nuvem usam SQLite em `STUDIO_DATA_DIR`, com padrão `data/`. Para produção, mantenha esse volume persistente e faça backup. O editor funciona sem uma conta. O exemplo é uma arte sintética.

## Integração no site AlphaFest

Execute `npm ci` e `npm run build:site` em `estudio_3d/` para atualizar os arquivos desenvolvidos em `assets/estudio-3d/`. O Manager inclui os arquivos compilados no ZIP público e gera `/estudio-3d/` com o cabeçalho, menu e rodapé oficiais. A página de Impressão 3D aponta para o editor e o botão Pedir fabricação usa o formulário existente.

O pacote estático executa a modelagem e salva projetos localmente. A integração com contas só aparece quando `estudio_page` recebe um `api_path` da própria origem, encaminhado para as rotas `/api` deste serviço. Quando essa API estiver disponível, configure `STUDIO_MOUNT_PATH=/estudio-3d/` e use só a origem HTTPS em `APP_BASE_URL` para que o checkout retorne à área integrada. O código do servidor nunca entra no ZIP estático. A publicação segue o fluxo completo de Catálogo e Galeria no Manager.

## Configurar assinaturas

Copie `env.example` para `.env` ou defina as variáveis no serviço de hospedagem. Use uma conta Stripe com dois preços recorrentes em BRL para o plano Studio, um mensal e um anual.

- Defina `APP_BASE_URL` com o endereço HTTPS do site.
- Configure `STRIPE_SECRET_KEY`, `STRIPE_STUDIO_MONTHLY_PRICE_ID` e `STRIPE_STUDIO_ANNUAL_PRICE_ID`.
- Configure o webhook `POST /api/billing/webhook` com a assinatura `STRIPE_WEBHOOK_SECRET` e os eventos `checkout.session.completed`, `customer.subscription.created`, `customer.subscription.updated` e `customer.subscription.deleted`.
- Habilite o Portal do Cliente no Stripe. Teste compra, cancelamento e confirmação de assinatura com as chaves de teste antes da publicação.

O plano Studio tem preço de lançamento de R$ 39,90 por mês e R$ 399,00 por ano. Sem integração de pagamentos, a página exibe esses valores e sinaliza que a assinatura está em preparação. Com a integração ativa, o site consulta os valores no Stripe. A liberação do plano acontece pelo webhook com assinatura validada e consulta da assinatura no Stripe.

Para conceder acesso vitalício ao titular, configure `STUDIO_LIFETIME_MEMBER_ID` no serviço de contas com o identificador interno de sua conta após verificar a identidade. Essa concessão libera os recursos do plano Studio sem gerar cobrança no Stripe.

As contas da prévia usam senha e sessão local. Antes de oferecer cadastro público, inclua verificação de e-mail e recuperação de acesso.

## Medidas

A folga é aplicada por lado à abertura interna do cortador. As referências externas medem a ponta da lâmina e a alça pode avançar para fora dessa medida. No formato retangular, a largura e a altura são medidas na abertura interna. O chanfro é representado em níveis de até aproximadamente 0,18 mm. Em **Essencial**, a opção **Adicionar puxador** inclui uma peça avulsa com base plana para colar à borda do cortador. O diâmetro inicial é de 12 mm e a altura inicial é de 8 mm. Ambos são ajustáveis. O puxador aparece na prévia e é exportado no próprio STL e no ZIP do conjunto.

Em **Peças**, o nome AlphaFest pode ser gravado na face da aba oposta à lâmina e no verso do carimbo. Cada gravação é opcional e usa as letras da marca oficial. **Ver verso** mostra a região rebaixada antes da exportação. O espelhamento atua na estampa enquanto a escrita comercial permanece legível no verso.

Em **Peças**, **Largura da aba externa** regula o avanço da base do cortador em milímetros. Use 0 mm para remover a aba. **Largura da margem do carimbo** regula a distância mínima do desenho até a borda da base ou até a parte interna da borda opcional. **Adicionar borda ao carimbo** inclui um contorno com largura e altura próprias. O aro começa com 1,2 mm de largura e 3,2 mm de altura. Em **Estampa cavada**, a altura do aro controla a profundidade do contorno. A aba e a borda preservam a folga de encaixe.

Em **Carimbo**, **Altura da estampa (imagem)** controla a altura do relevo acima da base ou a profundidade do desenho cavado. **Remover aro da imagem** retira um contorno fechado da arte quando ele pode ser separado. A opção também reconhece aros redondos ou ovais ligados ao desenho. A remoção atua só na face do carimbo. O editor mostra um aviso quando não identifica um aro separável.

Os metadados e ajustes padrão ficam em `web/src/generators.js`. O worker associa cada gerador à sua função de modelagem. O gerador atual implementa seis formatos, base e relevo, estampa cavada, lâmina com chanfro, alça, margem, espelhamento e edição de traços.
