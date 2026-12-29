# Generated manually for safe, idempotent seeding of Sabo station and initial terminals.

from django.db import migrations


INITIAL_TERMINALS = [
    {"feeder_name": "Erunwen", "tid": "0001", "auth_code": "E98R"},
    {"feeder_name": "Ayangburen", "tid": "0002", "auth_code": "E98R"},
    {"feeder_name": "Igbogbo", "tid": "0003", "auth_code": "E98R"},
]


def seed_station_and_terminals(apps, schema_editor):
    Town = apps.get_model("myapp", "Town")
    InjectionStation = apps.get_model("myapp", "InjectionStation")
    Feeder = apps.get_model("myapp", "Feeder")
    Terminal = apps.get_model("myapp", "Terminal")

    default_town = Town.objects.order_by("id").first()
    sabo_station, _ = InjectionStation.objects.get_or_create(
        name="Sabo",
        defaults={"town": default_town},
    )

    # Populate default Sabo station on existing feeders that lack one
    Feeder.objects.filter(station__isnull=True).update(station=sabo_station)

    for entry in INITIAL_TERMINALS:
        feeder = (
            Feeder.objects.filter(name__iexact=entry["feeder_name"])
            .order_by("id")
            .first()
        )
        if not feeder:
            continue

        terminal, created = Terminal.objects.get_or_create(
            tid=entry["tid"],
            defaults={
                "name": f"{feeder.name} Primary Terminal",
                "town": sabo_station.town,
                "feeder": feeder,
                "auth_code": entry["auth_code"],
                "telco": "MTN",
                "msisdn": feeder.msisdn or feeder.registered_phone or "",
                "custodian_name": feeder.custodian_name or "",
                "is_active": True,
                "firmware_version": "arduino v1",
            },
        )

        if not created:
            updated_fields = []
            if terminal.feeder_id != feeder.id:
                terminal.feeder = feeder
                updated_fields.append("feeder")
            if not terminal.auth_code:
                terminal.auth_code = entry["auth_code"]
                updated_fields.append("auth_code")
            if updated_fields:
                terminal.save(update_fields=updated_fields)

        if feeder.primary_tid_id is None:
            feeder.primary_tid = terminal
            feeder.save(update_fields=["primary_tid"])


class Migration(migrations.Migration):

    dependencies = [
        ("myapp", "0052_feeder_created_date_injectionstation_feeder_station_and_more"),
    ]

    operations = [
        migrations.RunPython(seed_station_and_terminals, migrations.RunPython.noop),
    ]
