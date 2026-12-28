# HF89 — Plano de contenção e continuidade sem impacto na produção

Data de verificação: 29/11/2026. Registro operacional **sem credenciais, caminhos de achados históricos ou valores secretos**.

## Evidências verificadas
- HF88 incorporada em `main`; fluxo de testes e sincronização do rodapé executados com sucesso.
- Repositório GitHub permanece **público**. API de rulesets retornou lista vazia e o endpoint de leitura da branch `main` retornou `protected: false` na verificação de 29/11/2026. A `main` está **sem proteção efetiva** nesta consulta; tentativa anterior de consultar detalhes de branch protection retornou 403.
- O scanner histórico HF88 sinalizou um padrão compatível com segredo Supabase em commit antigo; **não foi demonstrado que seja credencial autêntica ou ativa**. O scanner é baseado em padrões e tem limitações.
- Workflow HF86 exige `repository.private == true`, `refs/heads/main` e `ref_protected == true`. Sua execução de backup de produção continua bloqueada no repositório público.
- Supabase do projeto AlphaFest estava `ACTIVE_HEALTHY` na consulta. Advisor de segurança apontou `INFO: rls_enabled_no_policy` em `public.app_data`: RLS ativado e sem políticas. Isso pode ser intencional para arquitetura com acesso exclusivo por servidor; **não** alterar políticas ou GRANT sem avaliar fluxos e permissões. Documentação: https://supabase.com/docs/guides/database/database-linter?lint=0008_rls_enabled_no_policy
- Backup interno de 08/09/2026 contém 26 documentos versus 38 no momento da HF88; falta `usuarios_config`. Recuperação de backup real integral ainda não comprovada.

## Limite de acesso à auditoria de segredos
- A integração GitHub desta sessão não permite consultar os endpoints privados `secret-scanning/alerts` e `code-scanning/alerts`; tentativas de leitura foram recusadas por restrição do conector. Isso **não confirma ausência de alertas**. A triagem deve ocorrer no painel Security por responsável autorizado e nenhuma credencial deve ser copiada para chats ou issues.
- O PR #73 executou o workflow preventivo HF87 com resultado `success` no commit `457f4a4`; esse teste não verifica acesso do Streamlit a repositórios privados nem a existência de segredos históricos.

## Portões antes de qualquer mudança operacional
1. **Triagem privada de segredo:** operador autorizado verifica falso positivo versus chave real, escopo, atividade, exposição, dependências e plano de resposta. Nunca copiar valor secreto para repositório, issue, PR, logs, chat ou relatório. Se confirmado, tratar como comprometido e rotacionar com continuidade, revogar chave anterior após verificação.
2. **Mapeamento de consumidores:** identificar variáveis e local de configuração, sem ler/expor valores, no Streamlit, Supabase, Cloudflare Workers, GitHub Actions e outros serviços conectados. Identificar ordem de implantação e rollback para rotação.
3. **Streamlit privado:** confirmar permissões GitHub App / deployment no Streamlit Cloud; documentar teste não destrutivo e rollback. Não alterar visibilidade antes da confirmação.
4. **Proteção da main:** verificar recursos do plano GitHub e regras aplicáveis, exigir PR/CI e restringir pushes diretos. Conferir no painel de administração e na API com credencial autorizada.
5. **Backups:** manter HF86 bloqueada até cumprir todos os requisitos. Uma exportação parcial de `app_data` não substitui backup PostgreSQL/Storage/Auth. Destino independente, retenção e restauração em homologação devem ser comprovados antes de declarar recuperação pronta.
6. **Publicação:** quando houver alteração de código aprovada e incorporada, sincronizar `VERSAO`, `VERSAO.txt` e `RELEASE_INFO.json` com o sufixo HF89, validar workflow e rodapé carregado no Streamlit.

## Checklist de aceite
- [ ] Triagem privada concluída sem exposição de valores.
- [ ] Se real, credencial rotacionada e consumidores testados sem interrupção.
- [ ] Acesso do Streamlit a repo privado comprovado antes de mudar visibilidade.
- [ ] Repositório privado e `main` protegida, verificações comprovadas.
- [ ] HF86 continua bloqueado até storage independente e restauração real isolada.
- [ ] Todos os três arquivos de versão e rodapé sincronizados após merge operacional.

## O que este documento não faz
Não consulta nem altera dados de clientes, pedidos, produtos, preços, orçamentos, armazenamento, credenciais, políticas RLS, branches protegidas, visibilidade, site Cloudflare ou backup. Não permite afirmar que a HF89 inteira foi concluída.

## Transicao do rodape para branch protegida (implementacao proposta no PR #73)
- O workflow de sincronizacao agora distingue `github.ref_protected`: se falso, preserva o comportamento atual; se verdadeiro, prepara o ajuste de `VERSAO`, `VERSAO.txt` e `RELEASE_INFO.json` em uma branch `automation/versao-...` e solicita PR, **sem push direto na main**.
- A automacao dependera das permissoes do GitHub Actions para **criar Pull Requests** e de branch creation para o bot. Deve-se confirmar essa configuracao antes de ativar regras de protecao.
- O PR de versao requer revisao/merge e controles de CI; nao supor que o rodape atualize imediatamente ao fazer merge operacional em uma `main` protegida.
- O workflow atual faz escrita direta somente quando `github.ref_protected` e falso; isto preserva compatibilidade provisoria, **nao** e uma protecao completa. Enquanto `main` permanecer desprotegida, a exposicao operacional permanece.
- A nova logica so entrara em producao apos incorporar o PR #73. Validar GitHub Actions e um caso controlado de release antes de declarar a troca concluida.

## Permissoes e validacao da transicao
- O workflow de sincronizacao foi separado em dois jobs: `validar` tem permissao `contents: read`, e `sincronizar` tem escrita apenas em push para `main`, apos validacao. A alteracao segue em PR rascunho, nao publicada.
- Segundo a documentacao atual do GitHub, Pull Requests criadas com `GITHUB_TOKEN` podem exigir aprovacao manual dos seus workflows de CI. Por isso, o PR automatico de versao nao pode ser tratado como publicacao completa sem conferir os checks e realizar merge autorizado. Referencia: https://docs.github.com/en/actions/concepts/security/github_token
- Antes de ativar branch protection, conferir em Settings > Actions > General a opcao que permite ao GitHub Actions criar Pull Requests, sem compartilhar tokens. Referencia: https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository
- Como a transicao depende das configuracoes administrativas do GitHub e de teste de fluxo completo em branch protegida, manter a HF89 em revisao e nao promover o PR automaticamente.
