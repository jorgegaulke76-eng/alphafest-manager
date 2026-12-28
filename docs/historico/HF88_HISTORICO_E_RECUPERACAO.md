# HF88 — Auditoria histórica do GitHub e recuperação em ambiente isolado

## Resultado da leitura operacional — 28/11/2026
- `public.app_data`: 38 documentos operacionais, ~20,44 MiB de JSON armazenado, sem contar registros `backup_*` e `backups_index`.
- Último backup interno registrado em 08/09/2026, 26 chaves em `documentos`.
- No último backup faltava a chave `usuarios_config`, presente hoje. A cópia antiga **não atende** ao mínimo exigido pelo fluxo de exportação HF86. Não houve restauração desse backup.
- Repositório ainda público e `main` desprotegida; rotina de backup externo continua bloqueada. Sem alteração de credenciais ou permissões.

## Auditoria de histórico
O script `scripts/hf88_historico_git.py` usa `git rev-list --objects --all` e `git cat-file --batch` para examinar blobs textuais presentes nas referências locais. Não imprime conteúdos, credenciais, trechos ou hashes de segredos. Apenas categoria, número de ocorrências e um alias de caminho. CI usa checkout com histórico, sem persistir credenciais.

**Limitações**: detecção por padrões de formatos conhecidos (não pega toda credencial); não acessa LFS, objetos inacessíveis, forks, apps externos, hosts de segredos nem outras referências não buscadas. Se houver alertas, revisar e revogar credenciais com ferramenta/operador autorizado. Não publicar valores em issues, PRs ou chats. Não apagar histórico automaticamente.

## Recuperação segura
O script `scripts/hf88_restauracao_isolada.py` aceita somente envelope HF86 AES-256-GCM e chave de teste nos testes automatizados. Decifra e valida em memória; insere a cópia em SQLite `:memory:` e compara cada documento, sem arquivos persistentes de texto puro nem acesso à produção.

**Importante:** estes testes com dados sintéticos provam apenas que o formato HF86 é recuperável no laboratório. Não comprovam que a cópia real está atual, que os backups históricos são íntegros, nem uma restauração PostgreSQL/Supabase completa.

## Rodapé
Após incorporar o PR, a automação central precisa registrar `HF88` nos três arquivos:
- `VERSAO`
- `VERSAO.txt`
- `RELEASE_INFO.json`

Conferir também a conclusão do workflow e o código carregado pelo Streamlit.

## O que não é alterado
Sem escrita em Supabase, sem criação ou exclusão de backups, sem importação real, sem mudança em clientes, pedidos, preços, mascotes, site público, Worker, GitHub Secrets, privacidade do repositório ou branch protection.

## Próxima decisão antes de ativar backup externo
- Garantir autorização do Streamlit para acesso privado.
- Revisar histórico e eventuais achados por operador autorizado.
- Avaliar viabilidade do plano GitHub para proteger branch `main` privada.
- Implantar backup completo com Storage e banco, armazenamento independente e retenção adequada, e testar restauração de produção em projeto de homologação.
