# HF152 — pré-requisitos do backup independente (01/12/2026)

## Verificações reais, somente leitura
- Repositório `jorgegaulke76-eng/alphafest-manager`: **público**.
- Branch `main`: **não protegida**.
- O workflow HF86 existente exige `github.event.repository.private == true`, `github.ref == 'refs/heads/main'` e `github.ref_protected == true`. Portanto não está elegível para execução nas condições atuais.
- No Supabase AlphaFest, a configuração do backup **interno do aplicativo** permanece com `ultimo_backup_em = 2026-09-08T22:21:47.505938-03:00`; índice com 4 registros. Isso não comprova se o provedor oferece ou executou backups gerenciados.

## Escopo real da HF152
`backup_readiness_hf152.py` compara condições declaradas e retorna bloqueios. **Não lê segredos, não acessa clientes, não executa backup nem restauração.** Seu resultado não é evidência de estado real se os valores fornecidos não foram consultados de fonte confiável.

## Antes de habilitar backups externos
1. Revisar compatibilidade Streamlit e integrações antes de tornar o repositório privado; configurar proteção de `main`, revisão e CI.
2. Confirmar por fonte administrativa os backups gerenciados Supabase, retenção aplicável, cobertura e política de recuperação.
3. Definir destino de armazenamento criptografado, privado e **independente do GitHub**, retenção e política de acesso.
4. Fazer inventário separado do banco PostgreSQL, Storage (arquivos/3D/imagens), Auth/configurações e funções; a HF86 exporta apenas documentos operacionais de `app_data`.
5. Proteger a chave AES e credenciais somente no servidor; validar menor privilégio e guardar chave de recuperação fora da plataforma.
6. Testar recuperação em **projeto de homologação isolado**, nunca em produção, com evidência de integridade e reconstrução.
7. Só depois revisar o agendamento HF86, alertas por falha, retenção e confirmação diária; `schedule` do GitHub Actions é best effort.

**Estado neste PR:** preparação e testes sintéticos. Nenhuma mudança de visibilidade, branch protection, secrets ou produção. Não declarar backup ativo ou recuperação comprovada.
