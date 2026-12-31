"""Validade comercial e navegação de ofertas em HTML estático, sem rede."""
from datetime import date, datetime, timezone
from html.parser import HTMLParser
import json
import re
import shutil
import subprocess
import unittest
from unittest.mock import patch

from site_alphafest.site_posts_service import _commercial_today, archive_pages, inject_home, published


def post(index, expiry="", status="publicado"):
    return {"id": str(index), "title": f"Arte {index}", "status": status,
            "image_data_uri": "data:image/png;base64,AA==", "expires_at": expiry,
            "created_at": "2026-11-25", "featured": False}


class _PostAttrs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cards = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "article" and "afposts-card" in values.get("class", "").split():
            self.cards.append({"expiry": values.get("data-afpost-expires", ""),
                               "hidden": "hidden" in values})


_EXPIRY_RUNNER = r'''
const vm=require('vm'),input=JSON.parse(require('fs').readFileSync(0,'utf8'));
let currentTime=input.now;
class ClockDate extends Date{constructor(...args){super(...(args.length?args:[currentTime]));}static now(){return new Date(currentTime).getTime();}}
function target(){return {listeners:{},addEventListener(name,fn){(this.listeners[name]??=[]).push(fn);},fire(name,event={}){for(const fn of this.listeners[name]||[])fn(event);}};}
const cards=input.cards.map(c=>({hidden:c.hidden,dataset:{afpostExpires:c.expiry},closest(){return c.expiry?this:null;}}));
const empty={hidden:true};
const scope={querySelectorAll:()=>cards,querySelector:()=>empty};
const document=target();document.querySelectorAll=()=>[scope];
const window=target(),timers=[];window.setInterval=fn=>{timers.push(fn);return timers.length;};
const international=input.failIntl?{DateTimeFormat(){throw new Error('Intl indisponível');}}:Intl;
vm.runInNewContext(input.script,{document,window,Date:ClockDate,Intl:international},{timeout:1000});
let prevented=0;
const state=()=>({hidden:cards.map(c=>c.hidden),empty:empty.hidden,prevented});
const states=[state()];
for(const action of input.actions){
  if(action.now)currentTime=action.now;
  if(action.event==='tick')timers.forEach(fn=>fn());
  if(action.event==='visibilitychange')document.fire('visibilitychange');
  if(action.event==='pageshow'||action.event==='focus')window.fire(action.event);
  if(action.event==='click'||action.event==='auxclick')document.fire(action.event,{
    target:cards[action.index||0],preventDefault(){prevented++;},stopImmediatePropagation(){}
  });
  states.push(state());
}
process.stdout.write(JSON.stringify(states));
'''


class SitePostsHF53Tests(unittest.TestCase):
    def generated(self, entries):
        with patch("site_alphafest.site_posts_service._commercial_today", return_value=date(2026, 11, 30)):
            home = inject_home('<html><head></head><body><footer class="footer"></footer></body></html>', entries, "11999991234")
            pages = archive_pages(entries, "11999991234")
        return home, pages

    def run_expiry(self, page, *, now="2026-12-01T02:59:59Z", actions=(), fail_intl=False):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node local necessário para testar o JavaScript publicado")
        attrs = _PostAttrs()
        attrs.feed(page)
        script = re.search(r'<script id="afposts-expiry-hf53">(.*?)</script>', page, re.S)[1]
        result = subprocess.run([node, "-e", _EXPIRY_RUNNER], input=json.dumps({
            "script": script, "cards": attrs.cards, "now": now,
            "actions": actions, "failIntl": fail_intl,
        }), text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_build_uses_sao_paulo_day_and_inclusive_expiry(self):
        before = datetime(2026, 12, 1, 2, 59, 59, tzinfo=timezone.utc)
        after = datetime(2026, 12, 1, 3, 0, 0, tzinfo=timezone.utc)
        self.assertEqual(_commercial_today(before), date(2026, 11, 30))
        self.assertEqual(_commercial_today(after), date(2026, 12, 1))
        entries = [post(1, "2026-11-30"), post(2), post(3, "2026-02-31"), post(4, status="rascunho")]
        self.assertEqual({p["id"] for p in published(entries, date(2026, 11, 30))}, {"1", "2"})
        self.assertEqual({p["id"] for p in published(entries, date(2026, 12, 1))}, {"2"})

    def test_previous_and_next_cover_all_four_static_pages(self):
        _, pages = self.generated([post(i) for i in range(73)])
        self.assertEqual(len(pages), 4)
        self.assertNotIn("← Anterior", pages["novidades/index.html"])
        for page in (2, 3, 4):
            expected = "/novidades/" if page == 2 else f"/novidades/pagina-{page-1}/"
            html = pages[f"novidades/pagina-{page}/index.html"]
            self.assertIn(f'href="{expected}">← Anterior', html)
            if page < 4:
                self.assertIn(f'href="/novidades/pagina-{page+1}/">Próxima', html)
        self.assertNotIn("Próxima →", pages["novidades/pagina-4/index.html"])

    def test_home_and_archive_hide_expired_cards_after_midnight(self):
        home, pages = self.generated([post(1, "2026-11-30"), post(2)])
        for page in (home, pages["novidades/index.html"]):
            with self.subTest(home=page is home):
                attrs = _PostAttrs()
                attrs.feed(page)
                dated = next(i for i, card in enumerate(attrs.cards) if card["expiry"])
                permanent = next(i for i, card in enumerate(attrs.cards) if not card["expiry"])
                self.assertTrue(attrs.cards[dated]["hidden"])
                states = self.run_expiry(page, actions=[{"now": "2026-12-01T03:00:00Z", "event": "tick"}])
                self.assertFalse(states[0]["hidden"][dated])
                self.assertTrue(states[1]["hidden"][dated])
                self.assertFalse(states[1]["hidden"][permanent])
                self.assertTrue(states[1]["empty"])

    def test_expired_click_is_blocked_even_before_periodic_refresh(self):
        home, _ = self.generated([post(1, "2026-11-30")])
        for event in ("click", "auxclick"):
            with self.subTest(event=event):
                states = self.run_expiry(home, actions=[{"now": "2026-12-01T03:00:00Z", "event": event}])
                self.assertEqual(states[-1]["prevented"], 1)
                self.assertEqual(states[-1]["hidden"], [True])
                self.assertFalse(states[-1]["empty"])

    def test_returning_to_a_stale_page_refreshes_validity(self):
        home, pages = self.generated([post(1, "2026-11-30")])
        for event in ("pageshow", "focus", "visibilitychange"):
            with self.subTest(event=event):
                states = self.run_expiry(pages["novidades/index.html"], actions=[{"now": "2026-12-01T03:00:00Z", "event": event}])
                self.assertEqual(states[-1]["hidden"], [True])
                self.assertFalse(states[-1]["empty"])

    def test_date_limited_offers_stay_hidden_if_timezone_cannot_be_checked(self):
        home, _ = self.generated([post(1, "2026-11-30"), post(2)])
        state = self.run_expiry(home, fail_intl=True)[0]
        self.assertEqual(sorted(state["hidden"]), [False, True])
        self.assertTrue(state["empty"])

    def test_expiry_injection_is_idempotent_and_preserves_no_draft_rule(self):
        home, pages = self.generated([post(1), post(2, status="rascunho")])
        self.assertEqual(inject_home(home, [post(1)]), home)
        self.assertEqual(home.count('id="afposts-expiry-hf53"'), 1)
        self.assertNotIn("Arte 2", home)
        self.assertNotIn("Arte 2", pages["novidades/index.html"])


if __name__ == "__main__":
    unittest.main()


class GravacaoPostsTimeoutTest(unittest.TestCase):
    """ReadTimeout ao salvar artes: timeout proporcional + confirmação idempotente."""

    def setUp(self):
        import cloud_db
        cloud_db._clear_document_cache()
        self.addCleanup(cloud_db._clear_document_cache)

    def _posts_grandes(self, n=12):
        return [{"id": str(i), "title": f"Arte {i}", "status": "publicado",
                 "image_data_uri": "data:image/jpeg;base64," + "A" * 420_000}
                for i in range(n)]

    def test_timeout_cresce_com_documento_e_tem_teto(self):
        import cloud_db
        self.assertEqual(cloud_db._timeout_para_documento([{"id": "1"}]), cloud_db.TIMEOUT)
        grande = cloud_db._timeout_para_documento(self._posts_grandes())
        self.assertGreater(grande, 30)
        self.assertLessEqual(cloud_db._timeout_para_documento(self._posts_grandes(200)), 60)

    def test_cas_usa_timeout_maior_para_documento_com_artes(self):
        import cloud_db
        from unittest.mock import Mock
        posts = self._posts_grandes()
        leitura = Mock()
        leitura.json.return_value = [{"value": [], "updated_at": "2026-12-30T00:00:00+00:00"}]
        resposta = Mock()
        resposta.json.return_value = [{"key": "site_posts_comerciais_db"}]
        with patch.object(cloud_db, "_config", return_value=("https://local.invalid", "teste")), \
             patch.object(cloud_db, "_SESSION") as session:
            session.get.return_value = leitura
            session.patch.return_value = resposta
            ok, motivo = cloud_db.save_document_cas(
                "site_posts_comerciais_db", [], posts, None)
        self.assertTrue(ok, motivo)
        self.assertGreater(session.get.call_args.kwargs["timeout"], cloud_db.TIMEOUT)
        self.assertGreater(session.patch.call_args.kwargs["timeout"], cloud_db.TIMEOUT)

    def test_timeout_apos_gravar_no_servidor_confirma_sem_conflito(self):
        import cloud_db
        import requests
        from unittest.mock import Mock
        posts = self._posts_grandes(2)
        leitura_antes = Mock()
        leitura_antes.json.return_value = [{"value": [], "updated_at": "t0"}]
        # Retry: primeiro a validação mínima de versão (mudou: t0 -> t1),
        # depois a leitura completa que confirma a gravação idempotente.
        versao_depois = Mock()
        versao_depois.json.return_value = [{"updated_at": "t1"}]
        leitura_depois = Mock()
        # O PATCH entrou no servidor, mas a resposta deu ReadTimeout aqui.
        leitura_depois.json.return_value = [{"value": posts, "updated_at": "t1"}]
        with patch.object(cloud_db, "_config", return_value=("https://local.invalid", "teste")), \
             patch.object(cloud_db, "_SESSION") as session, \
             patch.object(cloud_db.time, "sleep"):
            session.get.side_effect = [leitura_antes, versao_depois, leitura_depois]
            session.patch.side_effect = requests.ReadTimeout()
            ok, motivo = cloud_db.save_document_cas(
                "site_posts_comerciais_db", [], posts, None)
        self.assertTrue(ok, motivo)

    def test_conflito_real_continua_recusado(self):
        import cloud_db
        from unittest.mock import Mock
        leitura = Mock()
        leitura.json.return_value = [{"value": [{"id": "outra"}], "updated_at": "t1"}]
        with patch.object(cloud_db, "_config", return_value=("https://local.invalid", "teste")), \
             patch.object(cloud_db, "_SESSION") as session:
            session.get.return_value = leitura
            ok, motivo = cloud_db.save_document_cas(
                "site_posts_comerciais_db", [], [{"id": "minha"}], None)
        self.assertFalse(ok)
        self.assertIn("conflito", motivo)
        session.patch.assert_not_called()


class EgressCacheTest(unittest.TestCase):
    """Cache validado por updated_at: documento inteiro só desce se mudou."""

    def setUp(self):
        import cloud_db
        self.cloud_db = cloud_db
        cloud_db._clear_document_cache()
        self.addCleanup(cloud_db._clear_document_cache)
        p = patch.object(cloud_db, "_config", return_value=("https://local.invalid", "teste"))
        p.start()
        self.addCleanup(p.stop)

    def _resposta(self, rows):
        from unittest.mock import Mock
        resp = Mock()
        resp.json.return_value = rows
        return resp

    def test_load_document_reusa_cache_com_consulta_minima(self):
        cloud_db = self.cloud_db
        doc = [{"id": "1", "image_data_uri": "data:image/jpeg;base64," + "A" * 100_000}]
        with patch.object(cloud_db, "_SESSION") as session:
            session.get.side_effect = [
                self._resposta([{"value": doc, "updated_at": "2026-12-31T10:00:00+00:00"}]),
                self._resposta([{"updated_at": "2026-12-31T10:00:00+00:00"}]),
                self._resposta([{"updated_at": "2026-12-31T10:00:00+00:00"}]),
            ]
            primeiro = cloud_db.load_document("site_posts_comerciais_db", "x.json", [])
            primeiro.append({"id": "mutacao-local"})  # não pode envenenar o cache
            segundo = cloud_db.load_document("site_posts_comerciais_db", "x.json", [])
            terceiro = cloud_db.load_document("site_posts_comerciais_db", "x.json", [])
        self.assertEqual(segundo, doc)
        self.assertEqual(terceiro, doc)
        selects = [c.kwargs["params"]["select"] for c in session.get.call_args_list]
        self.assertEqual(selects, ["value,updated_at", "updated_at", "updated_at"])

    def test_load_document_baixa_de_novo_quando_versao_muda(self):
        cloud_db = self.cloud_db
        with patch.object(cloud_db, "_SESSION") as session:
            session.get.side_effect = [
                self._resposta([{"value": [{"id": "1"}], "updated_at": "t1"}]),
                self._resposta([{"updated_at": "t2"}]),
                self._resposta([{"value": [{"id": "2"}], "updated_at": "t2"}]),
            ]
            self.assertEqual(cloud_db.load_document("doc", "x.json", []), [{"id": "1"}])
            # Outra sessão gravou: a leitura seguinte enxerga a versão nova.
            self.assertEqual(cloud_db.load_document("doc", "x.json", []), [{"id": "2"}])

    def test_lote_so_baixa_documento_alterado(self):
        cloud_db = self.cloud_db
        consultas = []

        def fake_get(url, params=None, headers=None, timeout=None):
            consultas.append(params["select"] + "|" + params["key"])
            if params["select"] == "key,updated_at":
                return self._resposta([
                    {"key": "clientes_db", "updated_at": "t1"},
                    {"key": "catalogo_db", "updated_at": "t2"},
                ])
            if "catalogo_db" in params["key"] and "clientes_db" not in params["key"]:
                return self._resposta([
                    {"key": "catalogo_db", "value": [{"id": "novo"}], "updated_at": "t2"}])
            return self._resposta([
                {"key": "clientes_db", "value": [{"id": "c1"}], "updated_at": "t1"},
                {"key": "catalogo_db", "value": [{"id": "velho"}], "updated_at": "t1"},
            ])

        keys = ("clientes_db", "catalogo_db")
        primeiro = cloud_db._read_batch(fake_get, "https://local.invalid", {}, keys)
        segundo = cloud_db._read_batch(fake_get, "https://local.invalid", {}, keys)
        self.assertEqual(primeiro["catalogo_db"], [{"id": "velho"}])
        self.assertEqual(segundo, {"clientes_db": [{"id": "c1"}],
                                   "catalogo_db": [{"id": "novo"}]})
        # 1 lote completo + 1 validação mínima + só o alterado inteiro.
        self.assertEqual(len(consultas), 3)
        self.assertTrue(consultas[1].startswith("key,updated_at"))
        self.assertEqual(consultas[2], "key,value,updated_at|in.(catalogo_db)")

    def test_save_document_sem_mudanca_nao_grava(self):
        cloud_db = self.cloud_db
        with patch.object(cloud_db, "_SESSION") as session, \
             patch.object(cloud_db, "_write_local"):
            session.get.side_effect = [
                self._resposta([{"value": {"a": 1}, "updated_at": "t1"}])]
            cloud_db.load_document("doc", "x.json", {})
            self.assertTrue(cloud_db.save_document("doc", {"a": 1}, "x.json"))
            session.post.assert_not_called()
            self.assertTrue(cloud_db.save_document("doc", {"a": 2}, "x.json"))
            session.post.assert_called_once()

    def test_cas_com_cache_confere_so_updated_at(self):
        cloud_db = self.cloud_db
        posts = self._posts_grandes() if hasattr(self, "_posts_grandes") else [
            {"id": str(i), "image_data_uri": "data:image/jpeg;base64," + "A" * 420_000}
            for i in range(3)]
        with patch.object(cloud_db, "_SESSION") as session:
            session.get.side_effect = [
                self._resposta([{"value": [], "updated_at": "t1"}]),   # load inicial
                self._resposta([{"updated_at": "t1"}]),                # CAS: só versão
            ]
            session.patch.return_value = self._resposta([{"key": "site_posts_comerciais_db"}])
            esperado = cloud_db.load_document("site_posts_comerciais_db", "x.json", [])
            ok, motivo = cloud_db.save_document_cas(
                "site_posts_comerciais_db", esperado, posts, None)
        self.assertTrue(ok, motivo)
        selects = [c.kwargs["params"]["select"] for c in session.get.call_args_list]
        self.assertEqual(selects, ["value,updated_at", "updated_at"])
        # PATCH continua condicional ao updated_at conferido.
        self.assertEqual(session.patch.call_args.kwargs["params"]["updated_at"], "eq.t1")

    def test_imagem_privada_nao_baixa_duas_vezes(self):
        cloud_db = self.cloud_db
        with patch.object(cloud_db, "_SESSION") as session:
            resp = self._resposta([])
            resp.content = b"foto-bytes"
            session.get.return_value = resp
            self.assertEqual(cloud_db.read_private_gallery_image("trabalhos/a.webp"),
                             b"foto-bytes")
            self.assertEqual(cloud_db.read_private_gallery_image("trabalhos/a.webp"),
                             b"foto-bytes")
            session.get.assert_called_once()
