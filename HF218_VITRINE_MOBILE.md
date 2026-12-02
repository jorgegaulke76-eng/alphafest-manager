# HF218 — Busca acessível e usabilidade da vitrine no celular

A HF218 reforça a experiência **da página de Produtos** sem redesenhar a identidade
visual, modificar artes, trocar a logo ou mudar os produtos cadastrados.

## Melhorias entregues no gerador HTML da vitrine

- Campo de busca com **nome acessível próprio** (não depende apenas do placeholder).
  Adiciona `inputmode="search"` e `enterkeyhint="search"` para o teclado móvel.
- Contador de produtos passa a ser anunciado como **status dinâmico** por
  leitores de tela, inclusive após a busca ou mudança de filtros.
- **Foco visível** em campos, filtros, cartões, botão de fechar a ficha,
  links de orçamento e atalho flutuante do WhatsApp para navegação por teclado.
- Filtros/subfiltros e botão de fechar ampliados para **pelo menos 44 px**
  na versão mobile para reduzir erros ao tocar na tela.
- Espaço inferior do conteúdo passa a respeitar a **área segura do aparelho**,
  evitando que o contato flutuante cubra o fim da página.
- Âncora de Produtos considera o cabeçalho fixo.
- Usuários que preferem **movimento reduzido** não recebem animações
  de cartões nem rolagem suave.

## O que permanece igual

- Produto, foto, logo e demais artes oficiais;
- Categorias e preços derivados do Catálogo oficial;
- Abertura da ficha e controle do carrinho;
- Links de orçamento e mensagem pelo WhatsApp;
- Comportamento de busca com/sem taxonomia, incluindo a mensagem
  de nenhum resultado e o botão de limpeza;
- Nenhuma alteração no banco, nos pedidos ou no site publicado.

## Verificação

GitHub Actions executa o teste HF218 (HTML semântico, CSS e integridade de dados),
mais regressões reais de busca, modal de produtos e revisão do orçamento com Node.
Os dados dos testes são fictícios e **não há deploy automático** nesta HF.

**Limitação:** esses testes não substituem a conferência visual com celulares
físicos, leitores de tela reais ou a verificação da versão efetivamente
publicada no site Cloudflare.
