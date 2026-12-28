# AlphaFest Manager

Sistema de gestão e site da **AlphaFest** (Alpha Fest Itatiba — festas, itens
personalizados e balões, Av. Manoel Virgínio de Almeida, 442, Itatiba-SP).
Site público: https://alphafest.com.br/

O repositório reúne duas coisas que compartilham os mesmos dados de catálogo:

1. **Manager** — aplicativo interno de uso diário da loja (orçamentos,
   catálogo, clientes, produção, financeiro), feito em Python/Streamlit.
2. **Site** — páginas públicas geradas a partir dos dados do Manager e
   publicadas via Cloudflare (Worker em `workers/site/`).

> ⚠️ O Manager é usado todos os dias na loja. Qualquer mudança deve ser
> feita em branch separada, com testes verdes, e só vai ao ar após aprovação
> e publicação pelo fluxo normal. Dados operacionais (clientes, pedidos,
> faturamento, estoque) **não** ficam neste repositório público.

## Como rodar o Manager localmente

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows; no Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Segredos (Supabase, OpenAI etc.) ficam fora do código: `st.secrets`
(`.streamlit/secrets.toml`, ignorado pelo Git) ou variáveis de ambiente.
Sem segredos configurados, o app roda em modo local/offline para testes.

## Como publicar

- **Manager:** segue o fluxo de atualização controlada da loja
  (`build_update_package.py`, `UPDATE_MANIFEST.json`, `UPDATE_INFO.md`).
  A versão exibida no rodapé vem de `VERSAO.txt` / `RELEASE_INFO.json`,
  sincronizados pelo workflow `sincronizar-rodape-manager.yml`.
- **Site:** o HTML é gerado pelos serviços `site_*_service.py`
  (pacote de produção via `site_cloudflare_publish_service.py`) e servido
  pelo Worker em `workers/site/site.mjs`, que injeta cabeçalho/menu
  compartilhado (`workers/estudio-3d/navegacao.mjs`). Publicar exige os
  dois passos, nessa ordem.

## Onde ficam os dados

- Dados operacionais: JSON sincronizados com o Supabase (acesso via
  `cloud_db.py`; esquema e funções em `supabase/`). Arquivos operacionais
  são bloqueados pelo `.gitignore` e pelo gate HF214 — nunca commitar.
- Backups: cópias cifradas com **age** (ver `HF85_CONTINUIDADE_BACKUPS.md`,
  `HF86_BACKUP_EXTERNO.md` e o workflow `hf86-backup-cifrado.yml`, que só
  roda em repositório privado e branch protegida).
- Catálogo/fotos do site: gerados a partir dos dados do Manager;
  imagens em `assets/`.

## Mapa rápido dos módulos

| Área | Onde |
|---|---|
| App do Manager (telas) | `app.py` + módulos `*_service.py` / `*_ui.py` na raiz |
| Site público (geração) | `site_*_service.py` (ex.: `site_completo_service.py`, `site_especialidades_hf283_service.py`) |
| Workers Cloudflare | `workers/site/`, `workers/estudio-3d/`, `workers/alertas-site/`, `workers/resumo-orcamentos/` |
| Scripts operacionais/backup | `scripts/` |
| Testes | `test_*.py` na raiz e `tests/` (234 arquivos) |
| CI | `.github/workflows/` |
| Documentação histórica | `docs/historico/` (registros por funcionalidade) |

## Códigos HF

Funcionalidades foram numeradas como **HFnn** ao longo do desenvolvimento;
o código aparece em nomes de arquivos, testes e documentos
(ex.: HF65 = linha comercial/vitrine, HF84–HF88 = fundação de segurança e
backup, HF214 = gate contra arquivos privados, HF259 = backup no Drive,
HF276–HF287 = site/SEO/Criaê). O registro de cada uma está em
`docs/historico/` e nos documentos mantidos na raiz.

## Testes

```bash
python -m unittest test_<modulo> -v     # um módulo
python -m unittest discover -s tests    # testes em tests/
```

Os gates de CI rodam em PRs para `main` e pushes; nenhum teste deve ser
removido sem substituto equivalente.
