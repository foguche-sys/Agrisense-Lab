from conftest import login
from agrisense.services import catalog as C
from agrisense.services import lab_content as L
from agrisense.services import standards as S

ORDER = ["0.1", "0.2", "0.3", "0.4",
         "1.1", "1.2", "1.3", "1.4", "1.5", "1.6", "1.7", "1.8", "1.9",
         "2.1", "2.2", "2.3", "2.4", "2.5", "2.6", "2.7", "2.8", "2.9",
         "3.1", "3.2", "3.3", "3.4", "3.5", "3.6",
         "4.1", "4.2", "4.3", "4.4", "4.5", "4.6", "4.7", "4.8", "4.9", "4.10", "4.11", "4.12", "4.13",
         "5.1", "5.2", "5.3", "5.4", "5.5", "5.6",
         "6.1", "6.2", "6.3", "6.4", "6.5",
         "7.1", "7.2", "7.3", "7.4", "7.5", "7.6",
         "8.1", "8.2", "8.3"]


def test_lessons_in_starter_first_order(db):
    assert [r["code"] for r in db.q("SELECT code FROM lessons ORDER BY seq, code")] == ORDER
    assert [c for c, *_ in C.LESSONS] == ORDER and list(L.LABS) == ORDER and list(S.MAP) == ORDER
    assert db.val("SELECT title FROM lessons WHERE code = '1.8'") == "Build your own sensor node"
    assert db.val("SELECT title FROM lessons WHERE code = '4.8'") == "Code it yourself"
    assert "HS-ETS1-2" in db.val("SELECT standards FROM lessons WHERE code = '4.8'")


def test_old_numbering_moves_rows_with_their_content(db):
    # a database with the lesson numbers used before 27 Dec 2026: every row must move with its id, so assignments keep their lesson
    OLD = {'0.4': '0.6', '1.1': '0.4', '1.2': '0.5', '1.3': '0.8', '1.4': '0.7', '1.5': '1.3', '1.6': '1.8', '1.7': '3.6', '1.8': '1.6', '1.9': '5.4', '2.1': '1.1', '2.2': '1.2', '2.3': '1.4', '2.4': '1.5', '2.5': '5.3', '2.6': '5.6', '2.7': '1.7', '2.8': '1.9', '2.9': '1.11', '3.6': '3.7', '4.1': '0.9', '4.2': '6.1', '4.3': '6.2', '4.4': '6.3', '4.5': '6.4', '4.6': '6.5', '4.7': '6.6', '4.8': '1.10', '4.9': '6.7', '4.10': '6.9', '4.11': '6.10', '4.12': '6.11', '4.13': '6.8', '5.1': '7.1', '5.2': '7.2', '5.3': '7.3', '5.4': '7.4', '5.5': '7.5', '5.6': '7.6', '6.1': '2.1', '6.2': '2.2', '6.3': '2.3', '6.4': '2.4', '6.5': '2.5', '7.1': '4.1', '7.2': '4.2', '7.3': '4.3', '7.4': '4.4', '7.5': '5.7', '7.6': '5.8', '8.1': '5.2', '8.2': '5.5', '8.3': '5.1'}
    for new, old in OLD.items():
        db.run("UPDATE lessons SET code = ? WHERE code = ?", "x" + old, new)
    for old in OLD.values():
        db.run("UPDATE lessons SET code = ? WHERE code = ?", old, "x" + old)
    before = {r["id"]: r["title"] for r in db.q("SELECT id, title FROM lessons")}
    assert db.val("SELECT title FROM lessons WHERE code = '6.1'") == "Hello, farm: your first program"
    C.seed_catalog(db)
    C.seed_catalog(db)                                                     # running it again changes nothing
    assert {r["id"]: r["title"] for r in db.q("SELECT id, title FROM lessons")} == before
    assert [r["code"] for r in db.q("SELECT code FROM lessons ORDER BY seq")] == ORDER
    assert db.val("SELECT code FROM lessons WHERE title = 'Hello, farm: your first program'") == "4.2"


def test_titles_are_unique():                                              # the move above finds lessons by title
    assert len({t for _, t, *_ in C.LESSONS}) == len(C.LESSONS)


def test_lessons_only_need_earlier_ones():
    """Everything in 'You need' that names a lesson must come from an earlier lesson."""
    import re
    for i, code in enumerate(ORDER):
        for item in L.LABS[code].get("need", []):
            for m in re.finditer(r"(?:lessons?|from|\(or) (\d\.\d+)", item):
                if m[1] in ORDER:
                    assert ORDER.index(m[1]) <= i, (code, item)


def test_new_lab_pages_and_sheets(client, db):
    login(client, "teacher")
    for code in ("1.8", "4.8", "3.1", "3.3", "3.5", "7.2", "7.4"):
        page = client.get(f"/labs/{code}").get_data(as_text=True)
        assert L.LABS[code]["goal"][:30] in page
        assert "Claim, evidence, reasoning" in client.get(f"/labs/{code}/sheet").get_data(as_text=True)
    home = client.get("/").get_data(as_text=True)
    assert f"{len(ORDER)} lessons" in home and "Build deck" in home and "Student Arduino" in home and "Simulation" in home
