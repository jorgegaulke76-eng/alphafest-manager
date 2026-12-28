# HF89 — Dependências de credenciais e ordem de proteção

Verificação estática em 29/11/2026. **Somente nomes de variáveis e comportamento do código; nenhum valor secreto foi consultado ou divulgado.**

## Inventário confirmado no código
| Consumidor | Arquivo | Variáveis / mecanismo | Implicação |
| --- | --- | --- | --- |
| Persistência do Manager | `cloud_db.py` | `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `SUPABASE_KEY`; leitura de `st.secrets` ou ambiente | Prioriza a chave de servidor; pode usar chave alternativa. Verificar dependências de todos os fluxos antes de qualquer rotação. |
| Publicação do site | `site_cloudflare_publish_service.py` | `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_WORKER_NAME` | Credenciais são lidas do ambiente durante a publicação. Não publicar nem trocar token nesta etapa. |
| Backup externo | `.github/workflows/hf86-backup-cifrado.yml` | GitHub Secrets `ALPHAFEST_BACKUP_SUPABASE_URL`, `ALPHAFEST_BACKUP_SERVICE_KEY`, `ALPHAFEST_BACKUP_AES_KEY_B64` | A execução exige repositório privado e `main` protegida; atualmente bloqueada. |
| Código implantado | Streamlit Cloud / GitHub | Integração de acesso ao repositório | Compatibilidade com repositório privado **não verificada**. Não alterar visibilidade sem teste por operador autorizado. |

## Sequência sem interrupção
1. Identificar a ocorrência histórica com scanner privado e verificar se corresponde a credencial real, qual projeto, tipo e escopo. **Não incluir valores em logs ou issues.** Caso confirmado, estabelecer resposta a incidente e rotação; não presumir que a chave esteja ativa.
2. Conferir no painel de administração do Streamlit o repositório e permissões da integração GitHub. Registrar evidência de compatibilidade e plano de rollback antes da mudança para privado.
3. Inventariar no painel correspondente todas as instalações que consomem a credencial comprometida, sem copiar valores. Provisionar substituta com escopo mínimo, atualizar consumidores e testar cada um antes de revogar a antiga. Evitar que ambos os segredos circulem por repositório ou chat.
4. Proteger `main` com PR/CI e restrição a push direto, condicionado ao plano GitHub e às permissões administrativas. Verificar regras efetivas.
5. Só depois planejar backup integral independente de GitHub Actions, incluindo banco, Storage, metadados e restauração isolada. **Não habilitar HF86 sem essas garantias.**

## Observações adicionais
- `public.app_data` apresentou advisory `INFO: rls_enabled_no_policy`. Com acesso exclusivamente por serviço isso pode ser deliberado, mas requer comprovar acesso e papéis antes de alterar RLS. Não houve mudança SQL.
- Rotacionar uma chave de servidor do Supabase sem mapear `cloud_db.py` e as integrações pode interromper a leitura e escrita do Manager.
- Este inventário é parcial: confirma arquivos selecionados e **não** comprova ausência de outros consumidores ou segredos em serviços externos.
- Referência operacional: issue #72 e PR #73. Esta atualização é documentação de preparação, não evidência de resolução da credencial.
