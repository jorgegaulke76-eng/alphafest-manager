# HF210 — critérios de recuperação em homologação privada

A HF210 **não restaura nada**. Acrescenta um checklist local para uma futura
operação de homologação **isolada**, com todos os bloqueios explícitos.

## O que deve ser controlado

- Isolamento do destino e proibição de credenciais de produção
- Autorização operacional prévia
- Escopo da aplicação e usuários de Auth
- RLS, políticas, roles/grants, funções e extensões
- Metadados e bytes do Storage
- Configurações e integrações externas
- Cifragem, controle de chaves e consistência temporal
- Integridade, roteiro de recuperação, validação funcional
- Plano de reversão e descarte seguro

O operador prepara um arquivo JSON **privado (0600, diretório 0700)**,
com `versao: 1`, `projeto`, `snapshot` (64 hex), `ambiente:
"homologacao_isolada"` e `controles` como lista de objetos contendo
`controle`, `estado` (`pendente` ou `declarado`) e
`evidencia_sha256` (64 hex para declarado, opcional para pendente).

```bash
python scripts/avaliar_prontidao_homologacao_hf210.py \
  /privado/plano.json --projeto alpha_ficticio \
  --snapshot aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
```

Os controles faltantes são considerados **pendentes**. O relatório mostra
quantidade de bloqueios e IDs genéricos dos controles, sem nomes de clientes,
arquivos ou segredos.

Mesmo que todos os 18 controles estejam declarados, a verificação
**não audita o conteúdo dos comprovantes SHA-256**. Portanto, retorna
sempre `autorizacao_de_restauracao=false`,
`evidencias_verificadas_independentemente=false`,
`homologacao_executada=false`, `restauracao_comprovada=false` e
`backup_completo=false`. Dados autoafirmados não liberam operações.

O teste do PostgreSQL com fixtures da HF205 não é substituto de uma
restauração completa do Supabase. É necessário validar dependências da
plataforma, usuários, objetos Storage, roles/RLS e funcionamento integral
do Manager em um ambiente **privado, isolado e autorizado** antes
de afirmar que o backup é recuperável.

Sem acesso a produção, sem banco real e sem serviço pago nesta HF.
