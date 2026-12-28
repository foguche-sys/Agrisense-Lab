"""The front page says what the lab is: precision and digital agriculture, not only soil and water."""


def test_landing_tells_the_whole_story(client):
    h = client.get("/").get_data(as_text=True)
    for word in ("Precision agriculture", "Digital agriculture", "Predict with AI", "Map it", "Code and connect it", "data-fieldmap", "fieldmap.js"):
        assert word in h, word


def test_every_lesson_is_listed(client, db):
    h = client.get("/").get_data(as_text=True)
    n = db.one("SELECT COUNT(*) AS n FROM lessons")["n"]
    assert h.count('<td class="mono">') == n


def test_field_map_files_open(client):
    assert client.get("/static/fieldmap.js").status_code == 200 and client.get("/static/fieldmap.css").status_code == 200
