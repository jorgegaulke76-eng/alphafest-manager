# HF203 — detecção de mudanças durante a exportação do Storage

A HF203 melhora o exportador privado HF199 com **duas listagens do S3**.

## Mudanças implementadas

O script agora realiza uma primeira listagem completa e paginada de cada
bucket, registrando as chaves e metadados **Size, ETag e LastModified**. Durante
o download, `get-object` usa `--if-match ETag`, conferindo também o ETag
retornado e o tamanho recebido. Após baixar os arquivos, uma segunda listagem
completa compara os conjuntos de objetos e os três metadados, além de repetir
a listagem dos buckets.

Se um objeto desaparecer, for adicionado ou tiver alterado seu ETag, tamanho
ou LastModified entre passagens, a operação falha **sem salvar o inventário**
e remove somente os arquivos locais criados naquele procedimento.

A listagem segue paginada, inclusive em buckets vazios, e os arquivos
baixados recebem SHA-256 dos **bytes reais**. Mantida a execução
desativada por padrão (sem `--execute`) e com credenciais S3 apenas em
executor privado.

## Escopo dos testes

Testes com cliente S3 totalmente fictício cobrem duas passagens,
paginação, bucket vazio, objeto duplicado, objeto novo/removido, ETag
alterado, ETag de download divergente, tamanhos incompatíveis, falha
remota, diretórios ocupados e ausência de operação no dry-run.

**Não há dados reais, credenciais, egress ou chamadas Supabase no CI.**

## Limitações fundamentais

- Supabase Storage S3 **não oferece versionamento S3 de buckets**.
- Duas listagens e ETag condicional reduzem o risco de mudança não detectada,
  mas **não provam snapshot transacional**: objetos podem mudar e voltar
  entre as leituras. Um ETag pode não ser um hash SHA-256 do conteúdo.
- O procedimento **não sincroniza uma fotografia do Storage com a transação
  do PostgreSQL**. É necessário congelamento coordenado de escrita,
  procedimento de snapshot consistente ou reconciliação independente.
- O download S3 é de leitura, mas tráfego e operações podem consumir cotas.
- O exportador segue privado e manual; não ativa HF86 nem executa cópia de
  produção. Sem destino externo independente ou restauração validada,
  `backup_completo` e `restauracao_comprovada` permanecem falsos.

Referências oficiais:
https://supabase.com/docs/guides/storage/s3/compatibility
https://supabase.com/docs/guides/storage/s3/authentication
