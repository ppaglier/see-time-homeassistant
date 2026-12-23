"""Tests of the energy meter."""

import pytest

from custom_components.see_time.lib.domain.plug_management.plugs.energy_meter import EnergyMeter


@pytest.mark.unit
def test_each_reading_is_held_until_the_next_one() -> None:
    """Test that the energy is the sum of each power times how long it lasted."""
    meter = EnergyMeter()
    meter.add_reading(100, at=1000)
    assert meter.energy_wh == 0

    meter.add_reading(50, at=1000 + 3600)
    assert meter.energy_wh == pytest.approx(100)

    meter.add_reading(0, at=1000 + 5400)
    assert meter.energy_wh == pytest.approx(125)


@pytest.mark.unit
def test_paused_time_is_not_counted() -> None:
    """Test that nothing is counted between a pause and the next reading."""
    meter = EnergyMeter()
    meter.add_reading(100, at=0)
    meter.pause()
    meter.add_reading(100, at=3600)
    assert meter.energy_wh == 0

    meter.add_reading(100, at=7200)
    assert meter.energy_wh == pytest.approx(100)
