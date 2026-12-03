"""HF220: painel conservador de seguranca e continuidade, somente leitura.

Os sinais recebidos sao metadados do diagnostico interno. Nao se consulta
Supabase, Storage, destinos externos ou chaves, e nenhuma evidência de
restauracao real e inferida a partir de um registro interno.
"""
from __future__ import annotations
from collections.abc import Mapping
import math


def consolidar_seguranca_hf220(diagnostico):
    diag = diagnostico if isinstance(diagnostico, Mapping) else {}
    idade = diag.get("backup_idade_horas")
    idade_valida = (
        type(idade) in (int, float)
        and math.isfinite(idade)
        and 0 <= idade <= 24 * 365 * 100
    )
    registro = diag.get("backup_ok")
    if registro is True and idade_valida:
        registro_estado = "Registro interno recente"
        registro_detalhe = "Metadado interno reportado; integridade ainda nao demonstrada."
    elif registro is False:
        registro_estado = "Exige conferencia"
        registro_detalhe = "Rotina interna nao confirmou backup recente."
    else:
        registro_estado = "Nao verificado"
        registro_detalhe = "Indicador de backup ausente ou invalido."

    itens = [
        {"Verificacao": "Registro interno de backup", "Situacao": registro_estado,
         "Evidencia e limite": registro_detalhe},
        {"Verificacao": "Integridade dos arquivos de backup",
         "Situacao": "Nao comprovada",
         "Evidencia e limite": "Registro, checksum isolado e teste sintetico nao validam um backup real completo."},
        {"Verificacao": "Copia externa independente",
         "Situacao": "Nao verificada",
         "Evidencia e limite": "Nao houve consulta autenticada a armazenamento externo."},
        {"Verificacao": "Cobertura PostgreSQL e Storage",
         "Situacao": "Nao verificada",
         "Evidencia e limite": "Sem inventario comparado de exportacao real e origem."},
        {"Verificacao": "Restauracao isolada completa",
         "Situacao": "Nao comprovada",
         "Evidencia e limite": "Testes com dados ficticios nao comprovam recuperacao real."},
    ]
    supabase = diag.get("supabase_ok")
    integridade = diag.get("integridade_ok")
    if supabase is False:
        itens.insert(0, {"Verificacao": "Conexao interna Supabase",
                         "Situacao": "Atencao",
                         "Evidencia e limite": "Teste interno nao confirmou conexao."})
    elif supabase is True:
        itens.insert(0, {"Verificacao": "Conexao interna Supabase",
                         "Situacao": "Conexao reportada",
                         "Evidencia e limite": "Nao testa gravacao, autenticacao nem transacoes."})
    else:
        itens.insert(0, {"Verificacao": "Conexao interna Supabase",
                         "Situacao": "Nao verificada",
                         "Evidencia e limite": "Sem indicador booleano valido."})
    if integridade is False:
        prioridade = "Atencao imediata ao diagnostico de integridade e aos backups."
    elif registro is False or registro is not True:
        prioridade = "Conferir registro interno e planejar backup externo validado."
    else:
        prioridade = "Validar copia externa independente e restauracao isolada real."
    return {
        "itens": itens,
        "prioridade": prioridade,
        "recuperacao_comprovada": False,
        "backup_externo_verificado": False,
        "dados_alterados": False,
    }
