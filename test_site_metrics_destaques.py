"""Contagem por chamada com eventos fictícios. Não acessa o Supabase."""
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import site_alphafest.site_metrics_service as metrics


class HomeHighlightsTest(unittest.TestCase):
    now = datetime(2026, 12, 29, 3, 10, tzinfo=timezone.utc)

    def event(self, code="criae", browser="navegador-1", **values):
        return dict({"event_type": "home_highlight_click", "event_context": code,
                     "page_path": "/", "created_at": self.now.isoformat(), "client_id": browser}, **values)

    def summary(self, rows):
        with patch.object(metrics, "_dashboard_rows", return_value=rows):
            return metrics.dashboard_summary(self.now)

    def test_repeated_visitor_separate_calls_and_missing_id(self):
        rows = [self.event(), self.event(), self.event(browser="navegador-2"), self.event(browser=""),
                self.event("estudio-3d"), self.event("arquivos-digitais", page_path="/dicas/"),
                self.event("other"), self.event(created_at="inválido")]
        original = self.summary([])
        current = self.summary(rows)
        self.assertIn("home_highlight_click", metrics.DASHBOARD_EVENT_TYPES)
        for period in current["periods"]:
            original["periods"][period].pop("home_highlights")
            result = current["periods"][period].pop("home_highlights")
            self.assertEqual([(r["label"], r["visitors"], r["clicks"], r["unidentified"]) for r in result],
                             [("CRIAÊ", 2, 4, 1), ("Estúdio 3D", 1, 1, 0), ("Arquivos Digitais", 0, 0, 0)])
        self.assertEqual(current, original)

    def test_sao_paulo_midnight_and_rolling_windows(self):
        rows = [self.event("arquivos-digitais", created_at=(self.now - delta).isoformat())
                for delta in (timedelta(minutes=-1), timedelta(minutes=10), timedelta(minutes=11),
                              timedelta(days=7), timedelta(days=30), timedelta(days=31))]
        rows.append(self.event("arquivos-digitais", event_type="page_view"))
        summary = self.summary(rows)
        for period, count in [("today", 1), ("7d", 3), ("30d", 4)]:
            item = summary["periods"][period]["home_highlights"][2]
            self.assertEqual((item["visitors"], item["clicks"]), (1, count))
        self.assertEqual(summary["pageviews_today"], 1)
