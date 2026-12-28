# HF217 — Alertas conservadores de consistência de pedidos

Adiciona cinco sinais **somente leitura** dentro do expander existente
**Clientes → Multicanal → Resultados → Conferência de pedidos, pagamentos e
entregas**. A ferramenta recebe o mesmo Histórico usado pela HF189 e
respeita a Fonte Única de Status em `proposal_status.py`.

## Sinais exibidos

- Número de proposta repetido com marcadores oficiais diferentes;
- Campos antigo/atual de mesmo status com valores booleanos conflitantes;
- Marcadores textuais incomuns que merecem revisão humana;
- Pedido marcado como cancelado pelo cliente mas com progresso registrado;
- Pedido marcado Entregue sem `Pronto` explícito no dado original.

**Importante:** o último caso não é erro operacional: a Fonte Única
considera que `Entregue` implica `Pronto`. É uma oportunidade de
conferir dados legados, não de desfazer entrega.

A conferência não apresenta nomes, números de proposta, telefones,
mensagens ou informações pessoais, somente totais agregados.
Um mesmo registro pode apresentar vários sinais, portanto
`alertas_para_conferencia` **não representa total de pedidos
diferentes**, nem comprova erro financeiro.

O painel não grava, não ajusta status, não remove registros e não envia
mensagens. As indicações sobre cancelamento/pagamento são critérios
de conferência e **não** afirmação de dívida. Propostas com números
duplicados continuam fora das métricas operacionais confiáveis da HF189.
Os testes do GitHub usam exclusivamente registros fictícios.

## Etapa operacional seguinte

Usar a auditoria do Histórico para confirmar registros problemáticos
em contexto; corrigir somente mediante ação administrativa já existente
e revisão consciente. Não iniciar saneamento automático de dados antigos.
