# HF160 — ACL endurecida no banco de produção, 01/12/2026

As operações abaixo já foram aplicadas **diretamente no Supabase**, fora do GitHub:

- HF159: retirou TRUNCATE de `authenticated` em `public.app_data` e de `anon` e `authenticated` em `public.site_metrics_events`.
- HF160: retirou TRIGGER e REFERENCES de `anon` e `authenticated` nas duas tabelas.

Depois da alteração: `has_table_privilege` retornou **false** para TRUNCATE/TRIGGER/REFERENCES nos dois papéis das duas tabelas. A leitura `authenticated` de `app_data` e a inserção `anon`/`authenticated` em `site_metrics_events` permaneceram permitidas. `service_role` manteve privilégios administrativos.

As contagens após alteração eram 45 documentos em `app_data` e 1.186 eventos de métricas, sujeitas à atualização normal do site.

O arquivo `HF160_ACL_REPLAY.sql` é **um registro de infraestrutura para eventual reconstrução**. Ele não roda automaticamente no CI nem altera o banco no merge. Validar o ambiente de destino antes de qualquer execução.

**Riscos restantes:** RLS em `app_data` não possui políticas, e o uso do papel privilegiado pelo Manager precisa de revisão específica, sem liberar leitura ou escrita anônima. Como a HF160 foi uma mudança de permissões na produção, não confundir a incorporação deste documento com nova execução no banco ou com prova de backup recuperável.

Validação funcional ponta a ponta da aplicação publicada permanece pendente; somente permissões e contagens foram conferidas.
