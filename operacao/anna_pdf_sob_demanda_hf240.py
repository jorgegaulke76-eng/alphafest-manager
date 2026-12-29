"""HF240: geração de PDF apenas após solicitação explícita na sessão."""
from collections.abc import MutableMapping
from document_runtime_service import stable_signature

def pdf_sob_demanda_hf240(preparados: MutableMapping, chave: str, dados, *, solicitado=False, construir=None):
    if not isinstance(preparados, MutableMapping):
        raise TypeError("cache invalido")
    if not chave:
        raise ValueError("chave ausente")
    assinatura = stable_signature(dados)
    anterior = preparados.get(chave)
    if not solicitado:
        if isinstance(anterior, dict) and anterior.get("assinatura") == assinatura and isinstance(anterior.get("pdf"), bytes) and anterior["pdf"].startswith(b"%PDF-"):
            return anterior["pdf"]
        preparados.pop(chave, None)
        return None
    try:
        pdf = construir() if callable(construir) else None
    except Exception:
        preparados.pop(chave, None)
        return None
    if not isinstance(pdf, bytes) or not pdf.startswith(b"%PDF-"):
        preparados.pop(chave, None)
        return None
    preparados[chave] = {"assinatura": assinatura, "pdf": pdf}
    return pdf
