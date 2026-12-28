# HF196 — empacotamento de exportações pré-existentes com age

A HF196 acrescenta uma **ação local real**, que pode cifrar dados
**já exportados em um executor privado Linux**. Não tem credenciais de
Supabase, não abre conexão de banco, não baixa objetos, não publica
arquivos e não ativa agendamento.

## Atenção à cobertura
Uma única exportação SQL pode ser incompleta. A documentação atual do
Supabase recomenda usar ferramentas próprias do provedor para a
migração, porque `pg_dump` bruto pode incluir estruturas internas
indesejadas. Credenciais, configuração externa de Auth, Edge Functions,
roles e Storage podem exigir passos separados.

O empacotador **não** garante que as exportações correspondem a todo o
banco nem que os bytes dos objetos estão completos. Nesse estágio,
`restauracao_comprovada` é sempre falso.

## Uso somente em executor privado
O operador deve antes obter exportações completas por procedimento
confiável e conferir versão e opções das ferramentas com `--help`.
Os arquivos exportados precisam estar sob diretório privado (0700),
com permissão 0600 e sob o usuário executor. É responsabilidade desse
executor apagar com segurança o material em claro, de acordo com
política local, **depois** da conferência e cópia autenticada.

Preparar diretório de saída vazio e privado (0700) e um
`especificacao.json` também privado (0600):

```json
{
  "versao": 1,
  "arquivos": [
    {"tipo":"postgres","id":"db","arquivo_local":"/privado/exportacao/postgres.sql","app_data_rows":45},
    {"tipo":"storage","id":"bucket-um","arquivo_local":"/privado/exportacao/bucket-um.tar","bucket":"bucket-um","objetos":10}
  ]
}
```

O exemplo contém valores ilustrativos e deve listar **um pacote de
PostgreSQL e um pacote por bucket** com os valores coletados durante
a exportação. Não inserir essa especificação real no GitHub.

Fornecer a **chave pública age do destinatário** na variável de ambiente
`ALPHAFEST_BACKUP_AGE_RECIPIENT`, nunca a chave privada de decifragem
em execução ou no repositório.

Validar SEM cifrar:

```bash
python scripts/empacotar_backup_privado_hf196.py /privado/especificacao.json /privado/saida
```

Após a revisão dos arquivos, autorizar a **cifragem local** explicitamente:

```bash
python scripts/empacotar_backup_privado_hf196.py /privado/especificacao.json /privado/saida --execute
```

O comando chama `age` através de entrada padrão e gera apenas arquivos
`.age` e `manifesto.json` privados; não passa senhas ou URLs como
argumentos. Não cifra os nomes de buckets no manifesto. O manifesto
contém contagens e deve permanecer privado.

**Próxima etapa obrigatória:** assinar o manifesto com HF191 em executor
confiável, guardar cópias e chaves em destinos independentes e conferir
integridade HF190/HF191. O operador deve comparar inventários HF192 e
comprovar a recuperação real em ambiente isolado.

## Salvaguardas e limitações

- Não sobrescreve arquivos nem utiliza diretório de saída não vazio.
- Falhas de cifragem removem apenas os arquivos que acabaram de ser criados
  naquele procedimento, preservando exportações de origem.
- Os testes GitHub usam um executor **fictício** e **não validam a força
  da cifragem age**. Uma execução real exige `age` instalado e validação
  com decriptação independente em homologação.
- Um pacote gerado localmente **não é um backup externo** até ser
  copiado para destino privado independente, com retenção e teste de
  recuperação. O PR não executa essa transferência.
- Não altera produção, configura Secrets, ativa tarefas agendadas,
  modifica o workflow HF86 ou contrata serviços.

Docs:
https://supabase.com/docs/guides/platform/backups
https://supabase.com/docs/guides/self-hosting/restore-from-platform
