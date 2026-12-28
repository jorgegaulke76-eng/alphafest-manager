# HF219 — sinais orgânicos de interesse nos produtos

A HF67 já sugeria testes orgânicos baseados em vendas aprovadas.
A HF219 acrescenta uma segunda evidência **separada**: o campo
`produto_interesse` registrado explicitamente nos atendimentos do Manager.

## Como o sinal funciona

A análise recebe os mesmos registros que o módulo de oportunidades já
consulta, o relatório consolidado **HF66** e o Catálogo Oficial existente.
Não pesquisa a internet, não usa analytics de visitantes e não modifica
cadastros, vendas, imagens, preços ou campanhas.

Para que um produto apareça entre os destaques da HF219, é preciso:

1. Estar ativo e marcado como `PublicarSite = True` no Catálogo Oficial.
2. Ter correspondência **exata normalizada**, por nome ou alias, sem
   ambiguidade com outros produtos publicados.
3. Constar como interesse explícito em **pelo menos três registros com IDs
   únicos**, excluindo IDs ausentes/duplicados e etapas Spam, Duplicada,
   Recusada e Descartada.

As propostas aprovadas continuam sendo contabilizadas pelo agregador
**HF66**, que desconsidera números de propostas repetidos. Como o HF66
oferece contagens por nome e não os IDs de cada pedido por nome/alias,
a HF219 **não soma** diferentes denominações. Usa a maior contagem
individual como *limite inferior* conservador. Assim, não cria um falso
número de vendas quando o mesmo pedido menciona aliases diferentes.

- Com **3+ atendimentos com interesse** e **3+ pedidos aprovados**
  (limite inferior), a ferramenta sugere testar um **post orgânico
  manual**, somente com imagens oficialmente autorizadas.
- Com **3+ atendimentos** e menor amostra de aprovação, sugere
  conferir fotos, descrição e disponibilidade do produto. Não declara
  tendência ou venda comprovada.
- Com menos de três IDs únicos, não destaca a amostra isolada.

## Segurança e limites

A tela **Clientes → Multicanal → Produtos e vendas aprovadas** exibe
até cinco sugestões, sem nomes de clientes, números de pedidos, telefones
ou textos livres de atendimento. Exibe também contagens agregadas dos
registros excluídos por falta de ID, duplicidade, nome ambíguo ou
ausência de correspondência oficial.

Interesse registrado não significa visita ao site, cliente único,
compra, lucro ou causalidade. O painel não tem credencial de campanha,
não publica, não dispara WhatsApp, não altera o catálogo e não executa
ações automáticas. Os testes usam apenas registros e produtos fictícios.

A versão implementada está no repositório Manager. Ela não implica
publicação do site nem prova que a interface já tenha sido
sincronizada em toda implantação.
