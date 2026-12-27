import io

from test_tenancy import other  # noqa: F401

JOB = {"company": "Acme", "role": "Backend Engineer"}


def test_defaults_and_notes(client, auth):
    j = client.post("/api/jobs", json=JOB, headers=auth).json()
    assert (j["location"], j["status"], j["notes"]) == ("global", "not_applied", None)
    r = client.put(f"/api/jobs/{j['id']}", json={"notes": " call Monday "}, headers=auth).json()
    assert r["notes"] == "call Monday"


def test_validation(client, auth):
    assert client.post("/api/jobs", json={**JOB, "location": "mars"}, headers=auth).status_code == 422
    j = client.post("/api/jobs", json=JOB, headers=auth).json()
    for bad in ({"company": " "}, {"role": None}, {"status": None}):
        assert client.put(f"/api/jobs/{j['id']}", json=bad, headers=auth).status_code == 422


def test_other_user_cannot_touch(client, auth, other):  # noqa: F811
    j = client.post("/api/jobs", json=JOB, headers=auth).json()
    assert client.get("/api/jobs", headers=other).json() == []
    assert client.put(f"/api/jobs/{j['id']}", json={"notes": "x"}, headers=other).status_code == 404
    client.delete(f"/api/jobs/{j['id']}", headers=other)
    assert len(client.get("/api/jobs", headers=auth).json()) == 1


def test_import_maps_sheet_columns(client, auth):
    csv = (
        "Priority,Company,Role,Location wording,Fit,Status,Applied on,Link\n"
        "A,Acme,Dev,REMOTE (global),Worldwide,Not applied,,https://example.com/1\n"
        "B,Beta,Dev,EMEA only,Region,Applied,2026-12-20,https://example.com/2\n"
    )
    send = lambda: client.post("/api/jobs/import", files={"file": ("j.csv", io.BytesIO(csv.encode()))}, headers=auth).json()
    assert send() == {"imported": 2, "skipped_duplicates": 0, "skipped_invalid": 0}
    assert send()["skipped_duplicates"] == 2
    rows = {r["company"]: r for r in client.get("/api/jobs", headers=auth).json()}
    assert rows["Acme"]["location"] == "global"
    assert (rows["Beta"]["location"], rows["Beta"]["status"]) == ("local", "applied")


def test_export_can_be_reimported(client, auth, other):  # noqa: F811
    job = {**JOB, "location": "local", "status": "followed_up", "pay": "=1+1", "notes": "hi"}
    client.post("/api/jobs", json=job, headers=auth)
    r = client.get("/api/jobs/export", headers=auth)
    assert "Local" in r.text and "Followed up" in r.text and "'=1+1" in r.text
    client.post("/api/jobs/import", files={"file": ("j.csv", io.BytesIO(r.content))}, headers=other)
    row = client.get("/api/jobs", headers=other).json()[0]
    assert (row["location"], row["status"], row["notes"]) == ("local", "followed_up", "hi")


def test_import_dialog_endpoints(client, auth):
    spec = client.get("/api/jobs/import/spec", headers=auth).json()
    template = client.get("/api/jobs/import/template", headers=auth).content
    p = client.post("/api/jobs/import/preview", files={"file": ("t.csv", template)}, headers=auth).json()
    assert (p["total"], p["valid"], p["invalid"]) == (1, 1, 0)
    assert list(p["sample"][0]["data"]) == [c["name"] for c in spec["columns"]]
    assert client.get("/api/jobs", headers=auth).json() == []
    bad = client.post("/api/jobs/import/preview", files={"file": ("b.csv", b"Company,Role\nAcme,\n")}, headers=auth).json()
    assert bad["invalid"] == 1


def test_dead_lead_status(client, auth):
    r = client.post("/api/jobs", json={**JOB, "status": "dead_lead"}, headers=auth)
    assert r.status_code == 201 and r.json()["status"] == "dead_lead"
