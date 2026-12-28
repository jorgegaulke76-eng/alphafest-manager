# HF287 — Criaê: história, identidade e caminho para marca independente

## Estado atual
**Criaê — Uma Experiência AlphaFest** deve crescer inicialmente em
`https://alphafest.com.br/criae/`. A narrativa e a identidade do Criaê são
próprias, mas a marca segue vinculada à AlphaFest no atendimento, na confiança
e na operação. **Nenhum domínio independente foi reservado, contratado ou ativado.**

## Identidade de marca
- Nome: **Criaê**
- Assinatura atual: **Uma Experiência AlphaFest**
- Frase: **Você imagina. Você cria. Você leva!**
- Mensagem: **No Criaê, você não leva apenas uma lembrança. Você leva uma história que ajudou a criar.**
- Tom: lúdico, acolhedor, inclusive para adultos, casamentos e eventos corporativos.
- Identidade visual: azul da AlphaFest; logo original Criaê; sem redesenhar logo, sem moldura pesada e sem branco sob os mascotes.

## História no site
A seção `#historia`, antes das modalidades, conta a pergunta que dá sentido à
experiência e o processo de imaginar, montar e levar a própria criação.
O texto aprovado foi isolado em `site_criae_brand_service.py` junto com os dados
de identidade e a URL atual, evitando duplicação em futuros sites e catálogos.

## Mascotes: regras de preservação
A imagem oficial `assets/mascotes/thu_fox_hero.webp` aparece sem alteração de
rosto, roupa, cor, proporção, nome, marca na roupa ou detalhes originais. Na página
há apenas leves transformações CSS de inclinação e composição com formas discretas.
Esses movimentos não criam uma roupa, pose ou rosto novos.

**Novas poses/figurinos** serão aprovados como assets individuais depois de
comparação lado a lado com a arte original. Sugestão de catálogo futuro:
- `assets/criae/mascotes/thu_fox_imaginando.webp`
- `assets/criae/mascotes/thu_fox_montando.webp`
- `assets/criae/mascotes/thu_fox_entrega.webp`
- `assets/criae/mascotes/thu_fox_evento_formal.webp`

Os caminhos acima são **planejamento**, não arquivos publicados. Nunca criar
ou substituir sem aprovação visual; não inverter horizontalmente logotipos
dos personagens nem gerar roupas que cubram os sinais essenciais de identidade.
Manter masters e derivações de produção documentados.

## Estrutura portátil
- `site_criae_brand_service.py`: nome, assinatura, slogan, história e URL atual.
- `site_criae_hf285_service.py`: landing, SEO, formulário e componentes AlphaFest.
- `site_criae_3d_icons.py`: elementos 3D SVG independentes de CDN e sem dependência de fonte.
- `assets/criae/criae_logo_oficial.webp`: logo Criaê aprovado.
- `assets/mascotes/thu_fox_hero.webp`: arte atual Thu e Fox.

Hoje a página mantém a *casca* da AlphaFest: cabeçalho, rodapé, PWA, SEO,
métricas e orçamento. Um futuro site independente deverá fornecer seu próprio
shell, sem modificar os conteúdos da história.

## Como decidir quando vale separar o domínio
Analisar pelo período de adaptação, com dados do Manager e custos reais:
1. Quantos acessos chegam à rota `/criae/` e quantos avançam ao orçamento.
2. Quantas solicitações viram propostas aprovadas e eventos realizados.
3. Margem de cada pacote após peças, DTF, equipe, transporte, perdas e impostos.
4. Satisfação dos clientes, fotos reais autorizadas e recorrência.
5. Capacidade da operação de atender sem comprometer produtos AlphaFest.

Não fixar data, promessa de rentabilidade ou meta numérica sem dados reais.

## Futuro desmembramento — execução segura, quando aprovado
1. Confirmar o domínio disponível, questões de marca e infraestrutura.
2. Criar o novo site com as mesmas artes **originais**, acessibilidade,
   responsividade, políticas de privacidade e páginas comerciais.
3. Atualizar e testar separadamente configurações de analytics, captação e
   integração com o Manager, incluindo CORS e validação de origem da Edge
   Function. Não copiar chaves secretas para navegador ou repositório.
4. Preservar IDs de campanhas, referências de orçamento e deduplicação.
5. Somente após o novo site estar funcional, mudar canonical para o novo
   domínio, criar mapa de redirecionamentos **301** de `/criae/` para a
   página equivalente, atualizar sitemap e links internos.
6. Manter ligação de marca no site AlphaFest (ex.: "Criaê, uma experiência
   criada pela AlphaFest") e monitorar Search Console, tráfego e falhas após
   a migração.

**Não fazer agora:** registro de novo domínio, mudanças de DNS, redirecionar
`/criae/`, publicar canonical novo ou publicar um site de teste vazio.
A publicação do Criaê na AlphaFest segue o fluxo do pacote real do Manager.

## Validação HF287
- Testar cópia da história, acessibilidade dos cabeçalhos, fallback dos mascotes,
  unicidade dos IDs de gradiente SVG e URL canonical atual.
- Conferir no Chromium com o mesmo cabeçalho original da AlphaFest, em desktop e celular.
- Validar que o formulário e as modalidades anteriores continuam intactos.
