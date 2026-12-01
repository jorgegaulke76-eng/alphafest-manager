"""HF153 — cobertura de recuperacao: avaliacao offline sem dados de clientes."""
from __future__ import annotations
from typing import Any


def avaliar_cobertura_hf153(
    inventario: dict[str, Any] | None,
    *,
    banco_exportado: bool = False,
    arquivos_storage_exportados: bool = False,
    destino_independente_validado: bool = False,
    restauracao_isolada_comprovada: bool = False,
    backup_provedor_verificado: bool = False,
) -> dict[str, Any]:
    """Nunca comprova recuperacao sem todos os requisitos explicitamente validados."""
    inv = inventario if isinstance(inventario, dict) else {}
    campos = ("documentos_app_data", "eventos_metricas", "buckets", "objetos_storage")
    dados_validos = all(
        isinstance(inv.get(k), int) and not isinstance(inv[k], bool) and inv[k] >= 0
        for k in campos
    )
    cobertura = {
        "banco_exportado": banco_exportado is True,
        "storage_exportado": arquivos_storage_exportados is True,
        "destino_independente": destino_independente_validado is True,
        "restauracao_isolada": restauracao_isolada_comprovada is True,
        "backup_provedor_verificado": backup_provedor_verificado is True,
    }
    return {
        "inventario_valido": dados_validos,
        "cobertura_pendente": [k for k, ok in cobertura.items() if not ok],
        "recuperacao_comprovada": dados_validos and all(cobertura.values()),
        "snapshot_real_criado": False,
    }
