# Organização do código — inventário e plano de pastas

Levantamento de 2026-12-29 (somente leitura, nenhum comportamento alterado).
Regra permanente: não interromper o uso diário da Anna nem perder nada existente.

## Inventário da raiz

- **472 arquivos `.py` na raiz**: 242 módulos + 230 arquivos de teste (`test_*.py`).
- **221 módulos** são alcançáveis a partir do `app.py` por imports diretos/indiretos.
- **21 módulos** não são alcançados pelo `app.py`, mas **todos têm referências** em
  testes, scripts ou workflows — nenhum é comprovadamente morto, então nenhum foi movido:
  `alphafest_dna`, `backup_plano_hf154`, `backup_readiness_hf152`,
  `benchmark_zip_hf176`, `biblioteca_3d_metadados_service`, `build_update_package`,
  `bundle_cifrado_hf156`, `cobertura_recuperacao_hf153`, `destino_backup_hf158`,
  `diagnostico_operacional_hf162`, `marketing_ai_engine`, `marketing_anna_renderer`,
  `marketing_anna_renderer_hf11`, `marketing_design_intelligence`,
  `marketing_prompt_builder`, `marketing_template_engine`, `peso_publicavel_hf174`,
  `stream_cifrado_hf157`, `template_library_engine`, `verificador_backup_hf155`
  (além do `__init__.py`). Vários são ferramentas de backup/CLI usadas fora do app.
  Observação: imports dinâmicos (ex.: `lazy_runtime`) podem esconder usos reais,
  reforçando não mover nada sem prova forte.

## Plano de pastas proposto (para aprovação futura, em rodadas)

Mover módulos vivos quebra imports; cada rodada deve mover um grupo pequeno,
ajustar imports e rodar a suíte completa antes do merge.

| Pasta proposta | Conteúdo | Módulos |
|---|---|---|
| `site/` | `site_*` (geração/publicação do site) | 49 |
| `catalogo/` | `catalogo_*` + `biblioteca_3d_*` | 34 |
| `propostas/` | `proposal_*` | 10 |
| `marketing/` | `marketing_*`, `alpha_*`, `thu_*` | 20 |
| `operacao/` | `central_*`, `operacao_*`, `anna_*`, planejamento/roteiro/resumo | ~17 |
| `backup/` | backup, bundle/stream cifrado, verificadores | ~12 |
| `testes/` | `test_*.py` da raiz (mover por último, ajustando o CI) | 230 |
| raiz | `app.py`, `config.py`, `constants.py`, `cloud_db.py` e demais serviços | ~100 |

Ordem sugerida: começar por `site/` (grupo mais isolado), depois `catalogo/`,
e só no fim os testes. Cada rodada em PR próprio, checks verdes antes do merge.

## Progresso — rodada site (2026-12-29)

- A pasta chama-se `site_alphafest/` (não `site/`): `site` colide com o módulo
  padrão do Python e `from site.foo import ...` falha.
- Movidos 18 módulos sem referência em workflows: adsense, conteudo_util,
  cutover, dicas_media_hf6524, entrega_rapida, favicon, galeria,
  institucional_adsense, integrity, posts_ui, pwa, quote_import_service,
  quote_intake, staging, texto_exibicao, whatsapp_context,
  youtube_multicanal e youtube_oauth. Imports e listas de arquivos
  (`update_hygiene.py`, `release_diagnostics.py`) ajustados.
- Restam 31 módulos `site_*` na raiz, todos citados diretamente em
  `.github/workflows/` (py_compile, paths, gate do ZIP). Mover esses exige
  editar os workflows na mesma rodada — fazer via pacote aplicado pelo Jorge,
  pois o GitHub App da Muse não tem permissão de workflows.

## Progresso — rodada catalogo (2026-12-29)

- Rodada site concluída depois do inventário: os 31 módulos `site_*`
  restantes foram movidos para `site_alphafest/` via pacote aplicado pelo
  Jorge (HF329), com correções de prefixo duplicado (HF331) e de
  `patch()` nos testes (PR #327). CI verde.
- Lote 1 do catálogo: movidos 23 módulos sem referência em workflows para
  `catalogo/` (biblioteca_3d_service, catalogo_3d_* hf121–hf141,
  catalogo_diagnostics_service, catalogo_midias_service,
  catalogo_orcamento_service, catalogo_runtime_index_service). Imports e
  listas de caminhos (`update_hygiene.py`, `release_diagnostics.py`)
  ajustados; sem `patch()` nem assets via `Path(__file__)` neste lote.
- Restam 11 módulos na raiz citados na lista py_compile de
  `.github/workflows/ci-testes-python.yml`: biblioteca_3d_custos_service,
  biblioteca_3d_descricao_service, biblioteca_3d_ficha_reset_service,
  biblioteca_3d_ficha_service, biblioteca_3d_filtros_service,
  biblioteca_3d_metadados_service, biblioteca_3d_previa_service,
  biblioteca_3d_prontidao_service, biblioteca_3d_selo_service,
  biblioteca_3d_simulador_ui e catalogo_modalidade_preco_service.
  Mover esses exige editar o workflow na mesma rodada — pacote aplicado
  pelo Jorge. Atenção: `biblioteca_3d_selo_service` acessa
  `assets/mascotes/logo_novo_alphafest.png` via `Path(__file__).parent`;
  ao mover, ajustar para `parent.parent`.

## Progresso — rodadas propostas/marketing (2026-12-29)

- Lote 2 do catálogo aplicado pelo Jorge (ea0a276): os 11 módulos restantes
  foram para `catalogo/`. Correção: caminho duplicado
  `catalogo/catalogo/biblioteca_3d_simulador_ui.py` em
  `test_hf107_simulador_ui.py`/`test_hf108_integracao_simulador.py`
  (partes 5/6 e 6/6 do CI).
- `propostas/`: movidos 9 módulos `proposal_*`. Resta `proposal_status.py`
  na raiz, citado em `.github/workflows/ci-testes-python.yml`
  (arquivos essenciais) — mover exige pacote aplicado pelo Jorge.
- `marketing/`: movidos 19 módulos (`marketing_*`, `alpha_*`, `thu_*`).
  Resta `thu_comercial_service.py` na raiz, citado no mesmo workflow —
  idem pacote. `alpha_live` manteve o JSON de presença na raiz
  (`parent.parent`) e `marketing_template_engine` manteve `BASE_DIR` na
  raiz do repo (assets).
- Restam do plano: `operacao/` (~17), `backup/` (~12) e `testes/` (230,
  por último), além dos 2 módulos acima via pacote.

## Progresso — rodadas operacao/backup (2026-12-29)

- Lote 2 propostas/marketing aplicado pelo Jorge (HF333, 4d4afe9):
  `proposal_status` → `propostas/`, `thu_comercial_service` →
  `marketing/`. Checks 12/12 verdes. Rodadas site, catalogo,
  propostas e marketing concluídas.
- `operacao/` lote 1: movidos 8 módulos sem referência em workflows
  (anna_snapshot_runtime_service, central_entregas_engine,
  central_operational_runtime, central_producao_engine,
  central_producao_painel_hf41, planejamento_compras_engine,
  planejamento_diario_hf49, planejamento_semanal_hf48). Imports e
  listas de caminhos ajustados.
- Restam 12 módulos de operação e 15 de backup na raiz, todos citados
  em workflows (ci-testes-python, hf61-resumo-diario,
  hf59-manager-update-gate) — mover exige pacote aplicado pelo Jorge.
  Atenção: `build_update_package` usa `Path(__file__).parent` como raiz
  padrão (ajustar para `parent.parent`); testes leem
  `Path("central_oportunidades.py")`/`Path("anna_fechamento_service.py")`
  e usam `patch("anna_agenda_service...")`/`patch("stream_cifrado_hf157...")`.
- Resta do plano: lote 2 acima (pacote) e `testes/` (230, por último).

## Estado final — organização concluída (2026-12-30)

- Lote 2 operacao/backup aplicado pelo Jorge (HF334, 284dd4e): os 12
  módulos de operação e 15 de backup restantes foram para `operacao/` e
  `backup/`. Checks 11/12; a falha restante era o passo que roda
  `python backup/benchmark_zip_hf176.py` sem a raiz no `sys.path`
  (import de `zip_assets_hf175`), corrigida inserindo a raiz do repo no
  `sys.path` no próprio script, sem mudar comportamento.
- **148 módulos organizados em pastas**: `site_alphafest/` 49,
  `catalogo/` 34, `marketing/` 20, `operacao/` 20, `backup/` 15,
  `propostas/` 10.
- **Raiz com 324 arquivos `.py`** (eram 472): 230 testes + 94 módulos
  do app (`app.py`, `config.py`, `constants.py`, `cloud_db.py` e demais
  serviços).
- **Testes mantidos na raiz por decisão**: os 230 `test_*.py` têm 74
  usos de `Path(__file__)` e 25 arquivos com `with_name()` assumindo a
  raiz, e o CI os cita pelo nome nas 6 partes; mover é ganho estético
  com risco alto. Se um dia mover, unificar em `tests/` (pasta já
  existente) em rodada própria, com a suíte completa validada antes.
