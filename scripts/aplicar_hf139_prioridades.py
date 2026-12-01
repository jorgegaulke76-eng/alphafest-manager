"""HF139: acoplar painel consultivo ao resumo HF138 de forma idempotente."""
from pathlib import Path

arquivo = Path("app.py")
anterior = arquivo.read_text(encoding="utf-8")
ancora = '                # HF132: selecionar subcategoria e mostrar as pendencias na lista\n'
marker = 'mostrar_prioridades_hf139(st, resumo_subcategorias_hf131)'
if marker in anterior:
    print("HF139 ja integrada")
else:
    if anterior.count(ancora) != 1:
        raise RuntimeError("Ancora HF132 ausente ou duplicada")
    trecho = (
        '                # HF139: priorizacao consultiva por subcategoria da leitura atual.\n'
        '                from catalogo_3d_prioridades_ui_hf139 import mostrar_prioridades_hf139\n'
        '                mostrar_prioridades_hf139(st, resumo_subcategorias_hf131)\n'
    )
    novo = anterior.replace(ancora, trecho + ancora, 1)
    compile(novo, str(arquivo), "exec")
    arquivo.write_text(novo, encoding="utf-8")
    print("HF139 integrada ao app.py")
