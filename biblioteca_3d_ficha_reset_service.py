"""HF100: gerencia proxima ficha 3D somente apos salvamento confirmado."""

FICHA_3D_WIDGET_KEYS = (
    "biblioteca3d_nome_hf98",
    "biblioteca3d_subcategoria_hf98",
    "biblioteca3d_descricao_curta_hf97",
    "biblioteca3d_descricao_completa_hf98",
    "biblioteca3d_palavras_hf98",
    "biblioteca3d_preco_novo_hf100",
    "biblioteca3d_custo_novo_hf100",
    "biblioteca3d_material_novo_hf100",
    "biblioteca3d_tempo_producao_novo_hf100",
    "biblioteca3d_tempo_impressao_novo_hf100",
    "biblioteca3d_variacoes_novo_hf100",
    "biblioteca3d_aliases_novo_hf100",
    "biblioteca3d_campanhas_novo_hf658",
    "biblioteca3d_extras_novo_hf658",
    "biblioteca3d_publicar_site_novo_hf100",
    "biblioteca3d_exibir_preco_novo_hf100",
    "biblioteca3d_destaque_novo_hf100",
)
FICHA_3D_AUTOMACAO_KEYS = (
    "biblioteca3d_desc_ultima_sugestao_hf97",
    "biblioteca3d_ficha_ultimo_arquivo_hf98",
    "biblioteca3d_desc_ultimo_arquivo_hf97",
    "biblioteca3d_ficha_auto_hf98_nome",
    "biblioteca3d_ficha_auto_hf98_subcategoria",
    "biblioteca3d_ficha_auto_hf98_descricao_curta",
    "biblioteca3d_ficha_auto_hf98_descricao_completa",
    "biblioteca3d_ficha_auto_hf98_palavras_chave",
)
RESET_PENDENTE_KEY = "biblioteca3d_reset_apos_sucesso_hf100"
UPLOAD_GERACAO_KEY = "biblioteca3d_upload_geracao_hf100"


def solicitar_nova_ficha(estado):
    """Agenda limpeza para o proximo rerun, antes dos widgets serem instanciados."""
    estado[RESET_PENDENTE_KEY] = True


def aplicar_reset_pendente(estado):
    """Retorna True se houve reset; nao toca em buscas ou registros persistidos."""
    if not estado.pop(RESET_PENDENTE_KEY, False):
        return False
    for key in (*FICHA_3D_WIDGET_KEYS, *FICHA_3D_AUTOMACAO_KEYS):
        estado.pop(key, None)
    # file_uploader nao pode ter seu valor alterado via session_state.
    # A troca da chave remonta os uploaders vazios com seguranca.
    estado[UPLOAD_GERACAO_KEY] = int(estado.get(UPLOAD_GERACAO_KEY, 0)) + 1
    return True

# HF101: a selecao de outro arquivo inicia uma NOVA ficha,
# mesmo que o cadastro anterior contenha textos editados manualmente.
ULTIMO_MODELO_SELECIONADO_KEY = "biblioteca3d_modelo_selecionado_hf101"
IMAGEM_GERACAO_KEY = "biblioteca3d_imagem_geracao_hf101"


def assinatura_arquivo_3d(upload):
    """Distingue arquivos com o mesmo nome/tamanho sem copiar conteudo inteiro."""
    if upload is None:
        return None
    from hashlib import sha256
    buf = upload.getbuffer()
    size = len(buf)
    h = sha256()
    h.update(buf[:65536])
    if size > 65536:
        h.update(buf[-65536:])
    return (str(upload.name), size, h.hexdigest())


def iniciar_ficha_ao_trocar_arquivo(estado, assinatura):
    """Limpa apenas dados do formulario; preserva modelo enviado e catalogo."""
    anterior = estado.get(ULTIMO_MODELO_SELECIONADO_KEY)
    if assinatura is None or assinatura == anterior:
        return False
    for key in (*FICHA_3D_WIDGET_KEYS, *FICHA_3D_AUTOMACAO_KEYS):
        estado.pop(key, None)
    estado[ULTIMO_MODELO_SELECIONADO_KEY] = assinatura
    # Novo arquivo requer nova imagem opcional; o uploader 3D permanece intacto.
    estado[IMAGEM_GERACAO_KEY] = int(estado.get(IMAGEM_GERACAO_KEY, 0)) + 1
    return True
