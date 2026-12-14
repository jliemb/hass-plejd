"""Gateway candidates must reflect what the Bluetooth proxy hears right now.

Home Assistant only calls the Plejd discovery callback when an advertisement
changes. Plejd nodes repeat the same advertisement, so after the first one
the callback stays silent: strong, steady nodes looked stale and only weak
nodes that dropped out and came back looked fresh. Before each ping the site
must refresh the mesh from Home Assistant's own advertisement table instead.
"""

from types import SimpleNamespace

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.plejd import plejd_site as ps
from custom_components.plejd.const import DOMAIN
from custom_components.plejd.plejd_site import PlejdSite
from custom_components.plejd.pyplejdo import PLEJD_SERVICE

NOW = 10_000.0
OTHER_SERVICE = "0000180f-0000-1000-8000-00805f9b34fb"


def service_info(address, rssi, age, uuid=PLEJD_SERVICE.lower()):
    return SimpleNamespace(
        address=address,
        device=SimpleNamespace(address=address),
        rssi=rssi,
        time=NOW - age,
        service_uuids=[uuid],
        advertisement=SimpleNamespace(service_uuids=[uuid]),
    )


def make_site(hass):
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    site = PlejdSite(hass, entry, "user", "pass", "site-1")
    site.started = True
    return site


async def test_ping_refreshes_nodes_heard_recently(hass, monkeypatch):
    site = make_site(hass)
    infos = [
        service_info("AA:AA:AA:AA:AA:AA", -70, age=5),
        service_info("BB:BB:BB:BB:BB:BB", -95, age=600),  # gone quiet
        service_info("CC:CC:CC:CC:CC:CC", -50, age=5, uuid=OTHER_SERVICE),
    ]
    monkeypatch.setattr(
        ps.bluetooth, "async_discovered_service_info", lambda hass, connectable: infos
    )
    monkeypatch.setattr(ps, "MONOTONIC_TIME", lambda: NOW)

    refreshed = []
    monkeypatch.setattr(
        site.manager,
        "refresh_mesh_device",
        lambda device, rssi: refreshed.append((device.address, rssi)),
    )

    async def fake_ping():
        return False

    monkeypatch.setattr(site.manager, "ping", fake_ping)

    await site._ping()

    assert refreshed == [("AA:AA:AA:AA:AA:AA", -70)]
