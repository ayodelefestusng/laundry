from datetime import timedelta
from importlib import import_module

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from myapp.models import (
    Feeder,
    InjectionStation,
    PowerStatus,
    State,
    Terminal,
    TerminalHeartbeat,
    TerminalTelemetry,
    Town,
)


class PowerTrackerModelsAndMigrationTests(TestCase):
    def setUp(self):
        self.state, _ = State.objects.get_or_create(name="Lagos")
        self.town, _ = Town.objects.get_or_create(name="Ikorodu", state=self.state)
        self.station, _ = InjectionStation.objects.get_or_create(name="Sabo", defaults={"town": self.town})
        self.feeder_erunwen = Feeder.objects.create(name="Erunwen", station=self.station)
        self.feeder_igbogbo = Feeder.objects.create(name="Igbogbo", station=self.station)

    def test_terminal_autogenerates_unique_tid_and_auth_code(self):
        t1 = Terminal.objects.create(name="Term 1", town=self.town, feeder=self.feeder_erunwen)
        t2 = Terminal.objects.create(name="Term 2", town=self.town, feeder=self.feeder_erunwen)
        self.assertTrue(t1.tid)
        self.assertTrue(t2.tid)
        self.assertNotEqual(t1.tid, t2.tid)
        self.assertTrue(len(t1.auth_code) >= 12)
        self.assertEqual(t1.firmware_version, "arduino v1")

        old_code = t1.auth_code
        new_code = t1.rotate_auth_code()
        self.assertNotEqual(old_code, new_code)

    def test_feeder_primary_and_secondary_rules(self):
        t_primary = Terminal.objects.create(tid="0001", name="Primary", feeder=self.feeder_erunwen, auth_code="E98R")
        t_secondary = Terminal.objects.create(tid="0004", name="Secondary", feeder=self.feeder_erunwen)
        self.feeder_erunwen.primary_tid = t_primary
        self.feeder_erunwen.save()

        self.assertTrue(t_primary.is_primary)
        self.assertEqual(t_primary.priority_label, "PRIMARY")
        self.assertFalse(t_secondary.is_primary)
        self.assertEqual(t_secondary.priority_label, "SECONDARY")

        # Cannot assign terminal from another feeder as primary_tid
        self.feeder_igbogbo.primary_tid = t_secondary
        with self.assertRaises(ValidationError):
            self.feeder_igbogbo.full_clean()

        # Cannot reassign primary terminal to another feeder while it is primary_tid
        t_primary.feeder = self.feeder_igbogbo
        with self.assertRaises(ValidationError):
            t_primary.full_clean()

    def test_connectivity_status_distinguishes_online_offline_never_reported(self):
        t = Terminal.objects.create(name="Conn Term", feeder=self.feeder_erunwen)
        self.assertEqual(t.connectivity_status(), "Never reported")

        t.last_seen = timezone.now() - timedelta(minutes=10)
        t.save(update_fields=["last_seen"])
        self.assertEqual(t.connectivity_status(offline_threshold_minutes=45), "Online")

        t.last_seen = timezone.now() - timedelta(minutes=60)
        t.save(update_fields=["last_seen"])
        self.assertEqual(t.connectivity_status(offline_threshold_minutes=45), "Offline")

    def test_seed_migration_is_idempotent_and_preserves_power_history(self):
        Feeder.objects.create(name="Ayangburen")
        ps = PowerStatus.objects.create(feeder=self.feeder_erunwen, status="ON", timestamp=1796490000, peak_a0=200)

        mig = import_module("myapp.migrations.0053_seed_sabo_station_and_initial_terminals")
        from django.apps import apps
        mig.seed_station_and_terminals(apps, None)
        # Run a second time to confirm idempotency
        mig.seed_station_and_terminals(apps, None)

        self.assertEqual(Terminal.objects.filter(tid="0001").count(), 1)
        self.assertEqual(Terminal.objects.filter(tid="0002").count(), 1)
        self.assertEqual(Terminal.objects.filter(tid="0003").count(), 1)

        self.feeder_erunwen.refresh_from_db()
        self.assertEqual(self.feeder_erunwen.primary_tid.tid, "0001")
        self.assertEqual(self.feeder_erunwen.primary_tid.auth_code, "E98R")
        self.assertTrue(PowerStatus.objects.filter(pk=ps.pk).exists())
