# HF153 — Inventário para recuperação integral do AlphaFest Manager
Data de referência: 01/12/2026.

## Inventário auditado — apenas contagens de metadados
| Componente | Evidência |
| --- | --- |
| `public.app_data` | 45 documentos; última atualização observada em 01/12/2026 |
| `public.site_metrics_events` | 1.185 eventos |
| `storage.buckets` | 3 buckets (2 privados, 1 público) |
| `storage.objects` | 543 objetos |
| `auth.users` | 0 usuários nesta tabela (não significa ausência de contas do Manager) |
| Backups internos `backup_config` e `backups_index` | última referência em 08/09/2026; índice com 4 itens |

Números do inventário são um retrato pontual, não uma cópia de dados nem garantia de recuperação.

## Lacunas
- **Supabase gerenciado:** disponibilidade, datas, retenção e escopo dos backups do provedor ainda não foram confirmados por API administrativa ou painel. Nunca deduzir essa evidência a partir de `app_data`.
- **PostgreSQL:** uma cópia recuperável deve contemplar schemas, tabelas, relações, RLS, índices e configurações necessárias; o export HF86 não cobre isso integralmente.
- **Storage:** metadados de `storage.objects` não são os bytes dos objetos. É necessário inventariar e recuperar os 3 buckets e os arquivos propriamente ditos, preservando permissões.
- **Autenticação/integrações:** confirmar estratégias e segredos por inventário seguro, sem copiar credenciais para documentação.
- **Destino externo:** não há evidência confirmada de armazenamento criptografado e independente do GitHub.
- **Teste:** restauração integral em homologação isolada ainda não comprovada.

## Etapas seguintes
1. Confirmar backups do provedor, retenção e plano/custos no painel administrativo.
2. Criar estratégia de exportação privada do banco e dos arquivos Storage sem inserir material confidencial no GitHub.
3. Preparar homologação isolada e validar restauração usando contagens, integridade de arquivos, usuários e regras de acesso.
4. Definir alertas e retenção de longo prazo; ativar o executor apenas após validação e proteção do repositório.
5. Não alterar, restaurar ou escrever em produção nesta etapa.

O módulo `cobertura_recuperacao_hf153.py` é um avaliador offline: seus booleanos são declarações do chamador, **não verificações reais**. Um teste sintético com todos os booleanos `true` não constitui uma restauração comprovada.
