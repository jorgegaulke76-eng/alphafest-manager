# HF193 — gerador offline de inventarios privados (sem ativacao real)

O gerador `scripts/gerar_inventario_backup_hf193.py` aceita um **relatorio
privado local** com os nomes das tabelas, buckets, objetos, contagens declaradas
de linhas e caminhos de arquivos previamente copiados, criando um
`origem.json` ou `copia.json` compatível com HF192.

**Ele NAO acessa Supabase, NAO cria dump PostgreSQL, NAO baixa objetos
Storage, NAO decifra backups e NAO testa recuperacao.**

## Como usar apenas no executor privado, quando houver copia real

1. Extrair o banco e os bytes de objetos por um processo de backup autorizado,
   fora do GitHub. Nao colocar relatorio, arquivos, chaves ou inventarios reais
   no repositorio ou nos logs.
2. Gerar com seguranca uma **chave secreta independente de 32 bytes** e
   fornecê-la por `ALPHAFEST_BACKUP_INVENTORY_HMAC_KEY_HEX` (64 hex)
   em ambiente privado. Nao reutilizar a chave de assinatura HF191.
3. Criar um ID de snapshot aleatorio com 64 caracteres hexadecimais e
   guardar essa referencia para os inventarios de origem e copia.
4. Preparar um `relatorio.json` privado sob diretorio de acesso exclusivo ao
   operador (modo 0700 no Linux). Exemplo somente **sintetico**:

```json
{
  "versao": 1,
  "tabelas": [{"nome": "public.exemplo", "linhas": 2}],
  "buckets": ["bucket-de-teste"],
  "objetos": [
    {
      "bucket": "bucket-de-teste",
      "nome": "exemplo.png",
      "arquivo_local": "/diretorio/privado/objeto-de-teste.bin"
    }
  ]
}
```

5. Para gerar um inventario da origem:

```bash
python scripts/gerar_inventario_backup_hf193.py /privado/relatorio.json /privado/origem.json --papel origem --snapshot ID_HEX_DE_64_CARACTERES
```

6. **Apos recuperar e ler** os bytes dos objetos em ambiente isolado, produzir
   relatorio proprio nesse segundo ambiente e gerar `copia.json` com
   `--papel copia`, mesmo snapshot e mesma chave de HMAC independente.
7. Compare as duas saidas com HF192. A comparacao exige referencias externas
   atuais de quantidade de tabelas, buckets e objetos e nao significa sucesso
   de restauracao de sistema, roles ou permissoes.

## Controles e limitacoes

- Os nomes de tabelas, bucket e objeto aparecem apenas no **relatorio
  privado de entrada**, nunca no inventario final.
- Os identificadores finais sao HMAC com separacao por tipo (tabela, bucket,
  objeto). O SHA-256 corresponde aos bytes do arquivo **local** informado.
- Verifica diretorios privados e recusa sobregravacao, duplicados e symlinks
  de objetos. Saidas novas sao criadas com permissoes 0600.
- Contagens de linhas da tabela continuam **declaradas** e nao provam
  integridade dos dados; pode haver tabelas/objetos omitidos no relatorio.
- A identidade de objeto e calculada do nome completo de bucket e caminho
  logico; na restauração deve refletir o nome original.
- A lista de objetos e os arquivos locais precisam corresponder ao mesmo
  snapshot consistente; alteracoes concorrentes na origem exigem tratamento
  pelo processo real de backup, ainda nao implementado.
- HF191 autentica o manifesto principal; as saidas HF193 requerem protecao
  externa equivalente para evitar substituicao dos dois inventarios.
- Uma chave comprometida permite falsificacao de identidades.
- **Nao ha backup externo completo, restauracao isolada comprovada, chaves
  reais geradas, credenciais configuradas, cron ou custos adicionais.**
- O HF86 continua bloqueado enquanto o repositorio for publico.

Documentacao oficial: https://supabase.com/docs/guides/platform/backups
