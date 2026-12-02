# HF200 — integração offline de exportações SQL e Storage

A HF200 fornece a conexão operacional entre as saídas das ferramentas
HF198 (roles/schema/data SQL) e HF199 (arquivos físicos do Storage) com
o empacotador cifrado HF196.

**Nenhuma exportação real foi executada e não existe ainda backup completo
nem restauração validada.**

## Fluxo de trabalho — apenas executor Linux privado

Antes, o operador deve obter e revisar exportações legítimas, consistentes
e completas, em diretórios com permissão 0700 e arquivos 0600:
- `roles.sql`, `schema.sql` e `data.sql` da HF198;
- `inventario_storage.json` e todos os arquivos de objetos da HF199.

O gerador valida a presença dos três SQLs, os buckets declarados, nomes de
objetos únicos e os hashes SHA-256/tamanhos locais. Os nomes originais
dos objetos são preservados somente **dentro do tar privado**.

A verificação sem escrita é padrão:

```bash
python scripts/preparar_pacotes_backup_hf200.py /privado/sql /privado/storage/inventario_storage.json /privado/pacotes --app-rows 45
```

Para gerar os arquivos locais, após auditoria no executor privado:

```bash
python scripts/preparar_pacotes_backup_hf200.py /privado/sql /privado/storage/inventario_storage.json /privado/pacotes --app-rows 45 --execute
```

A saída consiste em `postgres.tar` (três SQLs), um `bucket-N.tar` por
bucket (objetos binários e mapeamento de nomes) e
`especificacao_hf196.json`, compatível com HF196. Os arquivos permanecem
**EM CLARO** até serem cifrados; devem ficar somente em disco privado,
sem exposição via GitHub, logs, uploads ou automações públicas.

## Após essa etapa

1. Cifrar os arquivos locais com HF196 usando age real e chave pública
   aprovada, em diretório independente privado.
2. Autenticar o manifesto com HF191 e conferir hashes com HF190.
3. Transferir **somente os cifrados** a destino externo privado e com
   proteção contra exclusão e retenção.
4. Restaurar em ambiente isolado e verificar a consistência/funcionalidade
   dos dados e dos arquivos com as ferramentas HF192–HF194.

## Limitações importantes

- Os três SQLs da HF198 **não asseguram cobertura integral** de Auth,
  Storage metadata, customizações, extensões ou permissões.
- A HF199 não prova um snapshot consistente quando arquivos são alterados
  durante a cópia; o empacotamento também não resolve esse risco.
- A HF200 lê os bytes dos objetos em memória antes da criação dos tar;
  **não usar para arquivos grandes ou alto volume sem versão em streaming
  com limites apropriados e teste de consumo**.
- O inventário Storage não é autenticado antes da HF200. Uma origem
  comprometida pode forjar conteúdo e hashes; conferir origem e
  autenticidade em executor confiável.
- Os arquivos tar são contêineres **não criptografados**: não compartilhar.
  Não restaurar membros de tar sem validação de segurança contra caminhos
  maliciosos em ambiente isolado.
- Retenção, custos, chaves, isolamento da máquina, testes com o PostgreSQL
  e a restauração do Manager continuam pendentes.
- Não altera produção, não ativa HF86, não configura Secrets nem cron.
- `backup_completo` e `restauracao_comprovada` permanecem falsos.

Documentos: HF196_EMPACOTAMENTO_OFFLINE.md, HF198_EXPORTACAO_SQL_PRIVADA.md,
HF199_EXPORTACAO_STORAGE_PRIVADA.md.
