# HF258 — Homologação do transporte age → Google Drive

## Propósito

Validar com **dados 100% fictícios** o transporte de um arquivo cifrado no formato real `age` entre um executor isolado e a conta Google Drive da AlphaFest, sem acessar o Supabase ou copiar arquivos de clientes. O sucesso deste procedimento **não** equivale a backup de produção, nem prova recuperação completa do Manager.

## Separação entre ambientes

- Conta principal: Google Drive da empresa (Gmail AlphaFest).
- Destino restrito: pasta `AlphaFest Manager - Backups / TESTES - SEM DADOS REAIS`. O ID não é armazenado no repositório público.
- Executor GitHub Actions **sem** tokens Google, chaves permanentes ou dados privados. Usa uma identidade `age` descartável e um JSON sintético.
- No GitHub, preservar só um arquivo `.age` de exemplo e o arquivo SHA-256 correspondente, com retenção curta de dois dias.
- A chave privada sintética é removida pelo `trap` do runner, nunca incluída no artifact.
- Para testar o download: comparar o SHA-256 do arquivo cifrado **baixado do Drive** ao checksum do artifact original. Sem chave, o conteúdo não poderá ser descriptografado após a transferência, mas a origem foi cifrada e decifrada com a chave temporária no próprio workflow.

## Critérios de aceite

1. CI sintética do `age` executada com sucesso, validando `cmp` antes da eliminação da chave.
2. O artifact do CI contém estritamente `hf258-amostra-ficticia.age` e `hf258-amostra-ficticia.sha256`.
3. Upload em pasta de testes verificada na conta AlphaFest, com permissões específicas examinadas novamente antes de operar.
4. Download independente do Google Drive, comparação SHA-256 dos bytes completos e conferência dos metadados de origem/destino.
5. Nenhuma chave sensível, token OAuth ou segredo persistido no GitHub ou no Drive.
6. Registro da evidência na issue #139. O teste **não** marca recuperação real como comprovada.

## Limites operacionais

Não configurar backup diário, não criar tarefas automatizadas no GitHub para dados reais, não alterar permissões existentes das contas e não copiar arquivos do Supabase enquanto a configuração privada de criptografia e restauração completa não estiver pronta.

Para backup real, usar executor privado com chave `age` de recuperação guardada fora do Drive, manifesto autenticado por HMAC independente, escopo SQL + Storage verificado e restauração em ambiente isolado. O plano gratuito só pode ser usado após confirmar quota e retenção suficientes para várias gerações.

## Evidência executada — 04/12/2026

- Execução inicial do workflow `HF258 - homologacao age em arquivo ficticio` no GitHub Actions: **sucesso**, identificador 47402839531.
- `age` do Ubuntu cifrou um JSON 100% fictício com par de chaves descartável, decifrou localmente e comparou o resultado com `cmp`.
- Artifact temporário do CI contém estritamente dois arquivos: `hf258-amostra-ficticia.age` (294 bytes) e `hf258-amostra-ficticia.sha256` (93 bytes).
- O pacote ZIP completo do artifact tinha 703 bytes; SHA-256 `930df34246e156e4583ce59fa1d3595c4047737c8ee0e393a134291e31a6504d`.
- ZIP de teste enviado ao Drive da **conta AlphaFest** na subpasta privada de teste; leitura posterior comprovou tamanho 703 bytes, SHA-256 idêntico, mesmo conjunto de dois arquivos e byte a byte igual ao artifact original.
- SHA-256 do conteúdo `.age`: `0a1af7aa8191fc5a2fdee92b8df9de48e4df5b2e84acdfd7531453fe4199b64f`.
- Chave privada criada pelo GitHub runner foi excluída, portanto a verificação de descriptografia foi realizada **na origem, antes do upload**. Não se deve afirmar que houve descriptografia após download. A comparação dos bytes do `.age` baixado foi aprovada.
- Permissões Google observadas na pasta e arquivo: owner `alphafesti@gmail.com`, writer nomeado `jorgegaulke76@gmail.com`, nenhum link `anyone`. O compartilhamento nomeado exige definição operacional de quem pode apagar/backups antes de produção.
- Nenhum segredo persistente, pacote real de PostgreSQL, objeto de cliente ou token do Drive entrou no GitHub.

**Ainda pendente:** validar pipeline privado com `age` de recuperação permanente e manifesto autenticado; comprovar cobertura do PostgreSQL e de três buckets reais; testar restauração integral isolada, monitoramento e retenção. A pasta Drive e a existência de espaço foram confirmadas pelo responsável, mas quota numérica não foi coletada via API. Este teste não autoriza ativação automática do backup.

