# HF212 — vínculo de declaração, emissor e manifesto com assinatura Ed25519

HF212 introduz uma verificação **offline**, somente leitura, de declaração
assinada vinculada criptograficamente a um manifesto da HF211.

O executor privado deve guardar os seguintes arquivos 0600 em pastas 0700:

- `declaracao.json`: objeto com `versao:1`, `projeto`, `snapshot`,
  `emissor` (ID opaco) e `manifesto_sha256`. A assinatura incide sobre
  **exatamente os bytes** de `declaracao.json`, inclusive espaços.
- `assinatura.bin`: assinatura Ed25519 de 64 bytes sobre a declaração,
  criada pelo detentor da chave privada.
- `publica.pem`: chave pública PEM correspondente, **já verificada por
  canal independente**. O hash SHA-256 esperado dos bytes desse PEM deve
  estar previamente fixado em registro privado e confiável.
- `manifesto.json`: manifesto privado HF211, com projeto e snapshot
  correspondentes à declaração.

Exemplo (dados fictícios e hash fictício; não executar sem arquivos reais
criados em canal privado):

```bash
python scripts/verificar_assinatura_origem_hf212.py \
 /privado/declaracao.json /privado/assinatura.bin \
 /privado/publica.pem /privado/manifesto.json \
 --projeto alpha_ficticio --snapshot aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa \
 --emissor executor_privado_ficticio --chave-sha256 HASH_DE_CHAVE_PUBLICA_VALIDADA_FORA_DE_BANDA
```

A ferramenta calcula SHA-256 do manifesto e da chave pública e executa
`openssl pkeyutl -verify -pubin -rawin` sem shell, com timeout. Recusa
identidades diferentes, assinatura adulterada, chave não pinada,
arquivos públicos e links simbólicos. O GitHub Actions usa somente chaves
e declarações **sintéticas e descartáveis**.

**Limites essenciais:** uma assinatura comprova apenas que alguém com a
chave privada correspondente assinou aqueles bytes. O hash da chave pública
precisa vir de canal independente confiável para estabelecer qualquer
atribuição. Mesmo isso não prova que a origem real registrou dados
verdadeiros, que os inventários são completos ou que uma restauração
vai funcionar. O resultado conserva sempre
`identidade_real_emissor_comprovada=false`,
`conteudo_semantico_validado=false`, `backup_completo=false`,
`restauracao_autorizada=false` e `restauracao_comprovada=false`.

Não é ferramenta de criação de credenciais, não assina documentos de
produção, não valida o conteúdo semântico dos comprovantes, não acessa
Supabase, não realiza backup nem restauração. A chave privada de produção
nunca deve estar no repositório ou em CI público.
