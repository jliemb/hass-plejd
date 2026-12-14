"""The last working Plejd gateway should survive a Home Assistant restart.

Plejd devices don't move, so the node that worked last time is the best
first guess when reconnecting after a restart.
"""

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.plejd import plejd_site
from custom_components.plejd.const import DOMAIN
from custom_components.plejd.plejd_site import PlejdSite


def make_site(hass, site_id="site-1"):
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    return PlejdSite(hass, entry, "user", "pass", site_id)


async def test_preferred_gateway_is_restored_after_restart(hass):
    before = make_site(hass)
    before.manager.mesh.preferred_gateway = "DC0D3E5D2EF3"
    await before.save_preferred_gateway()

    after = make_site(hass)
    await after.load_preferred_gateway()

    assert after.manager.mesh.preferred_gateway == "DC0D3E5D2EF3"


async def test_preferred_gateway_is_stored_per_site(hass):
    one = make_site(hass, "site-1")
    one.manager.mesh.preferred_gateway = "AAAAAAAAAAAA"
    await one.save_preferred_gateway()

    other = make_site(hass, "site-2")
    await other.load_preferred_gateway()

    assert other.manager.mesh.preferred_gateway is None


async def test_ping_saves_new_gateway(hass, monkeypatch):
    site = make_site(hass)
    site.started = True

    async def fake_ping():
        site.manager.mesh.preferred_gateway = "C7A4196E60F0"
        return True

    monkeypatch.setattr(site.manager, "ping", fake_ping)
    monkeypatch.setattr(
        plejd_site.bluetooth, "async_discovered_service_info", lambda *_: []
    )
    await site._ping()

    after = make_site(hass)
    await after.load_preferred_gateway()
    assert after.manager.mesh.preferred_gateway == "C7A4196E60F0"


async def test_no_stored_gateway_leaves_preference_empty(hass):
    site = make_site(hass)
    await site.load_preferred_gateway()

    assert site.manager.mesh.preferred_gateway is None
