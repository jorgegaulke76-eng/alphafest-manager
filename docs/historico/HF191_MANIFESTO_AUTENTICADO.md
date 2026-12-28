# HF191 — autenticidade do manifesto, sem ativar backups reais

## Por que foi necessária
HF190 compara o SHA-256 dos arquivos cifrados aos valores de manifesto.json,
mas um adversário que altere tanto arquivos como manifesto pode recalcular
hashes. HF191 acrescenta HMAC-SHA256 sobre os bytes brutos de manifesto.json,
usando uma chave SECRETA de 32 bytes armazenada SOMENTE fora do pacote e do
repositório público, sob guarda do executor privado.

## Fluxo para um executor privado futuro
1. Obter do operador, em ambiente privado, uma chave independente gerada por
   gerador criptográfico seguro de 32 bytes; guardar cópia offline recuperável.
2. Definir no executor a variável `ALPHAFEST_BACKUP_MANIFEST_HMAC_KEY_HEX`
   com 64 caracteres hexadecimais. Nunca colar em chats, issues, arquivos
   versionados ou logs.
3. Depois da criação legítima do pacote e do manifesto HF190 no executor
   confiável, assinar APENAS uma vez:

```bash
python scripts/autenticar_manifesto_backup_hf191.py assinar /caminho/privado/backup
```

4. Em um segundo ambiente confiável com a chave recebida separadamente,
   autenticar e checar os hashes, passando contagens recentes colhidas
   INDEPENDENTEMENTE:

```bash
python scripts/autenticar_manifesto_backup_hf191.py verificar /caminho/privado/backup --buckets 3 --objetos 543 --app-rows 45
```

Essas quantidades são apenas exemplos verificados em 02/12/2026; nunca
reutilizar como prova de backup atual.

## Limites de confiança
- Chave no mesmo diretório do pacote, logs ou GitHub anula o isolamento.
- Chave comprometida permite forjar manifesto e assinatura.
- Não garante qualidade dos arquivos, cobertura real, decifragem, integridade
  do material de origem, políticas de Storage ou restauração do PostgreSQL.
- `restauracao_comprovada` permanece SEMPRE `false` até teste real isolado.
- Não cria dump, objeto Storage, chave, cron, secret, container ou serviço pago.
- HF86 continua bloqueada no repositório público.
- Nenhuma rotina usa informações de clientes neste PR. Os testes são fictícios.

Referências: HF190_VALIDACAO_RECUPERACAO_EXTERNA.md e
https://supabase.com/docs/guides/platform/backups
