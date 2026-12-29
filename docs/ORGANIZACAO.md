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
