"""HF142: sinalizacao sem falsas garantias na tela de Protecao de Dados."""
from backup.backup_status_hf142 import situacao_protecao_hf142


def mostrar_situacao_protecao_hf142(st, config, indice, *, agora):
    resultado = situacao_protecao_hf142(config, indice, agora=agora)
    texto = resultado["mensagem"]
    data = resultado["ultimo_backup_em"]
    if data:
        texto += f" Ultimo registro interno: {data}."
    texto += " Este diagnostico nao verifica backups externos."
    if resultado["nivel"] == "error":
        st.error(texto)
    elif resultado["nivel"] == "warning":
        st.warning(texto)
    else:
        st.info(texto)
    st.caption(
        "O status nao comprova restauracao, integridade dos arquivos ou recuperacao completa. "
        "O backup manual continua disponivel no painel, com acao explicita do operador."
    )
    return resultado
