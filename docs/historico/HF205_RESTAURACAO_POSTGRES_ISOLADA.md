# HF205 — recuperação SQL e Storage fictícios em ambiente isolado

A HF205 acrescenta um teste **de restauração efetiva em PostgreSQL 16 temporário**
em um GitHub Actions runner, exclusivamente com conteúdo sintético.

## Sequência validada

1. Cria três arquivos SQL fictícios (roles/schema/data em formato compatível
   com a HF198) e um objeto binário fictício em Storage, incluindo bucket vazio.
2. Gera pacotes privados TAR com HF200/HF202 e uma especificação HF196.
3. Gera uma chave `age` descartável, cifra os pacotes pela HF196 e verifica
   tamanho e SHA-256 de cada arquivo cifrado.
4. Descriptografa com `age` real, lê os TAR somente em memória (sem extrair
   arquivos para caminhos do runner), confere os membros esperados e o
   conteúdo integral dos objetos Storage.
5. Aplica os SQLs recuperados no **banco exclusivamente sintético**
   `hf205_ci`, executado num serviço Docker `postgres:16-alpine`, usando
   cliente `psql` real.
6. Confere duas linhas fictícias restauradas e testa falha de SQL com
   rollback da transação.

O teste é explicitamente **fail-closed**: exige `CI=true`,
`HF205_SOMENTE_FICTICIO=1`, `PGHOST=127.0.0.1`, `PGPORT=5432`,
`PGUSER=hf205_ci`, `PGDATABASE=hf205_ci`. Esses valores são
configurados apenas no job de CI. Não há segredos empresariais nem
necessidade de projeto Supabase vinculado.

## O que isto NÃO demonstra

- Não é restauração do Manager real, nem um ambiente Supabase homologado.
- `roles.sql` sintético contém um comando inofensivo, **não** reproduz
  papéis, grants, extensões e políticas reais.
- Não confirma cobertura de `auth`, `storage`, configurações da plataforma,
  Edge Functions, RLS, integrações ou dependências da aplicação.
- Não garante backup transacional consistente SQL+Storage nem imutabilidade
  remota; HF204 valida apenas declarações de janela.
- Não recupera bytes Storage em buckets remotos; confere o conteúdo
  criptografado recuperado offline e a correspondência dos objetos.
- Não executa exportação real, não toca a produção, não cria agendamento
  ou serviço pago.

A próxima etapa deverá ser uma recuperação de um **backup real existente**
em infraestrutura privada de homologação com avaliação de compatibilidade,
restrita a um escopo e plano operacional aprovados. Nunca usar bytes reais
em GitHub Actions público.

Documentação:
https://supabase.com/docs/guides/self-hosting/restore-from-platform
https://supabase.com/docs/guides/storage/s3/compatibility
