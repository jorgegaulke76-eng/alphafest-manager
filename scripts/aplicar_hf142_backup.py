"""HF142: substituir indicador de backup enganoso por diagnostico conservador."""
from pathlib import Path
import ast

path = Path("app.py")
before = path.read_text(encoding="utf-8")
begin = '        ultimo_backup = str(cfg_backup.get("ultimo_backup_em", "")).strip()\n'
end = '        problemas_integridade, contagens_integridade = verificar_integridade_dados()\n'
marker = 'mostrar_situacao_protecao_hf142('
if marker in before:
    print("HF142 ja integrada")
else:
    if before.count(begin) != 1 or before.count(end) != 1:
        raise RuntimeError("Ancora nao encontrada exatamente uma vez; mantendo app intacto")
    start = before.index(begin)
    finish = before.index(end, start)
    if finish - start > 1200 or finish <= start:
        raise RuntimeError("Trecho de backup inesperado; mantendo app intacto")
    old = before[start:finish]
    if 'st.success(f"🟢 Proteção ativa' not in old:
        raise RuntimeError("Indicador antigo nao corresponde; mantendo app intacto")
    replacement = (
        '        # HF142: registros de backups nao comprovam recuperacao ou integridade.\n'
        '        from backup_status_ui_hf142 import mostrar_situacao_protecao_hf142\n'
        '        mostrar_situacao_protecao_hf142(\n'
        '            st, cfg_backup, carregar_indice_backups(), agora=agora_local()\n'
        '        )\n\n'
    )
    after = before[:start] + replacement + before[finish:]
    ast.parse(after)
    path.write_text(after, encoding="utf-8")
    print("HF142 integrada ao painel de Protecao de Dados")
