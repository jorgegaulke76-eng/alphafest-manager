"""Aplicar HF135 ao app.py com ancora exata e sem reformatar o restante do Manager."""
from pathlib import Path

path = Path("app.py")
before = path.read_text(encoding="utf-8")
anchor = '                st.caption("Fichas comerciais e sincronização são indicadores independentes. Preço sob consulta não é pendência obrigatória.")'
call = 'renderizar_progresso_revisao_3d(st, linhas_hf123)'
if call in before:
    print("HF135 ja integrada; sem alteracoes")
else:
    if before.count(anchor) != 1:
        raise RuntimeError("Ancora HF128 nao encontrada uma unica vez. Nao alterar app.py.")
    insertion = (
        '\n                # HF135: indicadores globais, sem alterar dados ou salvar.\n'
        '                from catalogo_3d_progresso_ui_hf135 import renderizar_progresso_revisao_3d\n'
        '                renderizar_progresso_revisao_3d(st, linhas_hf123)'
    )
    after = before.replace(anchor, anchor + insertion, 1)
    compile(after, str(path), "exec")
    path.write_text(after, encoding="utf-8")
    print("HF135 integrada ao app.py (validacao de sintaxe aprovada)")
