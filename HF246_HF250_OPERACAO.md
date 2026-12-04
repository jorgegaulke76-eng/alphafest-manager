# HF246–HF250 — Foco operacional AlphaFest

Cinco melhorias conservadoras, usando as fontes existentes e sem alterações em pedidos, mensagens, estoque ou banco:

- **HF246:** as três filas de urgências da Central de Produção são separadas numa única passagem.
- **HF247:** todas as linhas urgentes continuam visíveis; apenas o botão de abertura direta fica indisponível se o número não for único no Histórico completo, estiver ausente ou se o pedido se repetir na prévia. A mensagem de ausência de urgências usa a fila integral, nunca a lista de atalhos.
- **HF248:** o acompanhamento comercial da Anna consolida os totais em uma passagem; informa quando os sinais podem estar limitados a 200 registros.
- **HF249:** a busca da Anna continua em todos os pedidos ativos, mas renderiza 25 por página para reduzir o peso da interface, mantendo a ordem completa.
- **HF250:** quadro de conferência das etapas de produção versus prazos, contado por linha; não representa tempo de mão de obra, capacidade, ou confirmação de produção iniciada.

Segurança: sem alterações de regras oficiais, sem disparos, sem publicidade paga, sem consulta externa. Todos os resultados são sinais para conferência humana. A validação visual do sistema publicado permanece separada da aprovação dos testes.

## Correção de revisão HF247
- O alerta não pode mostrar “nenhuma entrega urgente” quando há linhas vencidas com IDs ambíguos.
- A prévia apresenta até dez linhas e informa quantas permanecem na fila completa; seus totais são de linhas, não necessariamente de pedidos únicos.
- Testes sintéticos cobrem ausência/duplicidade de ID, repetição de número na fila, limite visual e preservação de dados originais.
- Metadados RELEASE_INFO.source_commit referem-se à base do PR; não comprovam o commit publicado. O campo created_at não comprova a data de implantação. A conferência do deployment deve usar evidências independentes do sistema realmente instalado.
