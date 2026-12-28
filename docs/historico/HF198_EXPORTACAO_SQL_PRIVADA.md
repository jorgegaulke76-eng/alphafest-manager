# HF198 — exportação SQL vinculada (preparo, não ativada)

A HF198 disponibiliza `scripts/exportar_sql_privado_hf198.py` para
executar, **somente em executor privado**, os três comandos documentados
do Supabase CLI: roles, schema e data. O destino é um diretório privado
vazio. O programa exige `--execute` para contatar a origem.

**Importante:** a ferramenta foi adicionada ao código, mas não foi usada
para exportar dados de produção. Os testes CI usam somente um runner
simulado e bytes fictícios.

## Pré-requisitos de operação privada

- Executor Linux seguro, sem dados no repositório público ou no CI.
- Supabase CLI instalado, versão e `supabase db dump --help` conferidos.
- CLI autenticado e vinculado **localmente** ao projeto desejado;
  `supabase link` deve ser realizado manualmente em sessão privada.
- Ferramentas e credenciais em canais privados, sem URLs com senha em
  argumentos ou logs.
- Diretório de trabalho e destino privados (0700), destino vazio.

O programa compara a referência do projeto vinculado em
`supabase/.temp/project-ref` com o argumento esperado, para ajudar a
evitar exportação do projeto errado. Isso é uma checagem de contexto
local, não uma autenticação do projeto remoto.

### Primeiro conferir sem exportar

```bash
python scripts/exportar_sql_privado_hf198.py /privado/workspace /privado/saida --projeto REF_DO_PROJETO
```

### Depois, apenas com autorização operacional, exportar

```bash
python scripts/exportar_sql_privado_hf198.py /privado/workspace /privado/saida --projeto REF_DO_PROJETO --execute
```

Gera `roles.sql`, `schema.sql` e `data.sql` via CLI, sem exibir
conteúdo nem senhas; os arquivos são privados. Após conferir cobertura,
essas partes devem ser empacotadas de forma segura, cifradas usando
HF196 e protegidas por HF190/HF191.

## Limites estruturais importantes

- O Supabase CLI `db dump` exclui vários schemas gerenciados como
  `auth` e `storage` no modo padrão. Por isso, **estes três SQLs
  não são prova de backup PostgreSQL completo** e requerem revisão
  do escopo real, inclusive usuários e permissões, antes de restaurar.
- Nenhum arquivo físico do Storage é baixado pela HF198. Uma etapa
  independente precisa enumerar e copiar os bytes dos objetos reais.
- Sem exportação consistente do banco e do Storage na mesma janela,
  não há ponto de recuperação garantido.
- HF198 não cria destino externo, não ativa agendamento, não altera
  banco, não envia dados a terceiros e não comprova restauração.
- Não executar nem publicar exports no GitHub Actions público.
- A operação de produção permanece bloqueada até haver executor,
  destino externo independente, gestão de chaves e plano de restauração.

Documentação:
https://supabase.com/docs/reference/cli/supabase-db-dump
https://supabase.com/docs/guides/storage/management/download-objects
