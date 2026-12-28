# HF176 — medição comparativa da geração de ZIP

O script `benchmark_zip_hf176.py` compara o método antigo (DEFLATE em todos os arquivos) com HF175 (ZIP_STORED em WebP/JPEG/AVIF), alternando a ordem dos cenários. Inclui CRC e comparação integral dos bytes extraídos.

## Limitações
- As amostras são bytes sintéticos determinísticos previamente comprimidos com zlib, nomeados com extensões de imagem para exercitar a lógica do ZIP. **Não representam fotos nem arquivos de catálogo reais**.
- O resultado varia conforme CPU e carga da infraestrutura do CI. Uma execução não comprova ganhos em todas as máquinas.
- Os tempos medidos refletem exclusivamente criação do ZIP em memória, não carregamento no site, CDN ou navegador.
- O teste não executa deploy, não coleta dados de clientes e não altera dados de produção.
- Avaliar variação de tempo e tamanho, já que ZIP_STORED pode aumentar ligeiramente o pacote mesmo ao reduzir CPU.

A recomendação de próximos ajustes dependerá de medidas reais do pacote de produção, quando disponíveis em ambiente autorizado.
