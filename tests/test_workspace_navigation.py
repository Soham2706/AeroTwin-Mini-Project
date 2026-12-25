from pathlib import Path


def test_beginner_navigation_without_a_saved_mission(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest
    import database.db

    monkeypatch.setattr(database.db, "DB_PATH", tmp_path / "workspace.db")

    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(str(app_path), default_timeout=30).run()

    assert not app.exception
    app.button(key="nav_Fly").click().run()
    assert not app.exception
    assert any("Save a route" in message.value for message in app.info)

def test_new_route_replaces_previous_city(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest
    import database.db
    from database.schema import initialize_database
    from database.repositories import save_scenario, save_mission, get_scenarios, get_missions
    from backend.route_selection import point
    from tests.test_route_selection import MockJob

    monkeypatch.setattr(database.db, "DB_PATH", tmp_path / "workspace.db")
    initialize_database()
    old_scenario = save_scenario({"name": "Old city", "drone_model": "quadcopter",
                                  "environment": "open_field", "altitude": 1., "speed": .5})
    old_id = save_mission(old_scenario, "Old route",
                          [point(15.86, 74.5, 1), point(15.86004, 74.5, 1)])
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30).run()
    app.button(key="nav_Fly").click().run()
    assert not app.exception
    assert app.selectbox(key="fly_selection_0").value is None
    app.session_state["flight_job"] = MockJob(mission_id=old_id)
    app.button(key="nav_Plan").click().run()
    assert not app.exception
    assert app.session_state["route_new_plan_points"] == []
    app.text_input(key="plan_name").set_value("New city").run()
    # AppTest cannot generate Leaflet DOM events; exercise the exact-entry alternative.
    app.number_input(key="route_new_plan_manual_lat").set_value(12.9716)
    app.number_input(key="route_new_plan_manual_lon").set_value(77.5946)
    app.run()
    app.button(key="route_new_plan_manual").click().run()
    app.number_input(key="route_new_plan_manual_lat").set_value(12.97164).run()
    app.button(key="route_new_plan_manual").click().run()
    assert not app.exception
    expected = [point(12.9716, 77.5946, 1), point(12.97164, 77.5946, 1)]
    assert app.session_state["route_new_plan_points"] == expected
    app.button(key="save_new_plan").click().run()
    assert not app.exception
    assert "flight_job" not in app.session_state
    sid = next(x["id"] for x in get_scenarios() if x["name"] == "New city")
    mission = get_missions(sid)[0]
    assert mission["waypoints"] == expected
    assert app.selectbox(key="fly_selection_1").value == mission["id"]
    assert any("12.9716000, 77.5946000" in c.value for c in app.caption)

