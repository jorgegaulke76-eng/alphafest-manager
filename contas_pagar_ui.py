"""Interface financeira do Manager. O controle é manual, sem transações bancárias."""
from __future__ import annotations

import csv
import hmac
import io
from datetime import date, datetime

import streamlit as st

import contas_pagar_service as svc


def _data(iso):
    return date.fromisoformat(iso).strftime("%d/%m/%Y") if iso else ""


def _mes(ref):
    return f"{ref[5:]}/{ref[:4]}"


def limpar_consulta():
    st.session_state.pop("_cp_base", None)


def bloquear():
    limpar_consulta()
    st.session_state.pop("_cp_liberado", None)
    for key in ("_cp_sucesso", "_cp_ir", "_cp_escolha"):
        st.session_state.pop(key, None)


def _liberado():
    try:
        senha = str(st.secrets.get("DAS_MEI_ACCESS_CODE", "") or "")
    except (FileNotFoundError, KeyError):
        senha = ""
    if len(senha) < 10:
        bloquear()
        st.warning("O código financeiro do Controle DAS-MEI ainda não está configurado.")
        return False
    if st.session_state.get("_cp_liberado"):
        return True
    with st.form("cp_login", clear_on_submit=True):
        codigo = st.text_input("Código de acesso do Controle DAS-MEI", type="password")
        if st.form_submit_button("Desbloquear Contas a pagar", type="primary"):
            if hmac.compare_digest(codigo.encode(), senha.encode()):
                st.session_state["_cp_liberado"] = True
                st.rerun()
            st.error("Código de acesso inválido.")
    return False


def _ler():
    import cloud_db
    if cloud_db.credential_mode() != "service":
        raise RuntimeError("Conexão financeira indisponível.")
    doc = cloud_db.load_document_confirmed(svc.DOC_KEY, {})
    if doc != {} and (not isinstance(doc, dict) or not isinstance(doc.get("contas"), dict)):
        raise ValueError("Cadastro não reconhecido.")
    return doc


def _salvar(base, novo, mensagem, ref=None):
    import cloud_db
    if not st.session_state.get("_cp_liberado") or cloud_db.credential_mode() != "service":
        st.error("A gravação exige acesso financeiro e conexão com o banco.")
        return
    ok, motivo = cloud_db.save_document_cas(svc.DOC_KEY, base, novo, None)
    if not ok:
        if "conflito" in motivo:
            st.error("A lista mudou em outra sessão. Clique em Atualizar e confira os dados antes de salvar.")
        else:
            st.error("O banco não confirmou a gravação. Atualize e confira antes de tentar novamente.")
        return
    st.session_state["_cp_base"] = novo
    st.session_state["_cp_versao"] += 1
    st.session_state["_cp_sucesso"] = mensagem
    if ref:
        st.session_state["_cp_ir"] = ref
        adicionadas = novo["contas"].keys() - base.get("contas", {}).keys()
        if adicionadas:
            st.session_state["_cp_escolha"] = adicionadas.pop()
    st.rerun()


def _resumo(alertas):
    textos = []
    for status, singular, plural in (
        ("Vencida", "vencida", "vencidas"),
        ("Vence hoje", "vence hoje", "vencem hoje"),
        ("A vencer", "a vencer", "a vencer"),
    ):
        n = sum(r["situacao"] == status for r in alertas)
        if n:
            textos.append(f"{n} {singular if n == 1 else plural}")
    return " · ".join(textos)


def lembrete_central(hoje):
    """Antes de desbloquear, mostrar somente contagens e datas."""
    try:
        alertas = svc.listar(_ler(), hoje)
    except Exception:
        st.caption("Lembretes de Contas a pagar indisponíveis. Confira a conexão no módulo.")
        return
    if alertas:
        st.warning(f"📆 **Contas a pagar** · {_resumo(alertas)} · "
                   f"Primeiro vencimento em {_data(alertas[0]['vencimento'])}.")


def _campos(prefixo, hoje, config=None):
    atual = config or {}
    nome = st.text_input("Nome da conta", atual.get("nome", ""), max_chars=80,
                         placeholder="Ex. Aluguel da loja", key=prefixo + "_nome")
    a, b = st.columns(2)
    categoria = a.selectbox("Categoria", svc.CATEGORIAS,
                            index=svc.CATEGORIAS.index(atual.get("categoria", "Outras")),
                            key=prefixo + "_categoria")
    valor = b.number_input("Valor previsto (R$)", min_value=0.0, value=atual.get("previsto", 0) / 100,
                           step=0.01, format="%.2f", key=prefixo + "_valor")
    a, b = st.columns(2)
    if config:
        dia = a.number_input("Dia do vencimento", 1, 31, config["dia"], key=prefixo + "_dia")
    else:
        dia = a.date_input("Primeiro vencimento", value=hoje,
                           format="DD/MM/YYYY", key=prefixo + "_inicio")
    aviso = b.number_input("Avisar com quantos dias de antecedência?", 0, 30, atual.get("aviso", 10),
                           key=prefixo + "_aviso")
    st.caption("Repete todo mês, inclusive em fins de semana. Se o dia não existir, vence no último dia do mês. "
               "Para ajustar um boleto específico, edite apenas a parcela.")
    nota = st.text_input("Observação da conta (opcional)", atual.get("observacao", ""),
                         max_chars=260, key=prefixo + "_obs")
    return nome, categoria, valor, dia, aviso, nota


def _nova(doc, agora, usuario, versao):
    with st.expander("➕ Cadastrar conta fixa", expanded=not doc.get("contas")):
        with st.form(f"cp_nova_{versao}"):
            nome, cat, valor, data, aviso, nota = _campos(f"cp_nova_{versao}", agora.date())
            if st.form_submit_button("Cadastrar conta mensal", type="primary"):
                if not data:
                    st.error("Informe o primeiro vencimento.")
                    return
                try:
                    config = svc.regra(nome, cat, valor, data.day, aviso, nota)
                    ref = svc.mes(data)
                    novo = svc.cadastrar(doc, ref, config, agora, usuario)
                except ValueError as exc:
                    st.error(str(exc))
                    return
                _salvar(doc, novo, f"Conta cadastrada a partir de {_mes(ref)}.", ref)


def _tabela(itens):
    return [{"Vencimento": _data(i["vencimento"]), "Conta": i["nome"], "Situação": i["situacao"],
             "Previsto": svc.reais(i["previsto"]), "Pago": svc.reais(i["pago"]) if i["pago"] else "",
             "Data da baixa": _data(i["pago_em"]), "Categoria": i["categoria"]} for i in itens]


def _csv(linhas):
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(linhas[0].keys())
    for linha in linhas:
        writer.writerow(["'" + x if x.lstrip().startswith(("=", "+", "-", "@")) else x
                         for x in linha.values()])
    return buf.getvalue().encode("utf-8-sig")


def _editar_parcela(doc, item, agora, usuario, prefixo):
    ref, chave = item["ref"], item["id"]
    if item["observacao"]:
        st.text(item["observacao"])
    if item["pago_em"]:
        st.success(f"Baixa de {svc.reais(item['pago'])} em {_data(item['pago_em'])}.")
        if item["nota"]:
            st.text(item["nota"])
        with st.expander("Desfazer baixa"):
            confirmar = st.checkbox("Reabrir somente esta parcela e manter a baixa no histórico.",
                                    key=prefixo + "_confirmar")
            if st.button("Desfazer baixa", key=prefixo + "_desfazer", disabled=not confirmar):
                novo = svc.atualizar_mes(doc, chave, ref, agora, usuario, reabrir=True)
                _salvar(doc, novo, "Baixa desfeita. A parcela está em aberto.")
        return
    opcao = st.radio("Ação", ["Registrar pagamento", "Ajustar só este mês"], horizontal=True,
                     key=prefixo + "_modo")
    baixar = opcao == "Registrar pagamento"
    with st.form(prefixo + "_parcela"):
        a, b = st.columns(2)
        venc = a.date_input("Vencimento da parcela", date.fromisoformat(item["vencimento"]),
                            format="DD/MM/YYYY", key=prefixo + "_venc")
        previsto = b.number_input("Valor deste mês (R$)", 0.0, value=item["previsto"] / 100,
                                  step=0.01, format="%.2f", key=prefixo + "_prev")
        pago_em = pago = None
        if baixar:
            a, b = st.columns(2)
            pago_em = a.date_input("Data do pagamento", agora.date(), max_value=agora.date(),
                                   format="DD/MM/YYYY", key=prefixo + "_data")
            pago = b.number_input("Valor pago (R$)", 0.0, value=item["previsto"] / 100, step=0.01,
                                  format="%.2f", key=prefixo + "_pago")
        nota = st.text_input("Observação desta parcela", item["nota"], max_chars=300, key=prefixo + "_nota")
        if baixar:
            confirmar = st.checkbox(f"Confirmo o pagamento da parcela com vencimento em {_mes(ref)}.",
                                    key=prefixo + "_confirmar")
        if st.form_submit_button("Registrar baixa" if baixar else "Salvar ajuste mensal", type="primary"):
            if baixar and (not confirmar or not pago_em):
                st.error("Confira a data e confirme o pagamento para registrar a baixa.")
                return
            try:
                novo = svc.atualizar_mes(doc, chave, ref, agora, usuario, vencimento=venc, valor=previsto,
                                         nota=nota, pago_em=pago_em, pago=pago)
            except ValueError as exc:
                st.error(str(exc))
                return
            _salvar(doc, novo, "Pagamento registrado." if baixar else "Somente esta parcela foi ajustada.")


def _editar_conta(doc, item, agora, usuario, prefixo):
    ref, chave = item["ref"], item["id"]
    conta = doc["contas"][chave]
    with st.expander("Editar conta fixa e próximos vencimentos"):
        st.caption(f"Vale a partir de {_mes(ref)} até a próxima alteração programada. "
                   "Preserva os meses anteriores, as baixas e os ajustes individuais.")
        with st.form(prefixo + "_regra"):
            campos = _campos(prefixo + "_fixa", agora.date(), svc.regra_em(conta, ref))
            if st.form_submit_button("Salvar recorrência"):
                try:
                    novo = svc.alterar_regra(doc, chave, ref, svc.regra(*campos), agora, usuario)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    _salvar(doc, novo, "Recorrência atualizada.")
        if conta["fim"]:
            st.info(f"Encerramento programado para {_mes(conta['fim'])}.")
        else:
            st.markdown("**Encerrar recorrência**")
            st.caption("Os meses anteriores continuam no controle. Isso não cancela contratos ou débitos no banco.")
            escolha = st.selectbox("Primeiro mês sem cobrança", [ref, svc.mes_seguinte(ref)],
                                   index=1, format_func=_mes, key=prefixo + "_fim")
            confirmar = st.checkbox("Confirmar encerramento", key=prefixo + "_encerrar")
            if st.button("Encerrar conta fixa", key=prefixo + "_fim_btn", disabled=not confirmar):
                try:
                    novo = svc.encerrar(doc, chave, escolha, agora, usuario)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    _salvar(doc, novo, f"Recorrência encerrada a partir de {_mes(escolha)}.")
    with st.expander("Histórico da conta"):
        for ev in reversed(conta["historico"]):
            anterior = ev["anterior"]
            info = ""
            if isinstance(anterior, dict) and anterior.get("pago"):
                info = f" · baixa anterior de {svc.reais(anterior['pago'])} em {_data(anterior['pago_em'])}"
            quando = datetime.fromisoformat(ev["quando"]).strftime("%d/%m/%Y %H:%M")
            st.text(f"{quando} · {ev['por']} · {_mes(ev['ref'])} · {ev['acao']}{info}")


def _encerradas(doc, agora, usuario):
    contas = {k: v for k, v in doc["contas"].items() if v["fim"]}
    if not contas:
        return
    with st.expander("Recorrências encerradas ou com encerramento programado"):
        for chave, conta in contas.items():
            fim = conta["fim"]
            nome = svc.regra_em(conta, fim)["nome"]
            st.text(f"{nome} · sem cobranças a partir de {_mes(fim)}")
            if st.button(f"Desfazer encerramento de {nome}", key="cp_reativar_" + chave):
                try:
                    novo = svc.desfazer_encerramento(doc, chave, agora, usuario)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    _salvar(doc, novo, "Encerramento desfeito. Parcelas restabelecidas.", fim)


def _ir_para_alerta(key):
    escolhido = st.session_state[key]
    if escolhido:
        st.session_state["_cp_ir"] = escolhido["ref"]
        st.session_state["_cp_escolha"] = escolhido["id"]
        st.session_state[key] = None


def render(agora, usuario):
    st.subheader("📆 Contas a pagar")
    st.caption("Cadastre uma vez e acompanhe cada vencimento. As baixas são manuais e não movimentam o banco.")
    if usuario.strip().casefold() != "jorge":
        bloquear()
        st.error("Acesso restrito ao responsável financeiro.")
        return
    if not _liberado():
        return
    hoje = agora.date()
    a, b = st.columns(2)
    if b.button("🔒 Bloquear contas", key="cp_lock", width="stretch"):
        bloquear()
        st.rerun()
    if a.button("Atualizar", key="cp_refresh", width="stretch"):
        limpar_consulta()
    if "_cp_base" not in st.session_state:
        try:
            st.session_state["_cp_base"] = _ler()
        except Exception:
            st.error("Não foi possível consultar o banco. Verifique a conexão e clique em Atualizar.")
            return
        st.session_state["_cp_versao"] = st.session_state.get("_cp_versao", 0) + 1
    doc = st.session_state["_cp_base"]
    versao = st.session_state["_cp_versao"]
    if mensagem := st.session_state.pop("_cp_sucesso", ""):
        st.success(mensagem)
    alertas = svc.listar(doc, hoje)
    if alertas:
        st.warning("🔔 " + _resumo(alertas))
        with st.expander("Consultar lembretes de todos os meses", expanded=True):
            linhas = [{k: v for k, v in linha.items() if k in ("Vencimento", "Conta", "Situação", "Previsto")}
                      for linha in _tabela(alertas)]
            st.dataframe(linhas, hide_index=True, width="stretch", height=min(246, 38 + 35 * len(alertas)))
            chave_alerta = f"cp_alerta_{versao}"
            st.selectbox("Ir para uma pendência", alertas, index=None, placeholder="Selecione a conta",
                         format_func=lambda i: f"{_data(i['vencimento'])} · {i['nome']}",
                         key=chave_alerta, on_change=_ir_para_alerta, args=(chave_alerta,))
    elif doc.get("contas"):
        st.caption("Nenhuma conta em atraso ou no prazo de lembrete.")
    _nova(doc, agora, usuario, versao)
    if not doc.get("contas"):
        return

    destino = st.session_state.pop("_cp_ir", None)
    if destino:
        st.session_state["cp_ano"] = int(destino[:4])
        st.session_state["cp_mes"] = int(destino[5:])
    st.session_state.setdefault("cp_mes", hoje.month)
    st.session_state.setdefault("cp_ano", hoje.year)
    anos = [hoje.year, *(int(v["inicio"][:4]) for v in doc["contas"].values())]
    meses = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto",
             "Setembro", "Outubro", "Novembro", "Dezembro"]
    a, b = st.columns([2, 1])
    m = a.selectbox("Mês do vencimento", range(1, 13),
                    format_func=lambda i: meses[i-1], key="cp_mes")
    ano = b.selectbox("Ano", range(min(anos), max(anos) + 6), key="cp_ano")
    ref = f"{ano:04d}-{m:02d}"
    itens = svc.listar(doc, hoje, ref)
    if itens:
        resumo = svc.totais(itens)
        indicadores = [("Previsto", "previsto"), ("Em aberto", "aberto"),
                       ("Em atraso", "atrasado"), ("Pago", "pago")]
        for col, (nome, campo) in zip(st.columns(4), indicadores):
            col.metric(nome, svc.reais(resumo[campo]))
        st.caption("Em aberto inclui as vencidas. O total pago considera o valor efetivo de cada parcela desse mês.")
        linhas = _tabela(itens)
        st.dataframe(linhas, hide_index=True, width="stretch")
        st.download_button("Baixar controle do mês (CSV)", _csv(linhas), f"contas-a-pagar-{ref}.csv", "text/csv")
        por_id = {i["id"]: i for i in itens}
        key = "cp_selecao_" + ref
        escolha = st.session_state.pop("_cp_escolha", None)
        if escolha in por_id:
            st.session_state[key] = escolha
        def rotulo(chave):
            i = por_id[chave]
            return f"{_data(i['vencimento'])} · {i['nome']} · {i['situacao']}"
        chave = st.selectbox("Conta para consultar ou atualizar", list(por_id), format_func=rotulo, key=key)
        prefixo = f"cp_{versao}_{ref}_{chave}"
        _editar_parcela(doc, por_id[chave], agora, usuario, prefixo)
        _editar_conta(doc, por_id[chave], agora, usuario, prefixo)
    else:
        st.info("Nenhuma conta cadastrada para este mês.")
    _encerradas(doc, agora, usuario)
