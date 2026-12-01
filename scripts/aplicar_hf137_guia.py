"""HF137: integracao pontual e idempotente na Central de Pendencias 3D."""
from pathlib import Path

arquivo = Path("app.py")
anterior = arquivo.read_text(encoding="utf-8")
ancora = '                if linhas_editaveis_hf124:\n'
marker = 'mostrar_guia_hf137(st, linhas_visiveis_hf123, ids_validos_hf124)'
if marker in anterior:
    print("HF137 ja integrada")
else:
    if anterior.count(ancora) != 1:
        raise RuntimeError("Ancora de edicao HF124 ambigua ou ausente")
    trecho = (
        '                # HF137: guia consultivo para abrir editor existente por tipo de pendencia.\n'
        '                from catalogo_3d_guia_ui_hf137 import mostrar_guia_hf137\n'
        '                mostrar_guia_hf137(st, linhas_visiveis_hf123, ids_validos_hf124)\n'
    )
    novo = anterior.replace(ancora, trecho + ancora, 1)
    compile(novo, str(arquivo), "exec")
    arquivo.write_text(novo, encoding="utf-8")
    print("HF137 integrada ao app.py")
