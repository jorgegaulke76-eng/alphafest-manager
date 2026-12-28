# HF190 — verificacao concreta de integridade de pacotes de backup

**Estado: verificador offline implementado; nenhum backup externo completo ou
restauracao isolada foi comprovado por esta HF.**

## Verificacoes na producao (somente leitura, 02/12/2026)
- Projeto Supabase Alphafest: ativo, regiao sa-east-1, PostgreSQL 17.
- Inventario consultado: 3 buckets Storage, 543 objetos no Storage e
  45 linhas em public.app_data. Contagens sao apenas um retrato no tempo e
  devem ser novamente obtidas no instante da extracao e antes da verificacao.
- O repositorio GitHub alphafest-manager continua PUBLICO.
- HF86 segue protegido para nao executar no repositorio publico; continua
  sendo snapshot PARCIAL, nao backup integral.
- Os mecanismos gerenciados diarios do Supabase nao estao incluidos no plano Free.
  Documentacao: https://supabase.com/docs/guides/platform/backups
- **Nenhum novo executor, credencial, armazenamento, custo ou cron foi ativado.**

## Escopo necessario para recuperacao real
1. Em executor privado fora do repositorio, extrair PostgreSQL completo com
   estrutura, dados, funcoes, politicas e schemas necessarios; identificar
   separadamente quaisquer componentes nao incluidos pela ferramenta.
2. Baixar e guardar os bytes reais de TODOS os objetos de TODOS os buckets,
   incluindo objetos privados, sem confundir metadados storage.objects com
   os bytes. Guardar metadados de permissao/visibilidade para restauracao.
3. Cifrar antes de transferir, com chaves de recuperacao independentes,
   destino privado fora de GitHub e Supabase, retencao e protecao contra exclusao.
4. Criar manifesto em diretorio **privado** contendo a referencia dos arquivos
   cifrados, hashes SHA-256 do arquivo cifrado, tamanhos e inventario declarado.
5. Rodar o validador HF190 contra inventario independente da mesma janela.
6. Em ambiente ISOLADO, decifrar, restaurar o banco, Storage e permissoes,
   conferir conteudo e dados de teste. Registrar evidencia administrativa.
7. Somente apos a prova de restauracao chamar o plano de **recuperavel**.

## Formato de manifesto e verificacao

Coloque `manifesto.json` ao lado dos arquivos CIFRADOS em pasta privada.
As entradas `storage` devem corresponder a um pacote cifrado por bucket, e o
campo `objetos` deve refletir contagem de objetos de origem do mesmo instante.
Exemplo apenas estrutural, com hashes ilustrativos (NAO executar como backup):

```json
{
  "versao": 1,
  "arquivos": [
    {
      "tipo": "postgres", "arquivo": "db.age",
      "sha256": "<64 caracteres hexadecimais>",
      "bytes": 100000, "app_data_rows": 45
    },
    {
      "tipo": "storage", "arquivo": "bucket-a.age", "bucket": "bucket-a",
      "sha256": "<64 caracteres hexadecimais>", "bytes": 200000,
      "objetos": 10
    }
  ]
}
```

No executor privado, com os valores coletados independentemente do mesmo
snapshot, executar:

```bash
python scripts/verificar_pacote_backup_hf190.py /caminho/privado/backup --buckets 3 --objetos 543 --app-rows 45
```

A linha acima mostra SOMENTE exemplo do inventario de 02/12/2026: nunca
utilizar contagem antiga como prova atual. O validador confere existencia,
tamanho, SHA-256 do **arquivo cifrado**, quantidade de buckets, somatorio de
objetos declarado e linhas de app_data declaradas. Rejeita caminhos com
travessia de diretorios e links simbolicos de artefatos.

**LIMITACAO ESSENCIAL:** Um manifesto com hashes corretos pode conter arquivos
cifrados de bytes inuteis, incorretos ou incompletos. Um SHA-256 coerente com o
manifesto nao autentica a procedencia do manifesto, nao prova que a cifra foi
aplicada, que o dump cobre todo PostgreSQL, que os objetos no pacote correspondem
ao inventario, que permissoes foram recuperadas ou que o backup restaura.
`restauracao_comprovada` e SEMPRE `false` no resultado do verificador.

Nao publicar manifesto real, dados, chaves ou backups no GitHub publico.
Nao executar em producao comandos de restauracao.
