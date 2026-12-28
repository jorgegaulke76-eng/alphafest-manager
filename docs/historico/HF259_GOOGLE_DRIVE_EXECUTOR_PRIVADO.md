# HF259 — Envio de backups criptografados ao Google Drive (executor privado)

## Escopo

Esta implementação prepara o transporte **apenas de um pacote previamente criado com age e autenticado com HMAC-SHA256**. O programa não extrai dados do Supabase, não cria chaves, não autentica no Google, não instala dependências e não efetua uploads por padrão. Backup de produção e restauração integral continuam **não comprovados**.

A conta principal escolhida é a da AlphaFest, com a pasta de backups já criada. A conexão existente no ChatGPT **não autoriza automaticamente** o uso pelo rclone do computador privado: OAuth local deve ser configurado pelo responsável.

## Execução privada e segredo fora do GitHub

1. Utilizar computador Linux ou WSL com armazenamento local protegido, `age` e `rclone` instalados de fontes oficiais e com versões suportadas.
2. Configurar `rclone config` localmente, escolhendo Google Drive e autenticando a conta `alphafesti@gmail.com`. Limitar o acesso ao diretório dedicado de backups; não copiar `rclone.conf`, refresh token, chaves `age`, HMAC nem credenciais do Supabase para GitHub, ChatGPT ou Google Drive.
3. Em Linux/WSL, definir `RCLONE_CONFIG` para arquivo local privado (propriedade do executor, permissão 0600, fora de checkout Git). Confirmar que o remote nomeado `alphafestdrive:` aponta para a **pasta correta**; a ferramenta não confirma por si mesma qual conta Google foi vinculada.
4. Criar pacote completo previamente com ferramentas HF198–HF257, usando dados reais somente após aprovação de escopo, chaves e procedimento de recuperação. Pasta do pacote deve ter permissão 0700, arquivos 0600, fora de árvores Git, contendo *somente* `manifesto.json`, `manifesto.hmac` e os pacotes `.age` inventariados.
5. Definir `ALPHAFEST_BACKUP_MANIFEST_HMAC_KEY_HEX` no executor privado, sem deixar o valor no histórico do terminal ou em arquivos compartilhados. Esta chave é independente das chaves `age`. A função HF191 comprova autenticidade do manifesto; HF190 confere hashes, contagem e escopo declarados.

## Modos

- Sem `--execute`, `transferir_drive_privado_hf259.py` realiza apenas verificações locais de integridade, HMAC, permissões e caminhos. Não acessa Drive.
- Com `--execute`, **somente fora de GitHub Actions/CI**, copia arquivos listados no manifesto com `rclone copy --immutable --files-from -`, sem `sync` ou exclusão; repete a validação local e confere o conteúdo remoto com `rclone check --download`. A execução falha de forma conservadora se a transferência/validação reprovar. Não faz limpeza automática de uploads parciais.
- Snapshot exclusivo: `AF-YYYYMMDDThhmmssZ-xxxxxxxx`, por exemplo `AF-20261204T210000Z-1234abcd`. Nunca reutilizar nomes de snapshots.
- O destino deve ser um remote do rclone explicitamente configurado para a pasta de backups, não a raiz de toda a conta Drive. O comando pode criar subpasta com o nome do snapshot, mas o acesso deve ficar limitado ao destino definido.

Exemplo de pré-verificação, *sem execução real*:

```bash
python scripts/transferir_drive_privado_hf259.py /diretorio/privado/pacote \
  --remote alphafestdrive: --snapshot AF-20261204T210000Z-1234abcd \
  --buckets 3 --objetos 546 --app-rows 45
```

Para uma operação real, `--execute` seria acrescentado somente em executor privado e depois de conferir as contagens contemporâneas da janela do backup e a política de acesso.

## Critérios antes do primeiro backup real

- Chave permanente de recuperação `age` mantida em duas localizações seguras e independentes do Google Drive, protegidas contra perda e exclusão.
- Auth OAuth limitada e revogável, com confirmação de conta, pasta, permissões, capacidade e retenção.
- Escopo do PostgreSQL incluindo dependências necessárias (Auth, roles e políticas) e os 3 buckets do Storage; contagens devem vir de inventários contemporâneos, não de números antigos fixos.
- SHA-256 remoto conferido por leitura, manifesto HMAC verificado, teste de download, descriptografia e restauração em ambiente *sem acesso à produção*.
- Retenção e alertas de falha documentados e testados, sem exclusão automática nesta versão.

**Limite:** a criptografia protege o conteúdo, mas não torna snapshots imunes à exclusão ou ao comprometimento da conta Google. Compartilhamentos de edição devem ser aprovados conscientemente. Este recurso não cria backup automático diário nem comprova restauração do Manager.

Documentação rclone: https://rclone.org/drive/ , https://rclone.org/commands/rclone_copy/ , https://rclone.org/commands/rclone_check/ e https://rclone.org/filtering/ .
