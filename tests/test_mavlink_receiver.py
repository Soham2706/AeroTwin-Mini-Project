from unittest.mock import MagicMock, patch

import pytest

from telemetry.mavlink_receiver import MAVLinkReceiver


def make_heartbeat():
    heartbeat = MagicMock()
    heartbeat.autopilot = 3
    heartbeat.get_srcSystem.return_value = 1
    heartbeat.get_srcComponent.return_value = 1
    return heartbeat


@patch("telemetry.mavlink_receiver.mavutil.mavlink_connection")
def test_mavlink_connection(mock_connection):

    connection = mock_connection.return_value
    connection.recv_match.return_value = make_heartbeat()

    receiver = MAVLinkReceiver()

    assert receiver.connect() is True
    assert receiver.system_id == 1
    assert receiver.component_id == 1

    receiver.close()


def test_telemetry_conversion():

    receiver = MAVLinkReceiver()
    receiver.connection = MagicMock()
    receiver.system_id = 1

    position = MagicMock()
    position.get_type.return_value = "GLOBAL_POSITION_INT"
    position.get_srcSystem.return_value = 1
    position.time_boot_ms = 10000
    position.lat = -353632619
    position.lon = 1491652371
    position.relative_alt = 10000

    battery = MagicMock()
    battery.get_type.return_value = "SYS_STATUS"
    battery.get_srcSystem.return_value = 1
    battery.battery_remaining = 89

    receiver.connection.recv_match.side_effect = [
        position,
        battery
    ]

    telemetry = receiver.get_telemetry()

    assert telemetry["timestamp"] == 10.0
    assert telemetry["latitude"] == pytest.approx(-35.3632619)
    assert telemetry["longitude"] == pytest.approx(149.1652371)
    assert telemetry["altitude"] == 10.0
    assert telemetry["battery"] == 89


def test_disconnected_receiver():

    receiver = MAVLinkReceiver()

    with pytest.raises(RuntimeError):
        receiver.get_telemetry()


def test_connection_cleanup():

    receiver = MAVLinkReceiver()

    connection = MagicMock()
    receiver.connection = connection
    receiver.system_id = 1
    receiver.component_id = 1

    receiver.close()

    connection.close.assert_called_once()

    assert receiver.connection is None
    assert receiver.system_id is None
    assert receiver.component_id is None


def test_telemetry_timeout():

    receiver = MAVLinkReceiver()
    receiver.connection = MagicMock()
    receiver.system_id = 1

    with pytest.raises(TimeoutError):
        receiver.get_telemetry(timeout=0)
