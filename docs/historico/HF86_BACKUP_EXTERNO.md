# HF86 — Cópia cifrada externa do AlphaFest (ativação bloqueada por padrão)

## Status
Código e testes prontos. **Não há backup diário ativo enquanto o repositório for público ou a branch principal não estiver protegida.** Nenhuma chave é configurada neste PR.

## Como a cópia funciona
- O executor lê os documentos operacionais da tabela `public.app_data` via Supabase REST, usando credencial **somente no servidor**.
- A consulta é a um único snapshot REST, com limite máximo de 1.000 linhas e validação das chaves essenciais. O serviço recusa exportações vazias, truncadas ou incompletas.
- Exclui backups antigos `backup_*` e `backups_index` para evitar acumulação recursiva.
- Comprime o JSON em memória e cifra com AES-256-GCM, usando nonce aleatório e autenticação. Grava **somente** arquivo `.afbak`, nunca `.json` decifrado.
- Lê a cópia de volta e valida estrutura, chave e autenticação antes do upload. Os logs contêm apenas contagem, tamanho e SHA-256 do arquivo cifrado.
- O arquivo criptografado é guardado em GitHub Actions Artifacts por apenas **7 dias**, sob as políticas aplicáveis ao repositório.

## Limitações importantes
- Esta cópia é **parcial**: não exporta schema PostgreSQL, Auth, Storage, Storage metadata, imagens do catálogo, biblioteca 3D, Edge Functions ou segredos.
- Não é uma estratégia suficiente de disaster recovery ou restauração de todo o Supabase. Para isso são necessários `pg_dump`, backup de Storage e teste de restauração em projeto isolado.
- Criptografia testada não significa restauração do serviço testada. Uma chave AES perdida torna os arquivos irrecuperáveis.
- O workflow não oferece armazenamento independente de longo prazo. Depois da ativação, planejar destino externo privado com retenção maior, sem permitir upload para repositório público.
- Não resolve backup histórico do Manager. O agendamento antigo dentro da sessão Streamlit permanece inalterado; se desligado não significa garantia de execução.

## Pré-requisitos **antes** de habilitar
1. Revisar histórico do repositório e integrações; torná-lo **privado** somente após confirmar compatibilidade Streamlit e GitHub.
2. Habilitar proteção da branch `main`, revisão de PR, exigência de CI e bloqueio de alterações diretas.
3. Revisar segredos existentes; criar credencial do Supabase com privilégio mínimo possível (a chave service_role deve permanecer estritamente no executor). Nunca incluir chaves em PR, issue ou conversa.
4. Configurar manualmente nos GitHub Actions Secrets:
   - `ALPHAFEST_BACKUP_SUPABASE_URL` = URL HTTPS do projeto AlphaFest autorizado.
   - `ALPHAFEST_BACKUP_SERVICE_KEY` = credencial de servidor **somente em Secret**.
   - `ALPHAFEST_BACKUP_AES_KEY_B64` = 32 bytes aleatórios codificados em Base64; guardar uma cópia offline e protegida fora do GitHub.
5. Executar o workflow manualmente, conferir artifact cifrado e fazer verificação de decifragem em máquina/projeto isolado, sem gravação em produção.
6. Confirmar custos, limite de artifacts e cron do GitHub no plano atual antes da ativação operacional.
7. Após validação, o cron atual é `10 1 * * *` (01:10 UTC, 22:10 em Itatiba durante horário padrão UTC-3). GitHub schedules são best-effort, não garantidos no minuto exato.

## Segurança por padrão
O workflow `.github/workflows/hf86-backup-cifrado.yml` **só roda se o GitHub identificar o repositório como privado E a referência `main` como protegida**. Se qualquer condição falhar, não consulta clientes, nem lê Secrets, nem publica arquivo. Esta decisão é intencional.

## Versão e rollback
- Código no GitHub poderá ser marcado HF86 via rotina central de versão, sincronizando `VERSAO`, `VERSAO.txt` e `RELEASE_INFO.json`.
- A HF86 não precisa publicar novamente o site público Cloudflare.
- O workflow de backup não altera registros de clientes, orçamento, produção, preços ou dados do Supabase.
- É possível desabilitar o workflow sem restauração de dados, pois nenhuma gravação em banco é executada.

## Pendências após esta HF
- Revisão histórica de secrets + branch protection.
- Configuração manual do executor e armazenamento externo independente.
- Dump integral dos bancos e buckets.
- Prova de restauração em homologação isolada.
- Monitoramento externo para alertar caso um backup não aconteça.
