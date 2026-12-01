"""HF140: integrar atalho antes dos filtros existentes, de forma segura e idempotente."""
from pathlib import Path

arquivo = Path("app.py")
anterior = arquivo.read_text(encoding="utf-8")
ancora = '                # HF132: selecionar subcategoria e mostrar as pendencias na lista\n'
marker = 'mostrar_atalho_subcategoria_hf140(st, resumo_subcategorias_hf131)'
if marker in anterior:
    print("HF140 ja integrada")
else:
    if anterior.count(ancora) != 1:
        raise RuntimeError("Ancora HF132 ausente ou duplicada; nenhuma alteracao")
    trecho = (
        '                # HF140: atalho de filtro antes de instanciar os widgets HF132/HF123.\n'
        '                from catalogo_3d_foco_ui_hf140 import mostrar_atalho_subcategoria_hf140\n'
        '                mostrar_atalho_subcategoria_hf140(st, resumo_subcategorias_hf131)\n'
    )
    novo = anterior.replace(ancora, trecho + ancora, 1)
    compile(novo, str(arquivo), "exec")
    arquivo.write_text(novo, encoding="utf-8")
    print("HF140 integrada ao app.py")
