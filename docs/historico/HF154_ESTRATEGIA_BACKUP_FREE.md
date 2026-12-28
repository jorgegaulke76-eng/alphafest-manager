# HF154 — cobertura de backup: plano Free e armazenamento

Data da verificação: 01/12/2026.

A organização Supabase da AlphaFest foi consultada por ferramenta administrativa e identificada como `free`. A documentação oficial do provedor descreve backups diários gerenciados nos planos Pro, Team e Enterprise e indica exportações próprias no plano Free:
https://supabase.com/docs/guides/platform/backups

**Não há evidência de backup diário gerenciado incluído no plano atual.**
É diferente de afirmar que nenhuma cópia existe em qualquer provedor ou lugar; o histórico de backup interno do Manager não representa os serviços gerenciados do Supabase.

O inventário da HF153 mostrou, na data de referência, 45 documentos na `app_data`, 1.185 eventos de métricas, 3 buckets e 543 objetos no Storage. Uma exportação REST de `app_data` (HF86) não equivale a dump integral do banco. Backups de banco não incluem os **bytes** dos objetos no Storage.

## Estratégia proposta (ainda NÃO ativada)
1. Executor privado com acesso restrito e log de erros sem dados pessoais.
2. Dump integral do PostgreSQL incluindo estrutura, políticas e tabelas de aplicação, com ferramenta compatível e credenciais exclusivamente no executor.
3. Cópia dos bytes dos objetos de cada bucket Storage, com manifesto de objetos e hashes, mantendo política de acesso e integridade.
4. Criptografia autenticada, destino **independente do GitHub**, retenção definida, chave de recuperação guardada fora do executor e política de rotação.
5. Evidências de execução: data, escopo, contagem, resultado e verificação; falta de cópia dentro da janela dispara alerta.
6. Validação de restauração em homologação isolada, sem tocar produção, com conferência dos dados e arquivos.

Não criar credenciais, nem migrar o repositório para privado, nem fazer upgrade de plano sem avaliar impacto e obter aprovação explícita. Manter HF86 desativado enquanto o repositório é público e `main` não é protegida.

O módulo `backup_plano_hf154.py` é apenas um **avaliador de valores declarados** e não verifica a execução do backup. No código, `recuperacao_comprovada` só pode ser verdadeiro se todas as evidências forem passadas como `True`; isto não é prova independente de que elas existem. Os testes são totalmente sintéticos.
