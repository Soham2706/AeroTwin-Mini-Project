from unittest.mock import patch

import pytest

from telemetry.telemetry_collector import TelemetryCollector
from database.schema import initialize_database
from database.repositories import (
    create_simulation_run,
    get_telemetry
)


def make_sample(timestamp=10.0):
    return {
        "timestamp": timestamp,
        "latitude": -35.363262,
        "longitude": 149.1652371,
        "altitude": 10.0,
        "battery": 89
    }


def test_invalid_duration():
    collector = TelemetryCollector()

    with pytest.raises(ValueError):
        collector.collect(1, duration=0)


def test_telemetry_persistence(tmp_path):

    db_path = tmp_path / "test.db"
    initialize_database(db_path)

    run_id = create_simulation_run(
        "Collector Test",
        db_path
    )

    collector = TelemetryCollector(db_path=db_path)

    with patch.object(collector, "receiver") as receiver:
        with patch(
            "telemetry.telemetry_collector.time.monotonic",
            side_effect=[0, 0, 0, 2]
        ):
            receiver.get_telemetry.return_value = make_sample()

            count = collector.collect(run_id, duration=1)

        receiver.close.assert_called_once()

    records = get_telemetry(run_id, db_path)

    assert count == 1
    assert len(records) == 1
    assert records[0]["altitude"] == 10.0
    assert records[0]["battery"] == 89


def test_cleanup_on_connection_failure():

    collector = TelemetryCollector()

    with patch.object(collector, "receiver") as receiver:

        receiver.connect.side_effect = TimeoutError(
            "Connection failed"
        )

        with pytest.raises(TimeoutError):
            collector.collect(1, duration=1)

        receiver.close.assert_called_once()


def test_backward_timestamp():

    collector = TelemetryCollector()

    with patch.object(collector, "receiver") as receiver:
        with patch(
            "telemetry.telemetry_collector.save_telemetry"
        ) as save:
            with patch(
                "telemetry.telemetry_collector.time.monotonic",
                return_value=0
            ):
                receiver.get_telemetry.side_effect = [
                    make_sample(10.0),
                    make_sample(9.0)
                ]

                with pytest.raises(
                    RuntimeError,
                    match="timestamp moved backwards"
                ):
                    collector.collect(1, duration=1)

            save.assert_called_once()

        receiver.close.assert_called_once()


def test_duplicate_timestamp():

    collector = TelemetryCollector()

    with patch.object(collector, "receiver") as receiver:
        with patch(
            "telemetry.telemetry_collector.save_telemetry"
        ) as save:
            with patch(
                "telemetry.telemetry_collector.time.monotonic",
                side_effect=[0, 0, 0, 0, 0, 2]
            ):
                receiver.get_telemetry.side_effect = [
                    make_sample(10.0),
                    make_sample(10.0)
                ]

                count = collector.collect(1, duration=1)

            assert count == 1
            save.assert_called_once()

        receiver.close.assert_called_once()
