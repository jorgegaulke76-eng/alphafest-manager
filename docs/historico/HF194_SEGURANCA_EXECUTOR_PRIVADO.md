# HF194 — bloqueio de relatórios e objetos expostos no gerador de inventário

**HF193 e HF194 são ferramentas offline, não uma exportação ou restauração de produção.**

## Problema confirmado

A HF193 já exigia pastas de trabalho privadas e criava inventários 0600,
mas podia ler o relatório de entrada e bytes dos arquivos de objetos ainda
acessíveis por outros usuários da máquina (por exemplo, modo 0644).
Esses dados podem conter metadados e conteúdos de clientes.

## Proteções adicionadas

- Exigir arquivos de entrada **regulares**, pertencentes ao mesmo usuário
  do processo e sem permissões de grupo ou de outros usuários (0600 ou
  configuração mais restritiva).
- Exigir diretório imediato do objeto privado e sob controle do executor.
- Abrir o relatório usando descritor com `O_NOFOLLOW`, verificar sua
  permissão, proprietário e tamanho com `fstat` depois da abertura.
- Conferir arquivos de objetos usando `fstat` do arquivo já aberto, evitando
  confiar somente em inspeções anteriores à abertura.
- Recusar entradas inseguras **antes** de criar inventário final.
- Preservar a saída exclusiva do HF193 em modo 0600, a comparação HF192 e o
  fato de `restauracao_comprovada` permanecer sempre falso.

## Limites e pendências

- As verificações foram projetadas para executor **POSIX/Linux privado**.
  Elas não são uma prova de segurança do sistema operacional ou das ACLs.
  Diretórios pais, mount points, contexto de container, processos e disco
  devem ser auditados separadamente antes de operar.
- Não impede um usuário com root ou o próprio dono de acessar/copiar dados.
- Não identifica todos os riscos de troca de arquivo fora do diretório
  confiável, nem oferece isolamento criptográfico dos dados de entrada.
- Nenhuma ferramenta deste PR executa `pg_dump`, consulta a API do Supabase,
  baixa Storage, configura Secrets, ativa cron, cria destino externo ou
  restaura banco.
- O repositório AlphaFest continua público; a HF86 deve permanecer bloqueada.
- Antes de uma cópia real ainda faltam executor privado confiável, destino
  independente, plano de retenção, segregação das chaves e restauração
  validada em homologação isolada.

Referência: HF193_GERADOR_INVENTARIO_PRIVADO.md.
