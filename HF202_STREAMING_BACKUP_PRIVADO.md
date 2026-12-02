# HF202 — empacotamento em streaming de SQL e Storage

A HF202 corrige a limitação da HF200 de carregar todos os arquivos inteiros
na memória. A API `preparar_pacotes_hf200` e seus resultados permanecem
compatíveis com HF196 e com os testes das HF200/HF201.

**Novidades**
- Validação SHA-256 dos SQLs e objetos por blocos de 1 MiB.
- Geração de tar em modo streaming, com leitura sob demanda de cada arquivo.
- Nova conferência dos hashes durante a própria gravação do tar para detectar
  alterações de conteúdo entre a verificação e o empacotamento.
- Permissões privadas (0700 nas pastas e 0600 nos arquivos), exclusividade
  da criação do destino e limpeza de saídas recém-criadas em caso de falha.
- Testes sintéticos com objeto de 24 MiB, verificando memória máxima medida
  pelo Python (tracemalloc), hash divergente e regressões HF200 e HF201.

**Limites de segurança e operação**
- O processamento em streaming reduz o uso de RAM, mas não torna a
  exportação real pronta: HF198 não garante todos os schemas internos,
  HF199 não garante ponto consistente quando objetos mudam durante download
  e falta destino externo e recuperação verificada.
- O índice privado de Storage e seus metadados ainda são lidos em memória,
  limitados a 16 MiB. Um bucket com muitos nomes pode atingir o limite.
- `tracemalloc` mede principalmente alocações gerenciadas pelo Python, não
  toda a memória do processo nem recursos do SO; não constitui prova de
  capacidade ilimitada.
- Os pacotes tar permanecem **em claro** até HF196 executar a cifragem age.
  Manter disco privado, controle de acesso e proteção contra falhas.
- As verificações de integridade não garantem instantâneo de origem:
  arquivos alterados simultaneamente precisam de snapshot/imutabilidade
  operacional. Uma mudança após conclusão ainda pode escapar.
- Não executar em GitHub público com dados reais. Nenhuma credencial ou
  exportação de produção é incluída neste PR; HF86 permanece bloqueada.
- `backup_completo` e `restauracao_comprovada` continuam falsos.

Próxima etapa: preparar executor realmente privado e destino externo
independente, seguido de restauração de homologação comprovada.
