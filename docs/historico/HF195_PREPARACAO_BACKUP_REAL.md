# HF195 — preflight operacional para backup externo completo

**Estado: código de preflight local disponível; nenhum backup ou restauração real.**

A HF195 encerra a sequência de validadores puramente teóricos com uma
checagem local executável das pré-condições mínimas de um ambiente futuro.
O resultado nunca é autorização automática para capturar dados reais.

## Premissas e evidências já existentes

- Em 02/12/2026 o projeto AlphaFest do Supabase foi identificado como ativo
  no plano Free. Os backups diários gerenciados não fazem parte desse plano.
  https://supabase.com/docs/guides/platform/backups
- O repositório alphafest-manager permanece público; HF86 continua bloqueada.
- HF190–HF194 oferecem ferramentas offline de hashes, autenticidade,
  inventários e restrições de acesso a arquivos.
- Não existe prova de dump PostgreSQL completo, cópia dos bytes de todos
  os buckets, armazenamento externo privado nem recuperação isolada.

## Execução em Linux privado, sem conexão e sem banco

Preparar dois diretórios separados e exclusivos do executor, com permissões
0700, em ambiente administrado. O destino indicado aqui é **apenas pasta
local de preparação**, não substitui armazenamento externo independente.
Instalar versões compatíveis e auditadas de PostgreSQL client (pg_dump e
pg_restore) e da ferramenta de cifragem age.

No executor privado, configurar apenas as chaves HMAC de 32 bytes para
testar a presença e a forma dos segredos, com armazenamento seguro separado.
**NUNCA** inseri-las em arquivos versionados, screenshots, chats ou logs.
Preflight não confirma a procedência ou segurança efetiva dessas chaves.

```bash
python scripts/preflight_backup_hf195.py /privado/trabalho /privado/destino-local
```

A ferramenta verifica diretórios privados distintos, comandos presentes no
PATH, formato das duas variáveis HMAC e pelo menos 2 GiB livres na pasta de
trabalho. Não lê o valor das chaves para exibição, não executa utilitários,
não contata rede e não acessa documentos de clientes.

## Ações operacionais que ainda bloqueiam cópia real

1. Selecionar executor privado confiável, com sistema atualizado e
   permissões adequadas. Testar versões do cliente PostgreSQL e age.
2. Definir destino **externo e independente** de GitHub e Supabase, privado,
   com retenção, custos conhecidos e proteção contra exclusão.
3. Preparar credenciais limitadas do PostgreSQL e Storage em canal privado,
   sem expô-las ao código público ou a assistentes.
4. Definir e executar exportação do banco, identificando schemas, roles,
   funções, políticas e extensões não cobertos pela ferramenta de dump.
5. Exportar os bytes reais de todos os objetos do Storage, inclusive privados.
6. Cifrar antes de transferir, testar chaves de recuperação e validar a
   autenticidade dos manifestos HF190–HF193.
7. Restaurar em ambiente isolado, conferir permissões, linhas, objetos e
   capacidade de abrir o Manager; nunca sobrescrever produção.
8. Definir monitoramento, retenção e periodicidade depois da primeira
   recuperação comprovada.

O preflight retorna `backup_autorizado: false`,
`backup_executado: false` e `restauracao_comprovada: false` em
**todos** os casos, inclusive quando os requisitos locais estão presentes.

Não ativa serviços pagos, agendamentos, credenciais ou integração. A HF195
não altera o Supabase nem o site e não modifica o workflow HF86.
