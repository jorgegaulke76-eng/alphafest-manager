"""HF154: declaracao conservadora de cobertura de backups por plano.

A verificacao do plano vem de fonte administrativa; esta funcao nao consulta
Supabase, nao manipula credenciais e nao cria copias.
"""
from __future__ import annotations


def avaliar_plano_backup_hf154(
    plano: str | None,
    *,
    evidencia_backup_banco: bool = False,
    evidencia_backup_storage: bool = False,
    evidencia_restauracao_isolada: bool = False,
) -> dict:
    plano_normalizado = str(plano or "").strip().lower()
    plano_conhecido = plano_normalizado in {"free", "pro", "team", "enterprise"}
    plano_free = plano_normalizado == "free"
    acoes = []
    if not plano_conhecido:
        acoes.append("Confirmar plano e disponibilidade real no painel do provedor")
    if plano_free:
        acoes.append("Preparar copia externa independente do banco PostgreSQL")
    if not (evidencia_backup_banco is True):
        acoes.append("Validar existencia e integridade da copia do banco")
    if not (evidencia_backup_storage is True):
        acoes.append("Validar copia dos bytes dos objetos Storage")
    if not (evidencia_restauracao_isolada is True):
        acoes.append("Comprovar restauracao em homologacao isolada")
    return {
        "plano": plano_normalizado if plano_conhecido else "nao_verificado",
        "backup_diario_gerenciado_incluido_no_plano": plano_conhecido and not plano_free,
        "backup_diario_gerenciado_executado": False,  # Nao verificavel por este modulo.
        "recuperacao_comprovada": (
            plano_conhecido
            and evidencia_backup_banco is True
            and evidencia_backup_storage is True
            and evidencia_restauracao_isolada is True
        ),
        "acoes_pendentes": acoes,
    }
