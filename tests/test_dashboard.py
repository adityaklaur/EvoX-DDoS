from pathlib import Path
from streamlit.testing.v1 import AppTest


def test_all_eight_dashboard_pages(completed_run,monkeypatch):
    out,_,_=completed_run
    monkeypatch.setenv("EVOX_RUN_DIR",str(out))
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app/streamlit_app.py"),default_timeout=30).run()
    assert not app.exception
    pages=list(app.sidebar.radio[0].options)
    assert len(pages)==8
    for page in pages:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception, f"{page}: {list(app.exception)}"
        assert app.title[0].value==page
    app.sidebar.selectbox[0].set_value("test_unseen").run()
    assert not app.exception

