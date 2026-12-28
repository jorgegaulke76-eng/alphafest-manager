# HF206 — auditoria offline de cobertura de recuperação

**Objetivo:** distinguir arquivos empacotados de um conjunto de dados
suficiente para recuperar o AlphaFest Manager. Nenhuma consulta a produção.

## Constatações da revisão do código

| Camada | Comportamento já implementado | Lacuna relevante |
|---|---|---|
| PostgreSQL / HF198 | Exporta roles, schema, data via CLI em host privado | Escopo padrão pode excluir schemas gerenciados como auth e storage |
| Objetos / HF199, HF203 | Copia bytes via S3 e confere listagens, ETag e hashes | Metadados do Storage e snapshot coordenado não demonstrados |
| Janela / HF204 | Confere declarações cronológicas e hashes locais | Não comprova pausa de escrita na origem |
| Cifragem / HF196 e HF200 | Cria TAR e pacotes age privados | Não é cópia externa independente com teste de recuperação real |
| Recuperação / HF205 | Restaura fixture SQL em PostgreSQL efêmero e confere objetos fictícios | Não valida Auth, RLS, grants, funções, integrações ou Manager real |

## Ferramenta acrescentada

`scripts/auditar_cobertura_recuperacao_hf206.py` compara dois **inventários
JSON privados** (0600 em pasta 0700). Os itens usam IDs opacos sem nomes de
clientes. O primeiro inventário representa o **escopo esperado auditado pelo
operador** e o segundo os **itens que a origem de evidência declara ter**,
com um SHA-256 declarado por item.

Ambos devem ter `versao: 1`, `projeto` (ID opaco sem credenciais),
`snapshot` (identificador de 64 caracteres hex) e `itens`.

Exemplo sintético de inventário esperado:

```json
{"versao":1,"projeto":"projeto_ficticio","snapshot":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","itens":[{"dominio":"dados_aplicacao","id":"pedidos"},{"dominio":"auth_usuarios","id":"usuarios"}]}
```

No inventário de evidências, cada item acrescenta `sha256` hexadecimal
com 64 caracteres. **O SHA declarado não é revalidado contra dados de origem
ou bytes de backup** nesta etapa. Não atribua veracidade a dados autoafirmados.

```bash
python scripts/auditar_cobertura_recuperacao_hf206.py /privado/esperado.json /privado/evidencias.json --projeto projeto_ficticio --snapshot aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
```

Categorias auditadas: dados da aplicação, usuários Auth, políticas Auth,
metadados Storage, bytes Storage, RLS, papéis/grants, funções/triggers/
extensões, Edge Functions, configurações/segredos, integrações externas,
migrações/código, consistência temporal, destino independente e
restauração em homologação.

O relatório apresenta **apenas contagens por categoria**:
`esperados`, `evidencias_declaradas`, `ausentes`, `extras` e
`inventario_definido`. Um domínio não listado pelo operador permanece
**sem escopo**, nunca é considerado coberto.

Mesmo com zero lacunas, todos os resultados de "backup completo",
"recuperação comprovada", "origem auditada" e "cobertura integral
comprovada" continuam **false**. A ferramenta não verifica a veracidade
dos inventários, cobertura física da origem, consistência temporal ou
possibilidade de restauração.

**Não armazenar inventários de produção, segredos ou dados pessoais em PRs
públicos nem usar GitHub Actions para examinar informações reais.**
A HF206 é um teste de método e catálogo de riscos; não autoriza iniciar
exportações nem interromper produção. A etapa seguinte é produzir a
relação real de ativos *em executor privado autorizado*, conferir a
cobertura com evidência independente e validar recuperação em ambiente
de homologação isolado.
