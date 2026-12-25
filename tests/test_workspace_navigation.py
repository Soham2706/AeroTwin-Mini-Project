def test_beginner_navigation_without_a_saved_mission(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest
    import database.db
    monkeypatch.setattr(database.db, "DB_PATH", tmp_path / "workspace.db")
    app = AppTest.from_file("app.py", default_timeout=30).run()
    assert not app.exception
    app.button(key="nav_Fly").click().run()
    assert not app.exception
    assert any("Save a route" in message.value for message in app.info)
