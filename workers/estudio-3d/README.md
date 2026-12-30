# AlphaFest Estúdio 3D

Fontes dos Workers existentes no domínio alphafest.com.br.

| Arquivo | Worker | Rota |
| --- | --- | --- |
| `mercado-pago.mjs` | `alphafest-estudio-mercadopago-novo` | `/estudio-3d/mercadopago-novo/` |
| `planos.mjs` | `alphafest-estudio-billing` | `/estudio-3d/pagamentos/planos/` |
| `api.mjs` | `alphafest-estudio-api` | `/estudio-3d/api/` e `/estudio-3d/conta/` |
| `central.mjs` | `alphafest-estudio-central` | `/estudio-3d/central/` |
| `editor.mjs` | `alphafest-estudio-3d` | `/estudio-3d/` |

Execute `node --test workers/estudio-3d/test/integration.test.mjs` com Node.js 24. A suíte usa SQLite em memória, o esquema D1 e respostas simuladas dos provedores. Ela cobre a compra e o reembolso semanal, os ciclos mensal e anual, cancelamento, acesso vitalício, entrega autenticada de 3MF e o envio administrativo pelo Resend.

## Homologação e abertura

A contratação pública depende de `checkout_enabled` e `settlement_enabled` no registro da conta nova em `studio_mp_merchant_config`. Mantenha `checkout_enabled=0` até que os pagamentos em produção e a entrega estejam validados. Aplique `migrations/001_merchant_pilot.sql` e `migrations/002_3mf_deliveries.sql` antes da atualização dos Workers. O teste privado exige `settlement_enabled=1` e uma autorização vigente em `studio_mp_merchant_pilot` vinculada à aplicação, ao comprador e ao plano. A autorização antiga em `studio_mp_pilot` pertence ao fluxo anterior. O retorno semanal consulta o pedido da sessão diretamente no Mercado Pago e os eventos assinados seguem o mesmo processo de conferência. A expiração local por si só não desfaz um pedido no Mercado Pago.

Use a conta compradora legítima no checkout hospedado e confira o evento assinado, a conferência do pagamento pela API, o período na conta e a exportação com sessão. Confira o recebimento do teste em uma caixa autorizada pelo painel Resend. A confirmação administrativa de envio indica aceitação pela API. O estado de entrega deve ser verificado no Resend ou na caixa de entrada. Os estados das assinaturas devem ser conferidos incluindo um novo ciclo, cancelamento e o término do acesso pago.

A Stripe conserva as assinaturas existentes e o portal. A opção de contratação na Stripe usa sua configuração existente como alternativa quando o checkout público do Mercado Pago estiver fechado. As credenciais ficam nos bindings já configurados na Cloudflare.

## Navegação do Estúdio

Os Workers de editor, planos, conta e central importam `./navegacao.mjs`. Ao publicar no Cloudflare, inclua o arquivo de entrada como `main.js` e `navegacao.mjs` como segundo módulo JavaScript no mesmo envio. Preserve os bindings existentes. Inclua também `metricas.mjs` no editor, conta, central e Mercado Pago, e `painel.mjs` na central. O Mercado Pago não importa a navegação.

O destino de contratação é `/estudio-3d/pagamentos/planos/`. Os links antigos com `#planos` e a aba dinâmica do editor apontam para essa página. Ao atualizar o pacote do editor, confira os marcadores em `connectPlanButtons` e teste o clique em Planos a partir de Editor 3D e Meus projetos, inclusive em tela pequena.

O parâmetro `plano` aceita somente `project`, `weekly`, `monthly` e `annual`. Serve para destacar a escolha após a autenticação. A criação de pedido continua dependendo do envio do formulário pelo comprador.

## Projeto avulso

Aplique `migrations/003_project.sql` antes de atualizar os Workers. O novo registro em `studio_mp_project_config` começa com vendas desligadas. O valor 1 de `checkout_enabled` nessa tabela permite a venda quando a conta do Mercado Pago também está aberta. Voltar para 0 oculta novas compras e preserva a conciliação dos pedidos e os direitos adquiridos.

O preço é R$ 9,90 por um projeto durante 24 horas a partir da aprovação, sem renovação. O checkout recebe o identificador do projeto salvo localmente e o SHA-256 da arte e do gerador. O pedido usa a API Orders da conta atual, com referência própria. A autorização em `studio_mp_project_access` não concede Studio completo. A revisão de uma compra deve conferir o vínculo com o usuário, a duração de 86.400 segundos, o identificador do pedido, a transação confirmada e a situação de estorno.

O comprador deve reabrir o projeto no mesmo navegador em Meus projetos. Ajustes de medidas e parâmetros de impressão preservam a arte. Arquivos STL, ZIP e 3MF do avulso passam pela autorização do servidor a cada exportação. A API verifica o identificador e recalcula a assinatura da arte enviada. A geração da malha continua a cargo do editor no dispositivo do cliente.

## Cabeçalho da loja

O Worker `alphafest-navegacao` usa `site/site.mjs` como entrada, `estudio-3d/navegacao.mjs` como módulo relativo e o serviço `MAIN_SITE` vinculado a `alphafest-novo`. O catálogo permanece sob a publicação do Manager. Na zona, mantenha as regras mais específicas do Estúdio e a exceção dos recursos estáticos em `/assets/*`. Para alterações visuais, publique a mesma versão do cabeçalho na loja, nos quatro Workers do Estúdio e em Arquivos Digitais. Preserve os demais módulos em produção, os arquivos estáticos e os vínculos de cada serviço. Na loja, inclua também `site/destaques.mjs` e `site/inter.mjs`. As licenças da fonte e dos ícones estão em `site/THIRD-PARTY.txt`.

O menu v2 usa elementos HTML nativos para que a navegação continue funcionando com as políticas restritas de Conta, Planos e Central. A página inicial recebe os quatro atalhos em `#inicio > .hero-in` no momento da resposta. O Manager continua publicando a apresentação, as imagens, os banners e o catálogo normalmente. Confira as três imagens e o ícone de `destaques.mjs` ao renovar a biblioteca de artes. Teste com `node --test workers/site/site.test.mjs workers/estudio-3d/test/*.test.mjs`.

## Resultados do Estúdio

Aplique `migrations/004_metricas.sql` uma vez no D1 de produção junto com a publicação. A migração é aditiva e idempotente. O relatório e o CSV ficam na central administrativa, em `/estudio-3d/central/relatorios/`. A conferência diária lê somente os agregados de `studio_metrics_totals`, `studio_metrics_sources` e `studio_metrics_plans` para `period='daily'`. O fechamento corresponde às últimas 17h completas de Brasília e às 24 horas anteriores, com término exclusivo. A janela da divulgação começa em 18/12/2026 às 17h23 e fica disponível por 30 dias.

O navegador recebe um identificador aleatório do Estúdio por 30 dias. O servidor registra seu hash, o canal de uma lista fechada e eventos do editor visível. A chave de projeto é aleatória e local à página. A coleta respeita DNT e GPC. Aberturas e consultas administrativas eliminam registros de tráfego e atribuição com mais de 31 dias. A origem do cadastro ou pedido é salva sem o identificador de visita. O último canal externo em sete dias tem preferência sobre retorno direto. As métricas não recebem caminhos da arte, conteúdo do modelo, endereço de origem completo ou e-mail.

Ao mudar a versão do editor, confira também os marcadores de `measureModels`. Simule abertura sem geração manual e duas gerações válidas do mesmo projeto. Espere respectivamente zero e duas gerações com um só projeto. Uma falha de medição não pode bloquear a geração, o cadastro ou uma compra.

As vendas comerciais usam somente pagamentos verificados do Mercado Pago da conta nova. Os recebimentos são datados pela confirmação no servidor e desconsideram estornos. A primeira cobrança e as renovações são separadas pelo primeiro período pago por referência. O Pix interno tem uma exclusão específica por plano e par de horários, sem edição do pagamento ou dos direitos de acesso. Os históricos de testes e da Stripe continuam no bloco administrativo.

## Ejetor de brigadeiro

Publique `ejetor.mjs`, `silicone.mjs` e `miniatura.mjs` com o editor. O endereço `/estudio-3d/?produto=ejetor` abre o exemplo de flor de 30 mm. O código adiciona um gerador ao módulo de geometria do próprio Estúdio. A referência do projeto e o hash da arte incluem o gerador. A troca de ferramenta mantém rascunhos separados.

Ao atualizar os pacotes do editor ou do motor de modelagem, confira os marcadores de `studioProducts` e `studioModelWorker`. Teste o conjunto anterior, o novo exemplo e o envio de uma arte assimétrica com vazado. Salve e reabra cada projeto. Verifique a autorização pelo avulso, a prévia e as exportações em 3MF, ZIP e STL.

O cortador tem guia de 3,2 mm, o êmbolo tem base de 5 mm e a haste tem raio de 4 mm. O avanço máximo deixa a superfície de apoio 0,6 mm além da lâmina. Valide o curso retraído, intermediário e estendido e as malhas fechadas antes da publicação. A folga lateral controla o deslizamento e a folga do pino controla o encaixe quadrado. A impressão e o ajuste físico dependem da calibração. A geração digital não certifica a segurança para contato com alimentos.

## Formas para silicone

O endereço `/estudio-3d/?produto=silicone` abre a forma para silicone. O editor usa `modelos-estudio-v4.js` e mantém as rotas anteriores para abas já abertas. O arquivo de entrada importa `ejetor.mjs`, que integra os seletores e os módulos `silicone.mjs` e `miniatura.mjs`. Inclua os três módulos na publicação junto com navegação e métricas.

A forma com paredes inclui a base, o relevo e as paredes em uma peça fechada. A altura de preenchimento soma relevo e fundo de silicone. A borda de segurança tem 1,5 mm adicionais. A prévia do molde virado é calculada separadamente e seu volume em mm³ é convertido em mL. Somente `parts` vai para os arquivos de impressão. A matriz positiva pode ser exportada sem paredes, com base para desenhos separados ou sem base para um único desenho conectado. Os modos são ajustes do mesmo projeto. A autenticação e a verificação da arte do avulso usam o gerador `forma-silicone`.

Para conferir a geometria com os dois ativos originais do Estúdio, execute a partir deste diretório, ajustando os caminhos locais.

```sh
node test/silicone-geometry.mjs /caminho/model-worker-WywWKGfq.js /caminho/manifold-B_yLhOkb.wasm
```

O teste verifica 60 combinações de forma e arte, continuidade das malhas, dimensões limite e cálculo de volume de uma arte vazada. Confira também as exportações do navegador com arte enviada e a opção de matriz positiva. Um teste físico de impressão e preenchimento é necessário para verificar a vedação e a compatibilidade do material escolhido.

## Miniaturas em relevo

O endereço `/estudio-3d/?produto=miniaturas` abre um foguete de exemplo. A altura da arte é medida antes do contorno. O contorno segue a silhueta, envolve a arte ou forma uma placa arredondada. Partes desconectadas ganham uma placa comum e um aviso quando o contorno não basta para uni-las.

O pedestal oval ou retangular é opcional. Com ele, `mounted` mostra a montagem e `parts` contém a placa deitada e o pedestal separados. Sem ele, a placa sai com verso plano e sem lingueta. A folga padrão é 0,15 mm de cada lado e 0,4 mm no fundo do encaixe. Valide o ajuste e a estabilidade com a impressora e o material escolhidos. A aba Cores altera a prévia e salva as escolhas no projeto sem alterar a geometria. O 3MF usa materiais de base do padrão Core com cores sRGB na placa, no relevo e no pedestal. As faces acima da espessura da placa recebem o material do relevo. Alguns fatiadores ignoram as cores ou exigem a associação manual aos filamentos. STL e ZIP de STLs continuam sem cores.

A exportação em STL, ZIP e 3MF segue as permissões do Estúdio. O avulso usa o gerador `miniatura-relevo`, o projeto e a arte originais. O teste de geometria da seção anterior também verifica as miniaturas, a posição da lingueta e o espaço no encaixe.

## Etiquetas para lápis e canetas

A rota `/estudio-3d/?produto=lapis` abre a etiqueta de uma peça com nome em relevo. `lapis.mjs` constrói o texto localmente. A opção Clássica mantém o corpo original. Contorno, Cápsula e Nuvem usam o mesmo perfil em toda a altura do corpo. A borda vai de 0,8 a 4 mm e a região do encaixe se amplia para conservar a parede. O canal é subtraído de ponta a ponta. Informe de 4 a 22 mm, em passos de 0,1 mm, e adicione de 0 a 1 mm de folga total. O sextavado é medido entre faces opostas. A parede mínima, a altura do nome e o relevo têm ajustes independentes. Em **Nome → Estilo das letras**, Alinhadas preserva o desenho original. Intercaladas alterna as alturas, Onda segue uma curva e Dançantes inclina as letras em sentidos alternados. O controle Intensidade vai de 10% a 100%. Os estilos funcionam com todos os formatos e fontes. A altura do nome inclui o efeito, por isso o comprimento pode variar. Para um projeto avulso, defina nome, fonte, estilo das letras, intensidade e espaçamento antes da compra. As medidas e cores podem mudar sem alterar o desenho.

**Espaçamento entre letras** aproxima ou afasta os caracteres de −10% a +50% da altura da escrita antes do efeito. O ajuste também está disponível em Nome no enfeite termomoldado. O botão Restaurar espaçamento retorna a zero e mantém a fonte e os demais ajustes. Projetos antigos usam o espaçamento original.

A biblioteca contém 24 fontes. Em navegadores com a API Local Font Access, use **Fontes do computador → Usar fontes instaladas** para solicitar acesso, procurar pelo nome e selecionar uma opção. Também é possível escolher um arquivo TTF ou OTF individual de até 16 MB. O navegador processa a fonte no dispositivo. O projeto salvo conserva o desenho vetorial do texto e o nome da fonte, sem incorporar a biblioteca. Para trocar o texto em outra sessão, selecione a fonte local novamente.

O editor usa `modelos-estudio-v17.js`, mantendo as rotas anteriores. Publique o editor com `lapis.mjs` e `fontes.mjs`. O segundo arquivo contém os contornos das letras e os avisos de licença, também disponíveis em `/estudio-3d/fontes-lapis.txt`. Para reproduzi-lo, instale fontTools e os pacotes @fontsource 5.3.1 indicados em `tools/fontes.py` num diretório de trabalho e execute `python tools/fontes.py /caminho/node_modules/@fontsource`. O teste de geometria verifica as 24 fontes nos quatro formatos, a malha, as dimensões e as duas aberturas do furo. Antes de imprimir em série, teste uma unidade com o material e o diâmetro reais.

## Chaveiro com nome

Abra /estudio-3d/?produto=chaveiro. Em **Nome**, use as mesmas 24 fontes, fontes locais, quatro formatos, estilos de letra e espaçamento da etiqueta. A base segue o perfil escolhido em toda a espessura. Em **Argola**, posicione o furo à esquerda, no topo ou à direita. O diâmetro vai de 2 a 8 mm, a parede da alça de 1,6 a 3,5 mm e a espessura da base de 2 a 5 mm. Os valores iniciais são 4, 2 e 3 mm, respectivamente. A alça faz parte do corpo e o furo atravessa a base fora do nome.

Para um projeto avulso, escolha nome, fonte, estilo, intensidade e espaçamento antes da compra. A autorização vale só para aquele projeto de chaveiro. As medidas da argola e as cores continuam ajustáveis. O 3MF inclui as cores e o STL contém a geometria. Imprima uma unidade e confira o encaixe com a argola que vai usar antes de produzir um lote.

## Separação do uso interno

Aplique `migrations/005_internos.sql` após a migração 004 e antes de publicar a Central. As sessões ativas de administrador e da conta usada para o Pix de validação são identificadas no servidor. Os eventos de uso desses dois grupos ficam em tabela separada com retenção de 31 dias. A consulta `SELECT * FROM studio_metrics_internal WHERE period='daily'` complementa as três consultas diárias do painel. Compare `started_at` com o intervalo da janela. A separação vale desde sua ativação e preserva o histórico, as métricas comerciais e os direitos de acesso. Sem login, a equipe pode aparecer nos totais públicos.

## Enfeites termomoldados

Abra **Termomoldagem** na página inicial do Estúdio ou acesse /estudio-3d/?produto=termomoldagem. A prévia é pública. Para exportar, use o acesso Studio ou o projeto avulso com o mesmo desenho. No avulso, finalize o texto, a fonte, o estilo, a intensidade e o espaçamento ou escolha a imagem antes de comprar. O arquivo pode ser gerado novamente com novas dimensões durante a vigência do acesso. O link de Miniaturas em relevo é /estudio-3d/?produto=miniaturas.

Na opção **Nome**, o seletor de fontes, os estilos e o espaçamento são os mesmos da etiqueta. **Altura do nome** define de 4 a 60 mm em passos de 0,5 mm, com 12 mm iniciais. O tamanho inclui acentos e o efeito do estilo. A prévia mostra a altura gravada e avisa se o nome precisou ser reduzido para caber. **Ajustar nome à placa** ocupa a área disponível e mantém a proporção. Projetos antigos reabrem com o ajuste automático. Alterar a altura preserva os contornos armazenados e o direito do projeto avulso.

Em **Duplo 3D**, use **Imagem ou SVG** para seguir o contorno da arte. O modelo também aceita um nome em formato regular. Ao gerar, confira os três intervalos na prévia Fechado. Eles partem de terços do comprimento da borda externa, antes de incluir as abas. O motor procura áreas livres próximas para evitar pontas, reentrâncias e colisões. Em **Posição das presilhas** o deslocamento é uma porcentagem de um desses intervalos. A posição zero é automática. Se o desenho tiver ilhas, confira a borda comum criada pelo gerador. O relevo acompanha a área útil, inclusive em braços estreitos. A transição arredondada do macho acompanha o canto da fêmea com uma margem para a espessura da placa e a folga. A faixa nominal de apoio conserva 0,8 mm ou mais conforme a guia, na silhueta comum. As abas externas mantêm suas dimensões e o apoio para as presilhas. Gere o macho e a fêmea juntos; não misture com os da versão anterior. Faça uma prova física com a largura de extrusão e o material escolhidos. O perfil não tem reentrâncias na direção de extração. As abas e a borda de apoio permanecem planas. Partes muito finas podem ficar sem relevo. Nesse caso, aumente o tamanho ou a borda da arte.

A **Profundidade automática** parte de 27% da maior dimensão do contorno sem as abas. Desative em Essencial para definir de 3 a 60 mm por lado. A área útil e a **Altura máxima da fêmea** limitam a profundidade. A moldura mede no máximo 30 mm por padrão. Em Essencial, ajuste esse limite de 10 a 70 mm. A profundidade efetiva respeita a altura disponível, descontando a espessura, a folga entre faces e 2 mm livres sob a placa moldada. O relevo do macho acompanha essa profundidade útil. A base fica fora do encaixe e se soma ao relevo para determinar a altura total do macho. Compare o valor efetivo com o solicitado e faça um teste com o filamento escolhido. Projetos duplos anteriores abrem no ajuste manual com o valor salvo. Gere todas as peças juntas ao trocar de versão e evite misturar moldes antigos e novos.

Para um acabamento em tela, ative **Tela no 3MF · Giroide** em Essencial e ajuste **Densidade do giroide** entre 10% e 50%, em passos de 1%. A prévia é atualizada ao terminar o ajuste. O padrão é 25% e a porcentagem acompanha o projeto salvo. Projetos anteriores à opção de tela permanecem com a opção desligada. Abra como projeto no Bambu Studio ou PrusaSlicer e mantenha os objetos separados. O 3MF leva parâmetros por objeto em `Metadata/model_settings.config` e `Metadata/Slic3r_PE_model.config`. Nenhum perfil global, G-code, impressora ou temperatura é fornecido. Na prévia, veja o giroide simulado nas placas planas, nos encaixes e no enfeite moldado em **Fechado**. A simulação curva duas ou três seções representativas com o perfil do macho e preserva as aberturas das presilhas. O tamanho das aberturas reais depende do fatiador, do bico, das camadas e da deformação do material. Se a simulação ultrapassar o limite de complexidade, a prévia avisa e mostra as placas fechadas. As malhas exportadas continuam fechadas em STL e 3MF. Se usar STL ou se o importador descartar os parâmetros, aplique apenas às duas placas 2 paredes, preenchimento giroide na porcentagem escolhida, 0 camadas sólidas e espessuras mínimas de topo e fundo zeradas. Preserve as camadas sólidas dos moldes e das presilhas. Confira o resultado na prévia de camadas antes de imprimir.

No conjunto completo, imprima as duas metades planas, um macho, uma fêmea vazada e três presilhas separadas. Quando as silhuetas coincidem dentro da tolerância, um único berço acomoda as abas nas duas orientações. Molde a frente e, após o resfriamento, o verso no mesmo par. As vistas **Encaixe** e **2º encaixe** mostram as etapas. Se as silhuetas divergirem, o gerador mantém dois berços espelhados. Confira a mesa disponível para **cada molde** e reorganize as peças no fatiador mantendo a escala. Os moldes exigem no mínimo PETG. Em dois berços, a frente vai à direita e o verso à esquerda. Em ambos os casos, as gravações ficam para baixo. O verso espelha também o texto. Preserve a faixa plana das bordas e as janelas durante a moldagem. Depois de esfriar, junte as cavidades para dentro e trave cada presilha nas duas janelas correspondentes. A alça opcional fica na primeira presilha. Faça uma prova física de moldagem, ajuste e retenção antes de pendurar. A simulação geométrica não prevê a deformação do material.

No modo **Simples**, a placa plana recebe uma gravação em baixo-relevo e furo opcional. A prévia Curva simula uma dobra cilíndrica, preservando o comprimento da linha neutra. Em Encaixe, a placa aparece com a gravação voltada para a fêmea. As prévias ficam fora dos arquivos. O 3MF e o ZIP contêm a placa plana e, se selecionados, os dois moldes com as bases na mesa.

Em **Imagem ou SVG → Essencial → Formato do enfeite → Contorno da imagem**, a placa, o macho e a fêmea seguem a silhueta externa. O tamanho máximo de 40 a 140 mm inclui a alça quando ativada, preservando a proporção da arte. Ajuste a borda entre 1 e 6 mm. Elementos internos continuam na gravação. Se houver ilhas desconectadas, aumente a borda ou una as partes no desenho. A prévia Encaixe mostra a placa invertida. Para uma arte assimétrica, vire a placa e o macho da esquerda para a direita, mantendo o topo na mesma posição. O berço inclui espaço lateral para o movimento do contorno durante a dobra.

Na aba Moldes, **Borda do macho** ajusta a aba de manuseio de 4 a 12 mm, com 6 mm iniciais. A fêmea usa o mesmo contorno externo. A **Folga por lado** ajusta o rebaixo para a placa plana de 0,2 a 0,8 mm, inicialmente 0,3 mm em cada lado. As marcas centrais servem para alinhar as ferramentas e orientar a placa redonda, que pode girar. Faça uma prova a frio. Encaixe a placa com a gravação para baixo. Vire o macho sobre a fêmea e alinhe as marcas. O contato entre as bordas limita o curso. Os raios das faces úteis diferem pela espessura da placa mais a folga entre faces.

**PLA é proibido nos moldes. O mínimo é PETG.** Confirme a resistência do material à temperatura e à pressão de trabalho. O editor exige uma confirmação para cada conjunto gerado antes de habilitar downloads que incluam os moldes. O STL da placa pode ser baixado separadamente. O 3MF identifica os dois moldes com o material de referência PETG. A API exige permissão de exportação e sessão administrativa para o kit identificado. Os nomes dos STLs de moldes incluem o sufixo `-petg`. Confira o filamento no fatiador e na impressora, pois um arquivo não controla o carretel instalado. Aqueça apenas a placa, com proteção térmica e ventilação.

A deformação real, o retorno após a dobra e a resistência dos materiais ao calor exigem prova física antes de produção em série. Confira a área útil do fatiador e reorganize as peças se necessário. O teste com os ativos originais verifica as malhas de impressão, os perfis do par, o comprimento desenvolvido e a separação entre prévia e exportações.

## Marcador de taça (V18)

Abra /estudio-3d/?produto=taca. O módulo próprio `tacas.mjs` usa as 24 fontes do Estúdio e as fontes locais, sem API de IA. A placa (contorno ou arredondada) e a presilha aberta são desenhadas como uma peça fechada com relevo. A raiz arredondada e a boca alargada deixam o vão livre; ajuste a abertura a partir de uma medição real da borda da taça. Imprima deitada, com as letras para cima. Teste um marcador antes do lote, não force vidro e retire antes de beber ou lavar.

Separe de 1 a 12 nomes com vírgula ou quebra de linha. Os contornos de todos os nomes integram a arte salva. Nomes longos são reduzidos ao limite de largura, com aviso, e o lote é disposto em até 250 × 250 mm. O arquivo de conjunto é uma única malha contendo componentes independentes, separáveis no fatiador; a troca de cor ocorre na espessura da placa. As exportações existentes seguem as permissões do plano Studio. O projeto avulso de marcadores não é oferecido nesta etapa; não há alteração dos Workers de cobrança ou contas. Publique editor, ejetor, lapis, miniatura e tacas, mantendo os demais módulos e as rotas anteriores. O teste de geometria cobre 48 combinações e um lote de 12. A prova física de encaixe permanece necessária.


### V19 — estilo delicado
A opção padrão dos novos projetos é “Delicado · letras livres”. Mantém os vazados das letras no corpo, usa borda de 0,15 mm, longarina arqueada de 1,32 mm, pontes discretas e presilha de raiz circular com braços arredondados (parede nominal de 1,6 mm). Altura nominal de letras de 14 mm, placa de 2,4 mm e relevo de 0,8 mm. Os formatos Contorno e Placa arredondada da V18 continuam disponíveis e os ajustes de projetos salvos são preservados. Use `modelos-estudio-v19.js`, mantendo as rotas anteriores. A suíte testa 72 combinações, lote de 12, reduções reais de volume e a abertura livre da presilha. Teste físico de encaixe e resistência continua necessário, sobretudo com taças de vidro; não force.

### Clientes e cadastros e avisos administrativos
A rota `/estudio-3d/central/clientes/` usa a mesma autorização de administrador dos relatórios, sem cache e sem acesso de clientes comuns. Exibe somente os campos de contato e estado necessários para gestão; não exibe credenciais nem identificadores financeiros. A origem pode ficar desconhecida conforme a retenção de métricas. O histórico de pagamentos e o plano vigente são diferentes.

A migração `006_admin_clientes.sql` cria exclusivamente estruturas administrativas. Configure a linha privada de `studio_admin_alert_config` com destinatário autorizado, marco de início e `enabled=1`, sem expor o endereço no repositório. Configure o Cron Trigger do Worker de contas (`alphafest-estudio-api`) para `*/5 * * * *`; não altere os workers de cobrança. O envio administrativo usa o Resend existente, filas persistentes, chave de idempotência estável e limite separado dentro da cota diária para reservar capacidade de login. Avisos de aprovação e renovação usam recibos verificados, sem homologação ou Pix interno de validação. Avisos de cancelamento exigem uma assinatura de produção já paga e cancelada. Aceitação do provedor não comprova entrega. Para pausar, desative a configuração e o cron; nenhuma mudança de pagamentos ou permissões é necessária.

Testes: `node --test workers/estudio-3d/test/admin-clientes.test.mjs workers/estudio-3d/test/integration.test.mjs`.

### Relatórios por ferramenta
A migração `007_ferramentas.sql` acrescenta um identificador opcional e restrito aos nove geradores nos eventos de geração já existentes. Não registra imagem, nome digitado, geometria nem configurações do projeto. A captura ocorre somente após o resultado de um pedido manual bem-sucedido, com o gerador selecionado no momento do pedido. O identificador original de projeto e a deduplicação permanecem iguais. Os registros antigos e clientes ainda sem atualização contam em **Sem identificação**. O relatório e o CSV apresentam público, equipe e conta de teste separadamente, na mesma janela selecionada; a retenção anterior de 31 dias continua valendo. 
Aplique a migração primeiro, depois publique central (metricas/painel) e editor (editor/metricas); os módulos de conta e cobrança não precisam ser republicados. 

### Correção da plaquinha para colorir
O campo Simplificação usa incrementos de 0,005 mm exclusivamente no gerador de plaquinhas para colorir, aceitando o valor inicial de 0,045 mm sem alteração da geometria. O intervalo de 0 a 0,5 mm e o passo de 0,01 mm dos demais geradores permanecem inalterados. Publique apenas o Worker do editor (editor.mjs e colorir.mjs) com a chave de cache atualizada.

## Novos geradores (topo de bolo, letras, QR Pix, litofania, logo e suporte)

Abra `/estudio-3d/?produto=topo-bolo`, `cortador-letras`, `placa-qr-pix`, `litofania`, `chaveiro-logo` ou `suporte-celular`. O módulo `novos.mjs` segue o padrão dos demais: definição do produto, campos do editor reutilizando fontes e cores, geometria no Worker de modelos (`modelos-estudio-v21.js`, mantendo as rotas anteriores) e exportação STL/ZIP/3MF pelas permissões existentes do plano. Publique editor, ejetor, lapis, miniatura e novos juntos, mantendo os demais módulos e vínculos.

O topo de bolo junta nome e idade em relevo sobre placa com dois palitos. O cortador de letras gera um cortador por letra ou número, com ponta afunilada, parede e aba de apoio, distribuídos em mesa de até 230 × 230 mm. A placa QR Code Pix gera o BR Code e o QR Code (correção M, versões 1 a 12) no navegador a partir da chave, do recebedor, da cidade e do valor opcional, ou usa o código copia e cola colado. O layout segue o modelo de referência do Jorge: placa vertical arredondada com moldura em relevo, logo da empresa (upload com traçado local, altura ajustável) e/ou nome da empresa no topo, QR Code no meio com margem e zona de silêncio livres, e símbolo do Pix (desenhado vetorialmente, ligável/desligável) ao lado do texto embaixo; o padrão de cores é placa preta com relevo branco, trocável na aba Cores. Confira a leitura com o aplicativo do banco antes de imprimir em quantidade; se ele não ler módulos claros sobre placa escura, troque as cores. A litofania processa a foto no dispositivo, reduz para no máximo 128 × 128 pontos de cinza guardados no projeto e gera a placa com moldura e pés opcionais; imprima em filamento branco ou claro e confira contra a luz. O chaveiro com logo usa a arte da aba Imagem sobre placa arredondada ou seguindo o contorno, com furo e alça reforçados. O suporte de celular tem base, encosto inclinado, trava frontal com passagem de cabo e nome em relevo na base; meça o aparelho com a capa antes de produzir em série.

Nesta etapa, os seis geradores não são oferecidos como projeto avulso (como o marcador de taça) e as gerações contam como "Sem identificação" no relatório por ferramenta, até uma migração futura ampliar a lista de identificadores. Nenhuma imagem, chave Pix ou foto é enviada ao servidor: a geração continua no dispositivo do cliente e o download segue autorizado pelo plano.

Testes: `node --test workers/estudio-3d/test/novos.test.mjs` cobre payload Pix, versões do QR Code, grade e malha da litofania e a presença dos seis geradores no código do editor e do Worker de modelos. A geometria foi validada com o Manifold real fora do repositório; a prova física de impressão de cada ferramenta continua necessária antes da divulgação.
