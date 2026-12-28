# HF211 — integridade local de comprovantes de homologação

A HF210 checa declarações; a HF211 acrescenta uma inspeção offline do
**conteúdo físico** dos comprovantes, calculando SHA-256 local com streaming.
A integridade do arquivo pode ser conferida independentemente do hash
escrito no manifesto, mas **não se comprova a autoria ou veracidade** do
comprovante.

## Entrada privada

1. `plano.json` HF210 em diretório privado 0700 e arquivo 0600.
2. `manifesto.json` com `versao=1`, `projeto`, `snapshot`, `arquivos`.
   Cada entrada tem `controle` (um dos 18 controles da HF210),
   `arquivo` (nome local simples, sem diretórios) e `sha256` (hex).
3. Um diretório privado 0700 com os arquivos 0600 até 32 MiB por
   comprovante. Nomes de arquivo não são divulgados nos resultados.

O SHA-256 do arquivo calculado deve coincidir **simultaneamente** com
`evidencia_sha256` da declaração HF210 e com `sha256` do manifesto.
O script detecta declarações ausentes, divergentes, extras e arquivos
públicos ou simbólicos. Não segue caminhos `../`, não usa rede,
não publica bytes ou hashes e não faz alterações em produção.

```bash
python scripts/verificar_evidencias_locais_hf211.py \
  /privado/plano.json /privado/manifesto.json /privado/comprovantes \
  --projeto alpha_ficticio \
  --snapshot aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
```

Os testes CI utilizam **somente arquivos fictícios**.

Mesmo com 18/18 hashes conferidos, o resultado conserva
`origem_autenticada=false`, `evidencia_semantica_validada=false`,
`homologacao_executada=false`, `restauracao_autorizada=false`,
`backup_completo=false`, `restauracao_comprovada=false`.

O código **não executa** SQL, exportações, snapshots, alterações de
credenciais ou restauração. A aprovação de uma intervenção real exige
validação operacional humana e evidências adicionais de origem, escopo
e resultado da recuperação.
