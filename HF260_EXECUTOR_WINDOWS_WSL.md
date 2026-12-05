# HF260 — Configuração privada Windows / WSL do Google Drive

## Objetivo e limites

A HF260 acrescenta uma trava antes de qualquer transferência real: o remote rclone precisa apontar para **o ID da pasta previamente aprovada** no Google Drive, usar o backend `drive` e configurar um cliente OAuth próprio. O script **não** vincula nem autentica a conta Google automaticamente. A autenticação e a autorização são realizadas pelo titular no computador privado. A conta e pasta devem ser conferidas também visualmente. O `client_id` é metadado de configuração, não comprovação da identidade autenticada.

**Importante:** o Google Drive conectado ao ChatGPT não transfere seu token ao `rclone`. Nunca compartilhar tokens, `rclone.conf`, chave privada `age`, chave HMAC ou senha em chats, GitHub, Drive ou capturas de tela.

## Instalação no Windows

Preferir WSL2 com Ubuntu e diretório privado no sistema Linux, por exemplo dentro de `~/.local/share/`, **não** `/mnt/c`, Desktop, Downloads, OneDrive, Dropbox ou diretório de repositório Git. Validar que o sistema Linux aplica corretamente `chmod`, usuário e permissões; Windows/NTFS possui semântica diferente. Instalar e atualizar `rclone` e `age` somente pelos meios oficiais, consultar `rclone version` e `age --version`.

A configuração OAuth e o `RCLONE_CONFIG` ficam somente no WSL. O usuário deve cadastrar um cliente OAuth Google próprio, usar `rclone config`, selecionar Google Drive, escolher o acesso mínimo viável e autenticar **somente** `alphafesti@gmail.com` no navegador. Revisar a tela de consentimento e confirmar que o remote não dá acesso à conta pessoal por engano. Um cliente OAuth próprio não restringe sozinho os privilégios; configurar permissões e escopo também faz parte da segurança.

Configurar o remote com o **ID da pasta principal de backups já existente**, em `root_folder_id`. O nome esperado pelo programa é `alphafestdrive:`. O valor aprovado não deve ser escrito em repositório público. Mesmo após passar essa validação estática, verificar no Google Drive que a pasta pertence à AlphaFest.

## Requisitos de execução

- Ambiente Linux/WSL fora de GitHub Actions e CI.
- `RCLONE_CONFIG` apontando para arquivo local 0600, fora de repositórios.
- `ALPHAFEST_BACKUP_DRIVE_FOLDER_ID` contendo o ID da pasta aprovada. HF260 exige coincidência exata com `root_folder_id` no arquivo rclone.
- `ALPHAFEST_BACKUP_MANIFEST_HMAC_KEY_HEX` deve conter chave HMAC independente da chave de criptografia `age`, guardada em gerenciador de segredos local e sem exposição em histórico do shell.
- Pastas de entrada 0700 e arquivos 0600; somente manifesto, assinatura HMAC e arquivos cifrados inventariados.
- Não definir variáveis `RCLONE_CONFIG_ALPHAFESTDRIVE_*` que sobrescrevam remotamente o backend, as credenciais ou a pasta.
- Primeiro executar somente o preflight (sem `--execute`). Depois validar destino e arquivos sintéticos antes de qualquer operação de produção.

## Verificações necessárias no computador privado

1. Confirmar visualmente a conta `alphafesti@gmail.com`, a pasta de backup e seus usuários autorizados. Atualmente a conta do Jorge também tem permissão de editor; considerar o risco de exclusão.
2. Confirmar os detalhes do remote com comandos locais do rclone sem imprimir tokens nem `rclone.conf` completos. Não colar resultados que incluam client secrets, refresh tokens ou URLs de autenticação.
3. Confirmar que `root_folder_id` corresponde ao ID da pasta privada existente e que `ALPHAFEST_BACKUP_DRIVE_FOLDER_ID` contém esse mesmo ID. A HF260 não confere sozinha a conta Google autenticada: o operador também deve fazer essa verificação no navegador e no rclone.
4. Executar primeiro teste local com arquivos **inteiramente fictícios** criptografados usando `age` real, manifesto autenticado e permissões restritas.
5. Executar `--execute` somente para esse conjunto fictício, conferir transferência por `rclone check --download`, baixar para uma pasta privada distinta e confirmar arquivos e HMAC.
6. Proteger offline duas cópias independentes da chave permanente `age`, testar descriptografia e restauração isolada antes de tocar em dados reais. Nunca armazenar a chave no Google Drive junto ao backup.

## O que HF260 não faz

Não instala WSL, cria OAuth, altera permissões do Drive, configura agenda automática, ativa retenção, cria chaves permanentes, copia dados de clientes ou restaura o Supabase. Não considera a integridade de upload como prova de recuperação da base.

**Status da produção:** backup completo e restauração real **não comprovados**. Manter a Issue #139 aberta.
