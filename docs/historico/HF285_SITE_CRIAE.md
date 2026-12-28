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
A página reaproveita cabeçalho, rodapé e mascotes originais AlphaFest. O logotipo original do Criaê foi incorporado como assets/criae/criae_logo_oficial.webp, recuperado sem redesenho da arte do catálogo aprovado. O teste dedicado confere arquivo, transparência e que a página usa exatamente o mesmo conteúdo.

## Cuidados antes da publicação
1. Conferir visualmente o logotipo original Criaê incorporado e os mascotes oficiais na prévia.
2. Confirmar disponibilidade, pacote e valor com AlphaFest. Os valores do estudo 2027 não foram publicados.
3. Rodar testes do site e verificar criae/index.html no pacote final.
4. Testar navegação, sitemap, celular e fluxo de orçamento de ponta a ponta.
5. Publicar somente depois de aprovação visual e operacional.

A branch de desenvolvimento não altera automaticamente o site no ar.

## Homologação HF285
- Teste em GitHub Actions: unidade, ZIP de produção, sitemap e manifest de publicação.
- Navegador Chromium desktop e celular, verificando mensagem WhatsApp e campos do evento.
- A incorporação ao código do Manager, por si só, **não publica** o site na Cloudflare. Publicação deve preservar o pacote completo de dados ativos da AlphaFest.
