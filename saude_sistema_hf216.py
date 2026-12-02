"""HF216 — saúde operacional conservadora, sem credenciais ou dados pessoais.

Resumimos APENAS indicadores previamente calculados pelo Manager;
não mostramos mensagens de exceção, URLs privadas, tokens nem dados de pedidos.
A sondagem HTTPS opcional usa SOMENTE domínio público fixo da AlphaFest.
"""
from __future__ import annotations

from collections.abc import Mapping
import math
import urllib.error
import urllib.request


SITE_PUBLICO = "https://alphafest.com.br/"
TIMEOUT_SEGUNDOS = 4


class _SemRedirecionamento(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Nunca seguir para um host desconhecido; nem revelar destino em logs.
        return None


def _sondar_site_publico(*, url=SITE_PUBLICO, timeout=TIMEOUT_SEGUNDOS):
    """Sonda apenas resposta HTTP pública e não lê o corpo da página."""
    if url != SITE_PUBLICO or timeout != TIMEOUT_SEGUNDOS:
        raise ValueError("alvo_nao_autorizado")
    requisicao = urllib.request.Request(
        SITE_PUBLICO, headers={"User-Agent": "AlphaFestManager-Health/1.0",
                              "Accept": "text/html"}, method="GET")
    opener = urllib.request.build_opener(_SemRedirecionamento())
    try:
        with opener.open(requisicao, timeout=TIMEOUT_SEGUNDOS) as resposta:
            return resposta.status
    except urllib.error.HTTPError as exc:
        # Não expor detalhes, Location, corpo, cabeçalhos nem exceção.
        return exc.code


def verificar_site_publico_hf216(*, sondar=None):
    """Chamada explícita pelo botão da UI; nunca automaticamente no boot."""
    try:
        codigo = (_sondar_site_publico() if sondar is None
                  else sondar(SITE_PUBLICO, TIMEOUT_SEGUNDOS))
    except (OSError, ValueError, RuntimeError, TimeoutError, Exception):
        # A mensagem da exceção pode conter URL, headers ou credenciais.
        return {"estado": "indisponivel", "rotulo": "Sem resposta confirmada",
                "codigo_http": None, "conteudo_validado": False,
                "integracoes_privadas_testadas": False}
    if type(codigo) is not int or not 100 <= codigo <= 599:
        return {"estado": "indisponivel", "rotulo": "Resposta não verificável",
                "codigo_http": None, "conteudo_validado": False,
                "integracoes_privadas_testadas": False}
    if 200 <= codigo < 300:
        estado, rotulo = "respondeu", "Resposta HTTP recebida"
    elif 300 <= codigo < 400:
        estado, rotulo = "redirecionamento", "Redirecionamento informado"
    else:
        estado, rotulo = "erro_http", "Resposta HTTP sem sucesso"
    return {"estado": estado, "rotulo": rotulo, "codigo_http": codigo,
            "conteudo_validado": False, "integracoes_privadas_testadas": False}


def resumir_saude_sistema_hf216(diagnostico):
    """Interface segura para indicadores; falha fechado em flags inválidas."""
    diag = diagnostico if isinstance(diagnostico, Mapping) else {}
    supabase = diag.get("supabase_ok")
    integridade = diag.get("integridade_ok")
    if supabase is True:
        supabase_rotulo = "🟢 Conexão reportada"
        supabase_detalhe = "O teste interno reportou resposta; a escrita e os demais serviços não foram testados aqui."
    elif supabase is False:
        supabase_rotulo = "🟠 Contingência"
        supabase_detalhe = "O teste interno não confirmou conexão; verifique o ambiente pelo fluxo administrativo."
    else:
        supabase_rotulo = "⚪ Não verificado"
        supabase_detalhe = "Não foi recebido um resultado booleano válido do teste de conexão."
    if integridade is True:
        integridade_rotulo = "🟢 Indicador OK"
    elif integridade is False:
        integridade_rotulo = "🔴 Atenção"
    else:
        integridade_rotulo = "⚪ Não verificado"

    problems = diag.get("problemas")
    if isinstance(problems, (list, tuple)):
        total_problemas = min(len(problems), 100000)
    else:
        total_problemas = None
    schema = diag.get("schema_version")
    if type(schema) is not int or not 1 <= schema <= 999:
        schema = None
    idade = diag.get("backup_idade_horas")
    if (type(idade) not in (int, float) or not math.isfinite(idade)
            or not 0 <= idade <= 24 * 365 * 100):
        idade = None
    def _contador(nome):
        valor = diag.get(nome)
        return valor if type(valor) is int and 0 <= valor <= 100000000 else None

    return {
        "supabase_rotulo": supabase_rotulo,
        "supabase_detalhe": supabase_detalhe,
        "integridade_rotulo": integridade_rotulo,
        "problemas_total": total_problemas,
        "schema_rotulo": "v" + str(schema) if schema is not None else "Não verificado",
        "backup_idade_horas": idade,
        "auditorias": _contador("auditorias"),
        "lixeira": _contador("lixeira"),
        "integracoes": [
            {"Integração": "Supabase — conexão", "Estado": supabase_rotulo,
             "Limite": "Verificação interna; sem teste de gravação"},
            {"Integração": "Site público AlphaFest", "Estado": "Não testado",
             "Limite": "Sondagem manual por botão"},
            {"Integração": "Cloudflare — publicação", "Estado": "Não verificado",
             "Limite": "Nenhuma publicação ou API executada"},
            {"Integração": "Telegram — alertas", "Estado": "Não verificado",
             "Limite": "Nenhuma mensagem de teste enviada"},
            {"Integração": "Analytics / Search Console", "Estado": "Não verificado",
             "Limite": "Nenhuma consulta autenticada realizada"},
        ],
        "dados_operacionais_alterados": False,
        "segredos_exibidos": False,
    }
