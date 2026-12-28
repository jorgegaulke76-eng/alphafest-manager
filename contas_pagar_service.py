"""Contas fixas mensais. A referência é sempre o mês do vencimento.

As parcelas são calculadas na leitura. Só ajustes e baixas materializam um
mês, de modo que abrir a Central não grava nada nem duplica lançamentos.
"""
from __future__ import annotations

import calendar
from copy import deepcopy
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from uuid import uuid4

DOC_KEY = "contas_a_pagar_db"
CATEGORIAS = ("Aluguel", "Água", "Energia", "Internet e telefone", "Sistemas e assinaturas",
              "Contabilidade", "Impostos e taxas", "Fornecedores", "Outras")


def mes(dia: date) -> str:
    return dia.isoformat()[:7]


def _primeiro(ref):
    return date.fromisoformat(ref + "-01")


def mes_seguinte(ref):
    return mes(_primeiro(ref).replace(day=28) + timedelta(days=4))


def centavos(valor):
    if valor is None:
        raise ValueError("Informe o valor da conta.")
    valor = Decimal(str(valor))
    if not valor.is_finite() or not 0 < valor <= Decimal("99999999.99"):
        raise ValueError("Informe um valor maior que zero, até R$ 99.999.999,99.")
    total = int((valor * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    if total < 1:
        raise ValueError("O valor mínimo é R$ 0,01.")
    return total


def reais(total):
    inteiro = f"{total // 100:,}".replace(",", ".")
    return f"R$ {inteiro},{total % 100:02d}"


def regra(nome, categoria, valor, dia, aviso=10, observacao=""):
    nome = " ".join(nome.split())
    if not nome or len(nome) > 80:
        raise ValueError("Informe o nome da conta com até 80 caracteres.")
    if not 1 <= dia <= 31 or not 0 <= aviso <= 30 or categoria not in CATEGORIAS:
        raise ValueError("Confira a categoria, o dia do vencimento e o prazo do lembrete.")
    return dict(nome=nome, categoria=categoria, previsto=centavos(valor), dia=dia,
                aviso=aviso, observacao=observacao.strip())


def vigente(conta, ref):
    return conta["inicio"] <= ref and (not conta.get("fim") or ref < conta["fim"])


def regra_em(conta, ref):
    regras = conta["regras"]
    return regras[max(k for k in regras if k <= ref)]


def parcela(conta, ref):
    """As exceções ficam intactas depois de alterações do cadastro mensal."""
    if not vigente(conta, ref):
        raise ValueError("A conta não está ativa nesse mês.")
    if ref in conta["meses"]:
        return dict(conta["meses"][ref])
    config = regra_em(conta, ref)
    d = _primeiro(ref)
    ultimo = calendar.monthrange(d.year, d.month)[1]
    vence = d.replace(day=min(config["dia"], ultimo))
    return {**config, "vencimento": vence.isoformat(), "pago_em": "", "pago": None, "nota": ""}


def situacao(item, hoje):
    if item["pago_em"]:
        return "Paga"
    dias = (date.fromisoformat(item["vencimento"]) - hoje).days
    if dias < 0:
        return "Vencida"
    if dias == 0:
        return "Vence hoje"
    return "A vencer" if dias <= item["aviso"] else "Em aberto"


def _lista(doc, hoje, ref=None):
    """Sem mês específico, buscar pendências desde a primeira parcela, inclusive na virada do ano."""
    limite = ref or mes(hoje + timedelta(days=30))
    for chave, conta in doc.get("contas", {}).items():
        atual = ref or conta["inicio"]
        while atual <= limite and vigente(conta, atual):
            item = parcela(conta, atual)
            status = situacao(item, hoje)
            if ref or status in ("Vencida", "Vence hoje", "A vencer"):
                yield {**item, "id": chave, "ref": atual, "situacao": status}
            if atual == limite:
                break
            atual = mes_seguinte(atual)


def listar(doc, hoje, ref=None):
    return sorted(_lista(doc, hoje, ref), key=lambda x: (x["vencimento"], x["nome"].casefold()))


def totais(itens):
    abertas = [i for i in itens if not i["pago_em"]]
    return {
        "previsto": sum(i["previsto"] for i in itens),
        "aberto": sum(i["previsto"] for i in abertas),
        "atrasado": sum(i["previsto"] for i in abertas if i["situacao"] == "Vencida"),
        "pago": sum(i["pago"] or 0 for i in itens),
    }


def _registrar(conta, ref, acao, anterior, agora, usuario):
    conta["historico"].append(dict(quando=agora.isoformat(), por=usuario,
                                   ref=ref, acao=acao, anterior=anterior))


def _nome_disponivel(doc, chave, ref, nome):
    for outra, conta in doc.get("contas", {}).items():
        if outra == chave or (conta.get("fim") and conta["fim"] <= ref):
            continue
        inicio = max(ref, conta["inicio"])
        pontos = {inicio, *(r for r in conta["regras"] if r > inicio)}
        if any(regra_em(conta, p)["nome"].casefold() == nome.casefold() for p in pontos):
            raise ValueError("Já existe uma conta com esse nome. Use um nome que diferencie as duas.")


def cadastrar(base, ref, config, agora, usuario):
    _primeiro(ref)
    _nome_disponivel(base, None, ref, config["nome"])
    doc = deepcopy(base)
    conta = {"inicio": ref, "fim": "", "regras": {ref: config}, "meses": {}, "historico": []}
    _registrar(conta, ref, "Cadastro", None, agora, usuario)
    doc.setdefault("contas", {})[uuid4().hex] = conta
    return doc


def alterar_regra(base, chave, ref, config, agora, usuario):
    doc = deepcopy(base)
    conta = doc["contas"][chave]
    if not vigente(conta, ref):
        raise ValueError("Escolha um mês ativo da conta.")
    _nome_disponivel(base, chave, ref, config["nome"])
    anterior = regra_em(conta, ref)
    if config == anterior:
        raise ValueError("Nenhuma alteração no cadastro.")
    _registrar(conta, ref, "Alteração da recorrência", anterior, agora, usuario)
    conta["regras"][ref] = config
    return doc


def encerrar(base, chave, ref, agora, usuario):
    """Primeiro mês sem cobrança. Não oculta baixas nem ajustes já registrados."""
    doc = deepcopy(base)
    conta = doc["contas"][chave]
    if conta["fim"] or ref < conta["inicio"]:
        raise ValueError("Confira a data de encerramento.")
    if any(k >= ref for k in conta["meses"]):
        raise ValueError("Há parcelas ajustadas ou pagas nesse período. Escolha um mês posterior.")
    conta["fim"] = ref
    _registrar(conta, ref, "Encerramento", "", agora, usuario)
    return doc


def desfazer_encerramento(base, chave, agora, usuario):
    doc = deepcopy(base)
    conta = doc["contas"][chave]
    ref = conta["fim"]
    if not ref:
        raise ValueError("A conta está ativa.")
    _nome_disponivel(base, chave, ref, regra_em(conta, ref)["nome"])
    conta["fim"] = ""
    _registrar(conta, ref, "Encerramento desfeito", ref, agora, usuario)
    return doc


def atualizar_mes(base, chave, ref, agora, usuario, *, vencimento=None, valor=None,
                  nota="", pago_em=None, pago=None, reabrir=False):
    doc = deepcopy(base)
    conta = doc["contas"][chave]
    anterior = parcela(conta, ref)
    item = dict(anterior)
    if reabrir:
        if not item["pago_em"]:
            raise ValueError("Esta parcela não está paga.")
        item.update(pago_em="", pago=None)
        acao = "Baixa desfeita"
    else:
        if item["pago_em"]:
            raise ValueError("Para corrigir uma parcela paga, desfaça a baixa primeiro.")
        if not vencimento or mes(vencimento) != ref:
            raise ValueError("O vencimento deve ficar no mês selecionado.")
        item.update(vencimento=vencimento.isoformat(), previsto=centavos(valor), nota=nota.strip())
        acao = "Ajuste mensal"
        if pago_em is not None:
            if pago_em > agora.date():
                raise ValueError("A data de pagamento não pode ser futura.")
            if pago is None:
                raise ValueError("Informe o valor efetivamente pago.")
            item.update(pago_em=pago_em.isoformat(), pago=centavos(pago))
            acao = "Baixa"
        elif pago is not None:
            raise ValueError("Informe a data do pagamento.")
    if anterior == item:
        raise ValueError("Nenhuma alteração na parcela.")
    _registrar(conta, ref, acao, anterior, agora, usuario)
    # Ao desfazer uma baixa indevida, a parcela sem ajustes volta a seguir a regra.
    conta["meses"].pop(ref, None)
    if item != parcela(conta, ref):
        conta["meses"][ref] = item
    return doc
