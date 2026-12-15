"""Sign-in, onboarding profile and reset, against a throwaway database (never the real one)."""
import psycopg
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, make_url, text

from nexus.api.app import create_app
from nexus.api.auth import LocalAuth
from nexus.api.plan import catalog
from nexus.content import seed
from nexus.db import LOCAL_USER_ID, psycopg_dsn
from nexus.settings import ROOT, get_settings

PASSWORD, NEW_PASSWORD = "Test-pass-123!", "Other-pass-456!"
LESSON = "system-design/foundations/napkin-math"


@pytest.fixture(scope="module")
def test_engine(content):
    url = make_url(get_settings().database_url).set(database="nexus_test")
    admin = psycopg_dsn(get_settings().database_url)
    try:
        with psycopg.connect(admin, autocommit=True) as c:
            c.execute("drop database if exists nexus_test with (force)")
            c.execute("create database nexus_test")
    except psycopg.OperationalError:
        pytest.skip("the local database is not running")
    dsn = psycopg_dsn(url.render_as_string(hide_password=False))
    with psycopg.connect(dsn, autocommit=True) as c:
        for f in sorted((ROOT / "supabase" / "migrations").glob("*.sql")):
            c.execute(f.read_text())
    engine = create_engine(url)
    seed(engine, content)
    yield engine
    engine.dispose()
    with psycopg.connect(admin, autocommit=True) as c:
        c.execute("drop database nexus_test with (force)")


def count(engine, table, user=None):
    where = " where user_id = cast(:u as uuid)" if user else ""
    with engine.connect() as c:
        return c.execute(text(f"select count(*) from {table}{where}"), {"u": user} if user else {}).scalar_one()


@pytest.fixture()
def app_client(test_engine):
    with test_engine.begin() as c:
        c.execute(text("delete from app_users where id <> cast(:l as uuid)"), {"l": LOCAL_USER_ID})
        for t in ("progress", "notes", "bookmarks"):
            c.execute(text(f"delete from {t}"))
    auth = LocalAuth(test_engine, "x" * 40)
    return TestClient(create_app(test_engine, auth=auth, checkpointer=object()))


def setup(client):
    r = client.post("/api/auth/setup", json={"username": "tester", "email": "t@example.com", "password": PASSWORD})
    assert r.status_code == 200, r.text


def add_activity(client):
    assert client.put(f"/api/progress/{LESSON}", json={"status": "completed", "step": 3}).status_code == 200
    assert client.post("/api/notes", json={"lesson_id": LESSON, "body": "remember this"}).status_code == 200


def test_setup_moves_earlier_work_to_the_new_account(app_client, test_engine):
    with test_engine.begin() as c:  # work done while sign-in was off
        c.execute(text("insert into notes (user_id, body) values (cast(:l as uuid), 'before sign-in')"),
                  {"l": LOCAL_USER_ID})
    assert app_client.get("/api/notes").status_code == 401
    setup(app_client)
    assert [n["body"] for n in app_client.get("/api/notes").json()] == ["before sign-in"]
    assert count(test_engine, "notes", LOCAL_USER_ID) == 0
    again = app_client.post("/api/auth/setup", json={"username": "other", "email": "o@example.com", "password": PASSWORD})
    assert again.status_code == 409


def test_login_and_password_change(app_client):
    setup(app_client)
    assert app_client.post("/api/auth/password", json={"current": "nope", "new": NEW_PASSWORD}).status_code == 403
    assert app_client.post("/api/auth/password", json={"current": PASSWORD, "new": NEW_PASSWORD}).status_code == 200
    app_client.cookies.clear()
    assert app_client.post("/api/auth/password", json={"current": NEW_PASSWORD, "new": PASSWORD}).status_code == 401
    assert app_client.post("/api/auth/login", json={"login": "tester", "password": PASSWORD}).status_code == 401
    assert app_client.post("/api/auth/login", json={"login": "t@example.com", "password": NEW_PASSWORD}).status_code == 200


def test_reset_only_touches_the_chosen_areas(app_client, test_engine):
    setup(app_client)
    add_activity(app_client)
    assert app_client.post("/api/reset", json={"scopes": ["progress"], "confirm": "yes"}).status_code == 422
    assert app_client.post("/api/reset", json={"scopes": [], "confirm": "RESET"}).status_code == 422
    r = app_client.post("/api/reset", json={"scopes": ["progress", "interviews", "submissions"], "confirm": "RESET"})
    assert r.status_code == 200 and r.json()["removed"]["progress"] == 1
    assert count(test_engine, "progress") == 0 and count(test_engine, "notes") == 1
    assert app_client.post("/api/reset", json={"scopes": ["library", "plan"], "confirm": "RESET"}).status_code == 200
    assert count(test_engine, "notes") == 0


def test_reset_returns_kept_plan_items_to_todo(app_client, test_engine):
    setup(app_client)
    body = {"template_id": "focused-12w", "settings": {"start": "2027-01-04", "weeks": 12,
            "minutes": {"mon": 90, "wed": 90, "sat": 180}}}
    assert app_client.post("/api/plan", json=body).status_code == 200
    with test_engine.begin() as c:
        c.execute(text("update plan_items set status = 'done' where kind = 'lesson'"))
    app_client.post("/api/reset", json={"scopes": ["progress"], "confirm": "RESET"})
    with test_engine.connect() as c:
        assert c.execute(text("select count(*) from plan_items where status = 'done'")).scalar_one() == 0
        assert c.execute(text("select count(*) from plan_items")).scalar_one() > 0


def test_onboarding_is_asked_once(app_client):
    setup(app_client)
    add_activity(app_client)  # earlier work does not count as having been onboarded
    assert app_client.get("/api/profile").json()["needs_onboarding"] is True
    r = app_client.put("/api/profile", json={"level": "L6", "days": ["sat", "sun"], "minutes": 180,
                                             "target_date": "2027-06-01", "tracks": ["system-design"]})
    assert r.status_code == 200
    got = app_client.get("/api/profile").json()
    assert got["needs_onboarding"] is False and got["profile"]["days"] == ["sat", "sun"]
    assert app_client.put("/api/profile", json={"level": "L6", "days": ["someday"]}).status_code == 422


def test_the_board_is_saved_per_account_and_never_overwritten_by_an_older_copy(app_client, test_engine):
    with test_engine.begin() as c:
        c.execute(text("delete from boards"))
        c.execute(text("insert into boards (user_id, scene) values (cast(:l as uuid), cast(:s as jsonb))"),
                  {"l": LOCAL_USER_ID, "s": '{"elements": []}'})  # drawn while sign-in was off
    setup(app_client)
    first = app_client.get("/api/board").json()
    assert first == {"scene": {"elements": []}, "version": 1}  # setup moves the board to the new account

    scene = {"elements": [{"id": "a", "type": "rectangle"}]}
    assert app_client.put("/api/board", json={"scene": scene, "version": 1}).json() == {"version": 2}
    assert app_client.put("/api/board", json={"scene": {"elements": []}, "version": 1}).status_code == 409
    assert app_client.put("/api/board", json={"scene": {"elements": []}, "version": 0}).status_code == 409
    assert app_client.get("/api/board").json() == {"scene": scene, "version": 2}
    assert app_client.put("/api/board", json={"scene": {"x": "y" * 1_500_000}, "version": 2}).status_code == 413

    assert app_client.post("/api/reset", json={"scopes": ["library"], "confirm": "RESET"}).status_code == 200
    assert app_client.get("/api/board").json() == {"scene": None, "version": 0}
    # a tab left open from before the reset must not bring the old drawing back
    assert app_client.put("/api/board", json={"scene": scene, "version": 2}).status_code == 409


def test_progress_counts_on_the_day_it_was_done(app_client):
    setup(app_client)
    body = {"settings": {"start": "2027-01-04", "minutes": {"sat": 120, "sun": 120}, "tracks": ["python"],
                         "problems_per_week": 0}}
    assert app_client.post("/api/plan", json=body).status_code == 200
    items = app_client.get("/api/plan/items?start=2027-01-04&end=2027-01-18").json()
    item = next(i for i in items if i["kind"] != "milestone")
    assert app_client.patch(f"/api/plan/items/{item['id']}", json={"status": "done"}).status_code == 200
    burn = app_client.get("/api/plan").json()["burn"]
    done = {b["day"]: b["done"] for b in burn if b["done"]}
    assert list(done.values()) == [item["minutes"]]
    assert next(iter(done)) < "2027-01-01"  # finished ahead of schedule: today, not the scheduled day
    assert sum(b["planned"] for b in burn) == app_client.get("/api/plan").json()["stats"]["minutes"]


def test_the_plan_catalog_keeps_modules_in_teaching_order(test_engine, content):
    with test_engine.connect() as c:
        modules = [m for m in catalog(c).modules if m.startswith("python/")]
    assert modules == [f"python/{m.slug}" for t in content.tracks if t.id == "python" for m in t.modules]


def test_an_open_plan_has_no_end_date_and_rebalances(app_client):
    setup(app_client)
    body = {"settings": {"start": "2027-01-04", "minutes": {"sat": 120, "sun": 120}, "tracks": ["python"],
                         "problems_per_week": 0}}
    preview = app_client.post("/api/plan/preview", json=body).json()
    assert preview["summary"]["fits"] and preview["end"] > "2027-01-04"
    assert app_client.post("/api/plan", json=body).status_code == 200
    plan = app_client.get("/api/plan").json()
    assert plan["open"] and plan["end_date"] is None and plan["projected_end"] == preview["end"]
    assert plan["phase"] is None and plan["phases"] == []

    first = app_client.get("/api/plan/items?start=2027-01-04&end=2027-01-11").json()
    skipped = next(i for i in first if i["kind"] == "lesson")
    assert app_client.patch(f"/api/plan/items/{skipped['id']}", json={"status": "skipped"}).status_code == 200
    assert app_client.post("/api/plan/rebalance").status_code == 200
    later = app_client.get("/api/plan/items?start=2027-01-04&end=2029-01-01").json()
    assert [i["ref_id"] for i in later if i["kind"] == "lesson" and i["status"] == "todo"].count(skipped["ref_id"]) == 0
