# HF87 — Blindagem preventiva do repositório AlphaFest

## Escopo da atualização
Esta etapa **não torna o repositório privado**, não altera branch protection, não cria Secrets e não executa backups de produção. Acrescenta uma auditoria de arquivos rastreados no commit HEAD e um gate de CI antes de novas alterações. O rodapé deve ser sincronizado pela automação da release para HF87.

## Situação confirmada em 28/11/2026
- `jorgegaulke76-eng/alphafest-manager`: público e `main` sem proteção.
- `HF86`: workflow de backup cifrado ainda bloqueado por essas condições.
- O Streamlit/Manager usa código do GitHub; qualquer mudança de visibilidade exige verificar previamente o acesso autorizado do Streamlit.
- Backups históricos existem no Supabase, mas a restauração recente não foi comprovada.
- A HF87 não altera esses cadastros, backups ou credenciais.

## Segurança adicionada
- `scripts/hf87_repo_security_audit.py` examina os arquivos textuais rastreados no HEAD, sem acessar o GitHub remoto, banco ou chaves de ambiente.
- Detecta formatos comuns de segredos, arquivos sensíveis acidentalmente rastreados e alterações que enfraqueçam o bloqueio da rotina HF86.
- Os resultados contêm **apenas nomes de arquivos e categorias de ocorrência**; nunca imprime tokens ou seus valores.
- Se encontrar algo suspeito, o CI falha para exigir revisão manual. Isso não demonstra necessariamente exposição real: padrões podem gerar falsos positivos.
- Não busca segredos em commits antigos, imagens, formatos binários, instalações externas nem dados do Streamlit Cloud. Uma auditoria histórica por ferramenta especializada continua necessária.
- As políticas efetivas de privacidade e proteção da branch são conferidas diretamente no GitHub, não inferidas apenas pelos arquivos do código.
- O backup permanece bloqueado enquanto a visibilidade for pública ou a `main` não estiver protegida; esta etapa **não o ativa**.

## Procedimento antes de alterar a visibilidade
1. Verificar conta/organização e plano do GitHub, incluindo disponibilidade de regras de proteção em repositórios privados.
2. Verificar a autorização do Streamlit Cloud sobre repositórios privados sem afetar a aplicação em produção.
3. Fazer uma revisão do histórico de segredos com ferramenta apropriada, revogar e substituir credenciais comprometidas se alguma for encontrada.
4. Decidir a política de proteção da `main` e a estratégia de aprovações/revisões.
5. Revisar o acesso dos responsáveis e executar uma nova auditoria; nunca colar tokens em chats, PRs ou issues.
6. Somente então avaliar a ativação manual e o teste isolado do backup HF86.

## Limitações e riscos
- GitHub Actions não é armazenamento independente para proteção a longo prazo; HF86 tem retenção de 7 dias e não inclui Storage, Auth ou backup `pg_dump`.
- O bloqueio por `github.ref_protected` é um pré-requisito útil, não comprova por si só a qualidade da política de branch.
- Check de arquivos do HEAD não substitui scanner de histórico e não determina se alguém já teve acesso a um segredo.
- Verificação criptográfica de arquivo não equivale a restauração de produção testada.

## Condições de liberação
- CI de HF87 e testes do rodapé aprovados.
- `VERSAO`, `VERSAO.txt` e `RELEASE_INFO.json` terminando em `HF87` após merge e sincronização.
- Não publicar Cloudflare por causa desta atualização; o site público fica intacto.
