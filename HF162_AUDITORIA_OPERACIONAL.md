# HF162 — Auditoria operacional sem gravação em produção

Data da verificação: 01/12/2026.

## Evidências confirmadas em consultas somente leitura
- O arquivo de versão `VERSAO.txt` já registra **HF161**.
- O Supabase mantém RLS habilitado nas tabelas `public.app_data` e `public.site_metrics_events`.
- Permissões efetivas verificadas: `anon` sem SELECT em `app_data`; `authenticated` com SELECT em `app_data`; `anon`/`authenticated` com INSERT em `site_metrics_events`, sem SELECT nesta tabela.
- O bloqueio de `TRUNCATE` HF159, para os papéis comuns, foi verificado em consulta anterior; as revogações de `TRIGGER`/`REFERENCES` HF160 foram verificadas e versionadas na HF161.
- 45 documentos em `public.app_data`, 1.187 eventos em `public.site_metrics_events`. Último evento observado às **15:51:48 UTC de 01/12/2026**. Contagens e horários são retratos pontuais e podem mudar.

## Observações
- As permissões e as contagens indicam que o banco permanece ativo e que o acesso esperado não foi revogado.
- **Não foi feito teste de escrita ou criação de evento real em produção**, portanto não afirmar que os fluxos de atendimento e métricas passaram em teste ponta a ponta.
- O único aviso do Security Advisor foi `rls_enabled_no_policy` (INFO) em `app_data`. Isso é compatível com uso exclusivamente servidor por `service_role`, mas a exposição da credencial precisa de revisão separada.
- Não foram abertos arquivos de clientes nem executadas operações de INSERT, UPDATE, DELETE ou restauração.

## Artefatos
- `diagnostico_operacional_hf162.py` avalia contratos de permissões a partir de evidências declaradas e **não consulta banco nem testa aplicativo**.
- `HF162_AUDITORIA_OPERACIONAL.sql` é uma consulta agregada para execução manual supervisionada, sem conteúdo de clientes.
- O CI executa apenas testes sintéticos; nenhuma credencial de produção é necessária.

## Próximo passo operacional
Validar os fluxos reais no ambiente publicado por observação não invasiva e, se necessário, teste em homologação isolada: salvar uma ficha fictícia, simular inserção de métrica e verificar retorno com credenciais apropriadas. A execução desse teste na produção ainda não foi autorizada pela presente auditoria.

A pendência mais grave continua sendo backup completo verificável do PostgreSQL e do Storage; nenhuma cópia recuperável foi comprovada.
