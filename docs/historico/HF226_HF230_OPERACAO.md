# HF226–HF230 — qualidade e confiabilidade da operação

Cinco melhorias no **Painel Executivo**, com execução explicitamente manual da conferência extra. Preservam a Fonte Única e não tocam o banco de produção.

- **HF226:** medição pontual do tempo de cálculo da conferência complementar (não mede o boot, não é benchmark nem promessa de ganho de velocidade).
- **HF227:** reorganização dos cinco indicadores de Operação e Atendimento em grupos de 3 e 2 colunas, que podem se empilhar no celular. A tela publicada não foi validada visualmente.
- **HF228:** total agregado de cadastros sem número, possíveis números repetidos, marcadores ambíguos, conflitos de alias e demais sinais fornecidos pela HF217. Alertas se sobrepõem; nenhum equivale automaticamente a erro financeiro ou pedido distinto.
- **HF229:** acompanhamento agregado de tarefas ativas do Fluxo, atrasos, entregas previstas hoje e datas ausentes; contagem por **tarefa**, não por pedido. Não muda etapas nem agenda.
- **HF230:** orientação conservadora de conferência cruzando os sinais da HF228 e a fila da HF229. Não valida restauração de backups, disponibilidade das integrações ou situação financeira.

A conferência fica em expander recolhido no Painel Executivo e somente calcula após clique. O resultado é mantido temporariamente na sessão Streamlit, sem persistência. Para atualizar a leitura, execute o diagnóstico novamente.

## Limites de segurança

Não realiza envios de WhatsApp/Telegram, anúncios, alterações em clientes, pedidos, pagamentos, produção, catálogos, site ou serviços pagos. Não expõe nomes, contatos nem números de pedidos. Os testes e regressões usam dados sintéticos e não comprovam o estado da instalação publicada.

A versão HF230 será sincronizada nos três arquivos `VERSAO`, `VERSAO.txt` e `RELEASE_INFO.json`. A incorporação depende de CI aprovado.
