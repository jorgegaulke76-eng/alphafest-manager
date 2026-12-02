# HF213 — consolidação das pendências de recuperação (somente leitura)

A HF213 integra os relatórios JSON locais das HF206, HF208, HF209, HF210,
HF211 e HF212 em **um único resultado agregado** com a situação declarada
de cada etapa. Aceita etapas ausentes e as mostra como
`nao_apresentado`; nunca as considera aprovadas.

## Execução em diretório privado

Cada relatório existente deve ser um arquivo regular 0600 dentro de
diretório 0700. O programa não recebe nem divulga senhas, dados de clientes
ou os caminhos dos comprovantes no resultado. Exemplo ilustrativo:

```bash
python scripts/consolidar_relatorio_recuperacao_hf213.py \
  --hf206 /privado/relatorio_hf206.json \
  --hf208 /privado/relatorio_hf208.json \
  --hf209 /privado/relatorio_hf209.json \
  --hf210 /privado/relatorio_hf210.json \
  --hf211 /privado/relatorio_hf211.json \
  --hf212 /privado/relatorio_hf212.json
```

As contagens de pendências são classificadas por etapa. Este
agregador **não relê os arquivos de backup nem valida o significado dos
comprovantes**, não verifica a origem independente e não cruza por conta
própria a identidade/snapshot dos relatórios, pois cada relatório possui
apenas os campos de saída correspondentes. Por isso, não produz uma
pontuação que possa ser confundida com aprovação.

Mesmo quando nenhuma pendência é declarada, a saída mantém:
`evidencias_de_origem_checadas=false`,
`consistencia_do_snapshot_comprovada=false`,
`prontidao_operacional_aprovada=false`,
`restauracao_autorizada=false`, `backup_completo=false` e
`restauracao_comprovada=false`.

**Nada do sistema real foi auditado ou restaurado nesta versão.**
Os testes do GitHub utilizam somente resultados sintéticos. Relatórios
privados reais não devem ser enviados ao GitHub nem a repositórios
públicos.

## Pendências práticas (ainda não resolvidas)

- Auditar em host privado e autorizado as fontes reais, inclusive
  usuários Auth, objetos de Storage, políticas, roles e configurações.
- Obter backup coerente SQL/Storage e cópia externa independente,
  com cadeia de custódia e chaves protegidas.
- Executar uma recuperação integral em homologação isolada
  e validar os principais fluxos do Manager.
- Atualizar o escopo de testes de recuperação sem prejudicar a
  operação diária do site, do catálogo 3D e dos pedidos.
