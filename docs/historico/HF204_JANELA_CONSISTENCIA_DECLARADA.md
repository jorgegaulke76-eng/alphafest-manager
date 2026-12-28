# HF204 — evidências de janela entre PostgreSQL e Storage

A HF204 adiciona `scripts/verificar_janela_backup_hf204.py` para
conferir **localmente**, sem rede, arquivos e declaração de eventos de
uma janela operacional. A ferramenta não suspende escrita e não prova
que a produção ficou congelada.

## Fluxo para futuro executor privado

Depois de obter orientação de operação e sem colocar dados reais no GitHub,
o operador poderá registrar em `evidencia.json` (0600) a referência do
projeto, um identificador aleatório de snapshot de 64 hex e eventos em UTC
(`YYYY-MM-DDTHH:MM:SSZ`):

- `escrita_suspensa`, `suspensao_verificada`
- `sql_inicio`, `sql_fim`
- `storage_inicio`, `storage_fim`
- `auditoria_final`, `escrita_retomada`

Campos adicionais: `versao: 1`, `sql_sha256` com hashes dos arquivos
`roles.sql`, `schema.sql`, `data.sql`, e `storage` com hash do
`inventario_storage.json`, `buckets` e `objetos` declarados.

O comando, executado no computador privado, será:

```bash
python scripts/verificar_janela_backup_hf204.py /privado/evidencia.json /privado/sql /privado/storage/inventario_storage.json --projeto REF_AUDITADA --snapshot SNAPSHOT_HEX_64
```

A validação recusa eventos ausentes/desordenados, janela maior que 24
horas, projeto ou identificador incorretos, três SQLs alterados, inventário
Storage diferente e contagem ou identidade duplicada dos objetos
declarados. Exige arquivos 0600 em diretórios privados 0700.

## Limite crítico

**Uma declaração manual não comprova que todas as escritas foram suspensas.**
As datas são dados fornecidos pelo operador, não relógio ou prova
criptográfica da origem. Um conjunto forjado pode passar nas verificações.
A validação da HF203 do Storage também é apenas a comparação de duas
listagens — não é snapshot transacional. A HF198 ainda não assegura
cobertura de Auth e schemas internos da plataforma.

Consequentemente, a saída retorna sempre:
`suspensao_de_escrita_comprovada: false`,
`snapshot_transacional_comprovado: false`,
`backup_completo: false`,
`restauracao_comprovada: false`.

Antes de operar de verdade: definir intervenção operacional segura,
isolamento/controle de gravações comprováveis, cobertura do banco e dos
bytes Storage, cifragem HF196, destino externo e restauração em
homologação. Não manipular produção sem um plano de manutenção validado.

Sem alterações de dados, credenciais, Secrets, gastos ou agendamento.

Documentação:
https://supabase.com/docs/guides/self-hosting/restore-from-platform
https://supabase.com/docs/guides/storage/s3/compatibility
