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
