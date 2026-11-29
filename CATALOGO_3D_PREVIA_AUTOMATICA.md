# Catálogo 3D — prévia automática a partir de STL ou 3MF

## O que já está preparado
- `biblioteca_3d_previa_service.py`: `nome_sugerido(nome_arquivo)`, `gerar_previa_arquivo_3d(nome_arquivo, bytes)` e `salvar_previa_automatica(nome_arquivo, bytes, salvar_imagem=None)`.
- STL ASCII/binário: projeção da malha para miniatura PNG, sem fotos artificiais.
- 3MF: aproveita a miniatura PNG/JPG embutida quando existir; se não houver, tenta gerar uma prévia da malha simples.
- Arquivos STEP, STP, AMF, ZIP, RAR, 7z, GCODE e modelos 3MF complexos sem thumbnail: manter upload manual.
- O armazenamento de imagem aproveita a função existente `cloud_db.upload_catalog_image`, evitando perder prévias após reinício da aplicação.
- Testes unitários sintéticos e CI em GitHub Actions, sem modelos reais nem chamadas ao banco.

## Integração pendente na interface (obrigatória antes da publicação)
O cadastro no `app.py` ainda exige upload manual. Não remover esse campo nem publicar este PR como funcionalidade pronta até integrar a rotina no envio do arquivo, pois `biblioteca_3d_service.criar_registro` continua exigindo `imagem_path`.

Na rotina Streamlit existente, após upload do STL/3MF:
1. Mostrar `nome_sugerido(upload_3d.name)` apenas como valor inicial editável.
2. Quando a imagem manual estiver vazia, tentar `salvar_previa_automatica(upload_3d.name, upload_3d.getvalue())`.
3. Usar o caminho retornado como `imagem_path` ao criar registro; nunca modificar `arquivo_path` ou o modelo original.
4. Em `Previa3DError`, mostrar uma mensagem amigável e solicitar a imagem manual já oferecida pela interface.
5. Se usuário enviou uma imagem manual, mantê-la preferencial; nunca sobrescrever a arte selecionada.
6. No cadastro, exibir prévia antes de confirmar e não gerar novamente a cada rerun sem necessidade.
7. Validar no Streamlit e na persistência online que imagem e 3D continuam visíveis após novo login/restart.

## Limitações
Limite de arquivo 32 MiB, 120.000 triângulos e amostragem para render até 3.500 triângulos. Prévias 3MF geradas só da geometria simples podem não refletir cores, múltiplas peças, transformações de componentes ou suportes. Priorizar thumbnail embutida quando disponível. Não divulgar arquivos 3D privados nem as chaves do Supabase.

**Status: backend criado, interface ainda não integrada. Não mesclar como entrega completa.**
