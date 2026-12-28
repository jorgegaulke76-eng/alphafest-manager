# HF207 — inventário PostgreSQL independente e privado

A HF207 acrescenta uma **ferramenta opt-in de descoberta de catálogo**.
Ela coleta somente nomes de objetos de metadados do PostgreSQL usando
uma consulta SELECT fixa aos catálogos `pg_catalog` e `pg_policies`,
sem retornar dados de clientes, linhas de tabelas ou senhas. A descoberta
de um objeto **não significa que o objeto ou seus registros estejam no backup**.

## Limites de operação

- Por padrão, sem `--execute`, **não contata banco nem gera inventário**.
- A execução real, somente após autorização operacional, requer computador
  privado e `psql` instalado, `PGHOST`, `PGUSER` e `PGDATABASE`
  configurados localmente. Não aceita URL/senha como argumento.
- Usa `psql -X -w` e `PGOPTIONS` configurado pelo processo:
  `default_transaction_read_only=on`, timeout de comando de 15 s e
  timeout de lock de 5 s. Exige conta dedicada de leitura mínima; o
  script não cria essa conta nem muda permissões.
- Rejeita diretórios e chaves sem permissões privadas 0700/0600,
  protege destino preexistente, limita a 30 mil objetos e 4 MiB.
- Necessita chave HMAC local com >=32 bytes de entropia secreta, gerada
  em ambiente privado. A chave não pode ser publicada.
- Nome, esquema, nome da função/trigger e detalhes são transformados em
  **identificadores opacos HMAC-SHA256** antes de gravar o inventário
  compatível com o **escopo esperado** da HF206.
- O resumo exibe apenas quantidades. Não executa backup, restauração
  ou escrita SQL. Nunca enviar a saída privada ou chave ao GitHub.

Exemplo **somente para planejamento**:

```bash
python scripts/inventariar_catalogo_postgres_hf207.py /privado/esperado.json /privado/hmac.key --projeto projeto_ficticio --snapshot aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
```

A execução efetiva exige acrescentar `--execute` somente no executor
privado e após autorização. Não há execução real nesta HF.

## Cobertura e ressalvas

O inventário distingue relações de aplicação, relações `auth`,
relações `storage`, políticas RLS/Auth, funções, triggers e extensões.
São **objetos esperados**, não dados comprovadamente exportados.
Funções sobrecarregadas podem receber IDs diferentes por OID e os IDs
HMAC dependem da mesma chave em todas as comparações. Nenhum inventário
real pode ser criado no runner público.

**Não cobre** bytes Storage, usuários Auth presentes, conteúdo de
tabelas, roles/grants, configurações externas, segredos, Edge Functions,
migrações, histórico, transações simultâneas ou destinos externos.
A consulta só revela objetos visíveis para a conta usada; restrições
de permissões, views e catálogos podem omitir dados. Até que uma
conferência independente seja realizada, não há prova de cobertura
completa nem recuperabilidade.

O procedimento de backup e restauração de produção continua desativado.

Documentação:
https://supabase.com/docs/guides/self-hosting/restore-from-platform
https://supabase.com/docs/reference/cli/supabase-db-dump
