# HF261 — Diagnóstico local do executor de backup Windows/WSL

## O que foi preparado

Um diagnóstico de prontidão **somente leitura** que verifica, em Linux/WSL, a presença de Python 3.11+, `age` e `rclone`, permissões restritas do arquivo `RCLONE_CONFIG`, ausência de caminhos Git e correspondência local entre `root_folder_id` e a pasta aprovada do Google Drive.

Não acessa a rede, não instala software, não executa `rclone`, não faz backup ou restauração, não lê conteúdo de clientes e não imprime caminhos privados, chaves ou tokens.

## Como executar no Windows da AlphaFest

1. Abrir **PowerShell**, executar somente `wsl --status` e `wsl --list --verbose` para verificar se WSL2/Ubuntu estão disponíveis. São comandos apenas de inspeção. Se estiver ausente, a instalação exige uma etapa administrativa separada e consentida.
2. Abrir Ubuntu/WSL a partir do menu Iniciar. A cópia de trabalho do repositório poderá ficar em diretório Git, mas **arquivos de configuração, dumps e chaves precisam ficar fora de qualquer checkout**, em uma pasta privada dentro do sistema de arquivos Linux (não `/mnt/c`).
3. Depois de configurar os componentes locais e o OAuth do rclone, indicar `RCLONE_CONFIG` como caminho privado (0600) e `ALPHAFEST_BACKUP_DRIVE_FOLDER_ID` como a pasta existente aprovada. Nunca colar no chat o conteúdo do rclone.conf, senhas ou tokens.
4. No diretório do projeto, executar `python3 scripts/diagnosticar_backup_wsl_hf261.py --json`. A saída informa códigos `ok`, `pendente`, `bloqueado` e `nao_verificado`, sem dados sensíveis.
5. Compartilhar somente esses **códigos de status** para orientar o próximo passo. Não publicar o relatório se comandos externos forem combinados com leitura de configuração; o script isolado não revela segredos.

## Interpretação dos resultados

- `status=ok`: **apenas** os requisitos estáticos do executor local foram verificados. Não significa que a conta Google foi autenticada, que o Drive está acessível, que uma chave permanente existe ou que a restauração funciona.
- `pendente`: alguma ferramenta ou configuração local ainda não está presente.
- `bloqueado`: ambiente ou permissões consideradas inseguras.
- `nao_verificado`: confirmação exige operador, teste de login, custódia de chave ou restauração completa.

A autorização OAuth deve confirmar visualmente **alphafesti@gmail.com**, destino `AlphaFest Manager - Backups` e usuários com acesso. A conta Jorge continua como editor e isso implica poder modificar/excluir o material. Antes do primeiro backup real, devem existir chaves de recuperação `age` guardadas offline, política de retenção, teste de cópia e restauração isolada, e escopo SQL + Storage completo.

## Limite desta HF

Não houve instalação no Windows, configuração OAuth privada, mudança de compartilhamento, criação de chaves permanentes ou backup/restauração de dados reais. Manter a issue #139 aberta.
