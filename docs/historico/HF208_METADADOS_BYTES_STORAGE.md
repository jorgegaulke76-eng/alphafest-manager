# HF208 — confronto offline de metadados Storage e bytes privados

Nova ferramenta `scripts/auditar_storage_metadados_bytes_hf208.py`.

Recebe **dois inventários JSON privados independentes** de estrutura:
`{"versao":1,"projeto":"projeto_ficticio","snapshot":"...64 hex...","objetos":[...]}`.
O inventário de metadados declara `id` opaco HMAC (prefixo `a` + 32
hex), `bytes` e `sha256`. O inventário de arquivos adiciona
`arquivo` com nome local simples (sem subpastas), correspondente a
um arquivo 0600 num diretório privado 0700.

O processo compara os IDs e verifica **SHA256 e comprimento dos bytes
locais reais**, detectando ausências, extras, divergências, manifestos
públicos, symlinks e tentativa de percorrer diretórios. Os IDs devem
ser produzidos pelo mesmo processo privado de pseudonimização;
não usar nomes de clientes nem segredos no repositório público.

Exemplo de uso local, **somente depois que inventários reais forem
obtidos de modo autorizado e privado**:

```bash
python scripts/auditar_storage_metadados_bytes_hf208.py \
  /privado/metadados.json /privado/objetos.json /privado/arquivos \
  --projeto projeto_ficticio --snapshot aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
```

Nenhuma operação de rede, upload ou alteração de produção é executada.
No CI são usados apenas arquivos fictícios. Uma correspondência perfeita
**não** certifica que o inventário de metadados veio do banco verdadeiro,
que incluiu todos os buckets, que as versões dos objetos são as corretas,
que duas listagens representam o mesmo instante, ou que o aplicativo será
recuperável. A ferramenta retorna sempre `backup_completo=false`,
`metadados_de_origem_validados=false` e
`restauracao_real_comprovada=false`.

A HF207 cataloga **objetos do banco**, não todas as linhas de
`storage.objects`. A HF208 compara manifestos fornecidos, mas ainda
falta obtenção e validação independente dos metadados reais com
escopo e permissões adequados, inventário de buckets, hashes confiáveis
e snapshot temporal coordenado. Os resultados não autorizam
restauração de produção nem exportação em GitHub Actions público.
