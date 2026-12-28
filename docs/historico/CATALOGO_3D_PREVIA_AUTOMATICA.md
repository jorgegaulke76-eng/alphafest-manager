# Catálogo 3D — prévia automática a partir de STL ou 3MF

## O que já está preparado
- `biblioteca_3d_previa_service.py`: `nome_sugerido(nome_arquivo)`, `gerar_previa_arquivo_3d(nome_arquivo, bytes)` e `salvar_previa_automatica(nome_arquivo, bytes, salvar_imagem=None)`.
- STL ASCII/binário: projeção da malha para miniatura PNG, sem fotos artificiais.
- 3MF: aproveita a miniatura PNG/JPG embutida quando existir; se não houver, tenta gerar uma prévia da malha simples.
- Arquivos STEP, STP, AMF, ZIP, RAR, 7z, GCODE e modelos 3MF complexos sem thumbnail: manter upload manual.
- O armazenamento de imagem aproveita a função existente `cloud_db.upload_catalog_image`, evitando perder prévias após reinício da aplicação.
- Testes unitários sintéticos e CI em GitHub Actions, sem modelos reais nem chamadas ao banco.

## Integração no formulário (proposta no PR #74)
- O formulário do `app.py` aceita upload 3D sem imagem manual em STL/3MF.
- Quando o campo Nome fica vazio, o nome sugerido deriva do arquivo e permanece editável se informado previamente.
- Se a imagem foi selecionada manualmente, ela é preservada e tem prioridade.
- Se não foi selecionada, o Manager cria uma miniatura PNG e a envia usando `upload_private_3d_file` para a mesma pasta privada `modelos/<id>/imagem` do fluxo original.
- O `arquivo_path` mantém o upload do original; não troca nem converte o projeto 3D.
- Na falha da geração, o cadastro não prossegue com imagem ausente; o usuário recebe orientação para enviar foto manual.
- Os cadastros existentes não são alterados; a geração ocorre somente no cadastro novo.
- A prévia aparece após o envio do formulário, antes da confirmação de salvamento. Não há nova etapa pré-envio.
- Testes unitários e `py_compile app.py` foram adicionados à CI. Ainda não houve teste operacional com arquivo real e persistência Supabase, portanto não afirmar implantação concluída até aprovação e incorporação do PR.

## Limitações
Limite de arquivo 32 MiB, 120.000 triângulos e amostragem para render até 3.500 triângulos. Prévias 3MF geradas só da geometria simples podem não refletir cores, múltiplas peças, transformações de componentes ou suportes. Priorizar thumbnail embutida quando disponível. Não divulgar arquivos 3D privados nem as chaves do Supabase.

**Status: formulário ligado na branch de desenvolvimento. Aguardando CI final, aprovação e merge; não publicado.**
