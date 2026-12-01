# HF158 — critérios para armazenamento externo de backup

## Evidências de 01/12/2026
- Rodapé HF157 sincronizado.
- Repositório GitHub AlphaFest Manager público e branch `main` sem proteção; HF86 segue bloqueado por segurança.
- Supabase AlphaFest usa plano Free; backups diários gerenciados não estão incluídos no plano (documentação oficial: https://supabase.com/docs/guides/platform/backups).
- Não há prova de exportação integral do PostgreSQL, dos objetos Storage nem teste de restauração isolada.

## Pré-requisitos antes de escolher e ativar destino externo
1. **Separação**: destino privado independente do GitHub e do projeto Supabase; não disponibilizar arquivos via repositório público ou links abertos.
2. **Permissões**: credenciais de acesso mínimo e isoladas em executor privado; não registrar chaves ou conteúdo de clientes nos logs.
3. **Integridade e sigilo**: criptografia autenticada antes do envio, manifesto autenticado e chaves de recuperação armazenadas fora do executor.
4. **Retenção e proteção contra exclusão**: definir dias de retenção de acordo com necessidades e custos, evitar que uma credencial comprometida apague todas as cópias.
5. **Monitoramento**: alertar quando não houver cópia recente, sem marcar apenas uma tentativa como sucesso.
6. **Cobertura**: PostgreSQL completo + bytes dos objetos dos três buckets do Storage; logs e metadados não substituem arquivos.
7. **Recuperação**: testar em homologação isolada a restauração dos dados, objetos e permissões. Não sobrescrever produção.

## Limites da HF158
`destino_backup_hf158.py` recebe apenas **declarações** desses critérios e rejeita opções ausentes, números de dias inválidos e valores não booleanos. Pode indicar que uma proposta está pronta para revisão, mas **não valida serviços, planos, segurança externa, custo, existência de arquivo, integridade real ou recuperação**.

Não cria contas, recursos, credenciais, cobranças, agendamentos, backups ou armazenamento. A ativação depende de escolha de destino e de validação administrativa.
