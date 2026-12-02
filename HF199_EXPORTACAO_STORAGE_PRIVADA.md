# HF199 — exportação de objetos reais do Storage em executor privado

## O que esta versão disponibiliza
`scripts/exportar_storage_s3_privado_hf199.py` usa **AWS CLI + endpoint
S3 do Supabase Storage** para listar buckets, percorrer todas as páginas
(`ContinuationToken`) e baixar os bytes dos objetos, inclusive buckets
privados quando as credenciais privadas autorizadas permitirem acesso.

A ferramenta:
- compara o conjunto de buckets encontrados com o informado pelo operador;
- detecta IDs de objetos duplicados em diferentes páginas;
- confere o tamanho retornado pela listagem e pelo download;
- calcula SHA-256 dos bytes **baixados**;
- salva nomes originais e caminhos apenas em inventário privado 0600;
- usa nomes locais derivados de SHA-256 para evitar travessia de diretórios;
- por padrão só valida entradas e não faz conexão ou download;
- exige `--execute` para efetuar chamadas de leitura/download.

Nenhuma alteração de objetos no Storage é feita pelo script. A única escrita
é em diretório local vazio sob controle do executor.

## Pré-requisitos privados
1. Máquina Linux privada, com AWS CLI compatível e versão conferida
   com `aws --version` e `aws s3api help`.
2. Diretório de destino vazio, POSIX 0700, pertencente ao executor.
3. Credenciais S3 com acesso de leitura guardadas em `AWS_ACCESS_KEY_ID`
   e `AWS_SECRET_ACCESS_KEY`, **nunca no repositório público**.
   Atenção: as credenciais S3 criadas no Supabase podem ter acesso amplo
   e ignorar RLS. Aplicar segregação e rotação.
4. Nomes dos buckets conferidos independentemente, obtidos em um
   inventário privado e atual.
5. A referência do projeto deve ser validada em sessão privada, pois o
   script apenas valida o formato, não prova que o endpoint corresponde
   ao projeto desejado.

## Comandos para operador no executor privado

Somente conferência local:

```bash
python scripts/exportar_storage_s3_privado_hf199.py /privado/saida --projeto REF_PROJETO --buckets bucket-a,bucket-b,bucket-c
```

Depois de verificar a infraestrutura, e apenas com autorização:

```bash
python scripts/exportar_storage_s3_privado_hf199.py /privado/saida --projeto REF_PROJETO --buckets bucket-a,bucket-b,bucket-c --execute
```

O script usa o endpoint `https://<ref>.storage.supabase.co/storage/v1/s3`.
O JSON privado gerado é `inventario_storage.json`, com buckets, nomes,
caminhos locais, tamanhos e hashes. NUNCA publicar esse arquivo, arquivos
baixados, chaves ou logs com nomes no GitHub.

## Limitações e alertas
- O código foi testado apenas com um cliente S3 fictício no GitHub;
  não foi feita exportação com dados reais, nem validação de egress.
- Listagem e downloads ocorrem em momentos distintos. Arquivos que mudarem
  durante a operação podem produzir cópia inconsistente. Mesmo tamanhos
  iguais não provam versão igual. Para garantia de snapshot, exigem-se
  bloqueio de escrita, versionamento ou reconciliação verificada.
- Os arquivos locais permanecem em claro até serem empacotados e cifrados
  com HF196. Proteger o disco e apagar resíduos corretamente.
- Os comandos download e listagem podem consumir cota de operações/tráfego
  conforme o plano. Nenhuma operação foi ativada por esta HF.
- O inventário não é manifesto assinado. Autenticar separadamente e validar
  HF190–HF193 antes de considerar um pacote protegido.
- HF198 ainda não cobre todos os componentes internos do PostgreSQL; HF199
  trata **somente** objetos Storage e não resolve essa lacuna.
- Ainda faltam destino externo independente, prova da restauração e
  rotina de retenção. `backup_completo` e `restauracao_comprovada`
  permanecem falsos.

Documentação oficial:
https://supabase.com/docs/guides/storage/s3/authentication
https://supabase.com/docs/guides/storage/management/download-objects
