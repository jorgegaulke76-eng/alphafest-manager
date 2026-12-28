# HF209 — estabilidade declarada de SQL + Storage

A HF209 compara **quatro inventários fictícios ou privados**:
`sql_antes`, `storage_antes`, `sql_depois`, `storage_depois`.
Eles usam mesmo `projeto` e `snapshot`, e horários UTC estritamente
crescentes dentro de 24 horas. Os objetos são representados por IDs
opacos, quantidades de bytes e SHA-256 declarados.

O programa detecta objetos incluídos, ausentes ou alterados entre as
duas leituras de cada domínio. Também rejeita IDs duplicados, hashes
inválidos, mistura de projetos, timestamps inconsistentes, arquivos
públicos e symlinks. A saída mostra somente **contagens**; não revela
IDs, nomes de clientes, caminhos ou hashes.

```bash
python scripts/auditar_estabilidade_sql_storage_hf209.py \
  /privado/sql_antes.json /privado/storage_antes.json \
  /privado/sql_depois.json /privado/storage_depois.json \
  --projeto projeto_ficticio \
  --snapshot bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb
```

Importante: os arquivos são declarações privadas e não são capturas
de produção verificadas independentemente. Um mesmo ID/sha registrado
antes/depois não comprova ausência de operações intermediárias, nem
snapshot transacional, nem pausa das gravações. Alterações não
detectadas são possíveis se o inventário ou o conjunto de objetos
não for completo. O verificador retorna sempre
`origem_verificada_independentemente=false`,
`escrita_suspensa_comprovada=false`,
`snapshot_transacional_comprovado=false`, `backup_completo=false` e
`restauracao_comprovada=false`.

HF209 não toca no banco de dados, não acessa rede, não exporta
dados, não cria cron e não publica informações de produção no
GitHub Actions. Os testes CI usam somente inventários fictícios.
