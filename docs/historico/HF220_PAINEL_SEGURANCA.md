# HF220 — Painel de seguranca operacional e backups

A tela existente **Configuracoes → Nucleo Profissional → Saude do sistema** agrega sinais de diagnostico local e separa registro de backup de prova de recuperacao.

## O que aparece
- Conexao Supabase reportada pelo indicador interno (sem teste de gravacao).
- Registro interno recente, ausente ou invalido de backup.
- Integridade de arquivo real: **nao comprovada**.
- Copia externa independente: **nao verificada**.
- Cobertura de PostgreSQL e Storage: **nao verificada**.
- Restauracao isolada real e completa: **nao comprovada**.
- Proxima prioridade operacional baseada apenas nos sinais validos.

Este painel nunca acessa bancos, executa backup, consulta armazenamento externo, testa credenciais, imprime mensagens de erro ou expõe dados de clientes. Mesmo um registro interno recente **nao** gera selo verde de recuperacao.

Os testes offline usam entradas sinteticas; nenhuma confirmacao de backup real, restauracao ou publicacao do Manager resulta desses testes. A disponibilizacao da interface publicada exige verificacao separada.
