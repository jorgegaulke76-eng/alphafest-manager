# HF214 — gate preventivo de arquivos privados

Proteção adicional para o repositório AlphaFest Manager.

O `.gitignore` agora cobre chaves `.pem`, `.key`, `.p12`,
`.pfx`, pacotes `.age`, bancos SQLite e diretórios típicos de
comprovantes, pacotes cifrados, exportações privadas e backups.

O novo gate de CI examina **somente os nomes dos arquivos rastreados** com
`git ls-files -z`. Diferentemente de `.gitignore`, ele também falha
quando arquivos ignorados são forçados para o índice via `git add -f`.
O relatório contém apenas quantidades agregadas, não revela os caminhos
suspeitos. Não lê o conteúdo de nenhum arquivo nem acessa Supabase.

O gate NÃO substitui detector de segredos em conteúdo, auditoria do
histórico, revisão de PR ou política de organização. O formato por
extensão/caminho pode não capturar segredos indevidamente nomeados.
Para histórico antigo, não apaga, não reescreve e não modifica objetos
já publicados no Git. Em caso de exposição, revogar credenciais,
avaliar impacto e seguir procedimento controlado.

A rotina executa só em PRs e `main`, sem exportação nem alterações de
produção. Testes usam exclusivamente nomes fictícios.
