# HF157 — Criptografia de arquivo local por blocos (NÃO ativado)

O módulo `stream_cifrado_hf157.py` oferece cifragem **offline** AES-256-GCM de arquivos locais previamente existentes. Processa blocos de 1 MiB, usa nonce derivado de prefixo aleatório de 8 bytes e contador de 32 bits (cada contador usado no máximo uma vez por arquivo), autentica índice, tamanho e marcador final e rejeita pacotes adulterados ou truncados.

## Escopo
- Exige autorização explícita do chamador, chave AES de 32 bytes, origem regular e destino novo. Não sobrescreve backups antigos.
- A saída é exclusivamente cifrada; a verificação autentica o pacote sem extrair texto claro em disco.
- Remove arquivo de saída se houver falha na criação.
- Testes usam **somente dados fictícios**; nenhuma credencial do Supabase, bucket, orçamentos ou cliente foi acessado.

## Limites (essenciais)
- Este módulo cifra **um arquivo de cada vez** e não implementa backup, retenção, agendamento, upload, manifesto completo, recuperação nem geração de dump.
- A verificação é local e não prova que o arquivo foi exportado por fonte confiável, que o backup contém todas as tabelas e objetos, ou que a restauração da AlphaFest funcionará.
- Origem e destino são locais; não é um executor robusto para produção. Antes de operações reais será preciso prevenir modificações concorrentes, controlar permissões e acesso ao destino, definir chave e rotação e verificar escopo dos objetos.
- Os bytes claros já existentes na origem **não são apagados** por esta função.
- O repositório público não pode receber backups, dumps, chaves, logs sensíveis ou outros arquivos de clientes.
- Não altera o workflow HF86, deliberadamente bloqueado enquanto o repositório for público e a branch não estiver protegida.

## Passos pendentes para uma proteção efetiva
1. Definir armazenamento privado independente do GitHub, retenção e procedimentos para acesso e recuperação da chave.
2. Criar captura consistente de PostgreSQL e bytes dos três buckets Storage em executor **privado**, com limites de recursos.
3. Proteger manifesto e associar cada arquivo a uma execução de backup autenticada.
4. Verificar integridade e testar reconstrução de banco e arquivos em ambiente isolado antes de ativar qualquer agendamento.
5. Monitorar falta de cópia recente e falhas sem revelar dados pessoais.

A HF157 prepara apenas um componente local e não comprova um backup recuperável.
