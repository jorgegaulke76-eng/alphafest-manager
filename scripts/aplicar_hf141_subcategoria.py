"""HF141: inserir chamada consultiva antes do atalho HF134 com ancora exata."""
from pathlib import Path
file = Path("app.py")
before = file.read_text(encoding="utf-8")
anchor = '                # HF134: atalho consultivo, nunca salva nem altera a ficha.\n'
marker = 'mostrar_proximo_subcategoria_hf141('
if marker in before:
    print("HF141 ja integrada")
else:
    if before.count(anchor) != 1:
        raise RuntimeError("Ancora HF134 nao encontrada de forma unica")
    addition = (
        '                # HF141: proximo pendente respeita a subcategoria ativa e a ordem da tela.\n'
        '                from catalogo_3d_proximo_subcategoria_ui_hf141 import mostrar_proximo_subcategoria_hf141\n'
        '                mostrar_proximo_subcategoria_hf141(\n'
        '                    st, linhas_visiveis_hf123, ids_validos_hf124, filtro_subcategoria_hf132\n'
        '                )\n'
    )
    after = before.replace(anchor, addition + anchor, 1)
    compile(after, str(file), "exec")
    file.write_text(after, encoding="utf-8")
    print("HF141 integrada ao app.py")
