"""HF143: regressao do agendamento conservador, sem acesso ao banco."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
import unittest

from backup.backup_schedule_service import backup_due, reservation_is_active, slot_id

TZ = ZoneInfo("America/Sao_Paulo")


class TestHF143(unittest.TestCase):
    def test_nao_repetir_slot_concluido(self):
        agora = datetime(2026, 12, 1, 22, 10, tzinfo=TZ)
        devido, slot = backup_due(agora, "22:00", "2026-12-01T22:01:00-03:00")
        self.assertFalse(devido)
        self.assertEqual(slot_id(slot), "2026-12-01T22:00-03:00")

    def test_antes_horario_slot_anterior(self):
        agora = datetime(2026, 12, 1, 21, 0, tzinfo=TZ)
        devido, slot = backup_due(agora, "22:00", "2026-11-30T22:10:00-03:00")
        self.assertFalse(devido)
        self.assertEqual(slot.day, 30)

    def test_atraso_apos_horario(self):
        agora = datetime(2026, 12, 1, 22, 5, tzinfo=TZ)
        devido, _ = backup_due(agora, "22:00", "2026-09-08T22:21:00-03:00")
        self.assertTrue(devido)

    def test_reserva_ativa_e_expirada(self):
        agora = datetime(2026, 12, 1, 22, 10, tzinfo=TZ)
        self.assertTrue(reservation_is_active((agora - timedelta(minutes=5)).isoformat(), agora))
        self.assertFalse(reservation_is_active((agora - timedelta(minutes=31)).isoformat(), agora))

    def test_app_chama_o_executor_e_nao_degrada_cas_online(self):
        # Inspecao estatica: nao importa app.py (import causaria execucao Streamlit).
        codigo = Path("app.py").read_text(encoding="utf-8")
        inicio = codigo.index("def _reservar_slot_backup_automatico(")
        fim = codigo.index("def executar_backup_automatico_se_necessario(", inicio)
        bloco = codigo[inicio:fim]
        self.assertIn("if online:", bloco)
        self.assertIn("if not callable(cas_func):", bloco)
        self.assertIn('return bool(ok)', bloco)
        self.assertNotIn("if online and callable(cas_func):", bloco)
        self.assertIn('executar_etapa_segura("Backup automático", executar_backup_automatico_se_necessario)', codigo)


if __name__ == "__main__":
    unittest.main()
