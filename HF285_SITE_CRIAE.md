# HF285 - Área Criaê no site AlphaFest

Objetivo: criar /criae/ dentro do domínio AlphaFest, sem nova marca, novo domínio ou banco.

## O que foi integrado
- Home: destaque comercial e link de menu Criaê · Eventos.
- Landing: modalidades, dinâmica de escolha, pacotes, evento e orçamento.
- Produção: criae/index.html gerada junto às páginas existentes e adicionada ao sitemap.
- Publicação Cloudflare: rota adicionada à lista de arquivos permitidos.
- Orçamentos: contexto próprio criae e dados de modalidade, peça, evento e cidade.
- Testes unitários de navegação, conteúdo e ausência de preços não aprovados.

## Identidade
A página reaproveita cabeçalho, rodapé e mascotes originais AlphaFest. O logotipo oficial do Criaê deve ser adicionado como assets/criae/criae_logo_oficial.webp, a partir da arte já aprovada no catálogo original. Se o arquivo estiver ausente, o código deixa um título textual simples, sem fingir possuir um logotipo oficial.

## Cuidados antes da publicação
1. Inserir logotipo oficial Criaê com boa resolução, sem redesenhá-lo.
2. Confirmar disponibilidade, pacote e valor com AlphaFest. Os valores do estudo 2027 não foram publicados.
3. Rodar testes do site e verificar criae/index.html no pacote final.
4. Testar navegação, sitemap, celular e fluxo de orçamento de ponta a ponta.
5. Publicar somente depois de aprovação visual e operacional.

A branch de desenvolvimento não altera automaticamente o site no ar.
