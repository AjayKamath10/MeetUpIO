from tests.conftest import join_payload, make_event


def test_create_event_returns_slug_and_host_token(client):
    ev = make_event(client)
    assert len(ev["slug"]) == 8
    assert ev["host_token"]
    assert ev["status"] == "PLANNING"


def test_create_event_rejects_empty_title(client):
    r = client.post(
        "/api/events/",
        json={"title": "", "window_start": "2026-12-06T00:00:00", "window_end": "2026-12-07T00:00:00"},
    )
    assert r.status_code == 422


def test_get_event_hides_host_token(client):
    ev = make_event(client)
    r = client.get(f"/api/events/{ev['slug']}")
    assert r.status_code == 200
    assert "host_token" not in r.json()
    assert r.json()["participants"] == []


def test_get_unknown_event_404(client):
    assert client.get("/api/events/nope1234").status_code == 404


def test_join_then_visible_in_event_detail(client):
    ev = make_event(client)
    r = client.post(f"/api/events/{ev['slug']}/join", json=join_payload("Asha"))
    assert r.status_code == 201
    assert r.json()["name"] == "Asha"
    detail = client.get(f"/api/events/{ev['slug']}").json()
    assert [p["name"] for p in detail["participants"]] == ["Asha"]
    assert detail["participants"][0]["declined"] is False


def test_join_requires_availability(client):
    ev = make_event(client)
    r = client.post(f"/api/events/{ev['slug']}/join", json=join_payload(availabilities=[]))
    assert r.status_code == 422


def test_join_unknown_event_404(client):
    assert client.post("/api/events/nope1234/join", json=join_payload()).status_code == 404


def test_decline_marks_declined_and_is_excluded_from_results(client):
    ev = make_event(client)
    slug = ev["slug"]
    client.post(f"/api/events/{slug}/join", json=join_payload("Asha"))
    r = client.post(f"/api/events/{slug}/decline", json={"name": "Bob"})
    assert r.status_code == 201
    assert r.json()["declined"] is True

    detail = client.get(f"/api/events/{slug}").json()
    assert {p["name"]: p["declined"] for p in detail["participants"]} == {"Asha": False, "Bob": True}

    results = client.get(f"/api/events/{slug}/results").json()
    assert results["total_participants"] == 1


def test_results_400_when_nobody_joined(client):
    ev = make_event(client)
    assert client.get(f"/api/events/{ev['slug']}/results").status_code == 400


def test_results_pick_overlap_and_count_grows_live(client):
    """Poll-style check: results reflect each new response (what the live UI relies on)."""
    slug = make_event(client)["slug"]

    client.post(f"/api/events/{slug}/join", json=join_payload("Asha", 10, 12))
    first = client.get(f"/api/events/{slug}/results").json()
    assert first["total_participants"] == 1

    client.post(f"/api/events/{slug}/join", json=join_payload("Ravi", 11, 13))
    second = client.get(f"/api/events/{slug}/results").json()
    assert second["total_participants"] == 2
    best = second["suggested_times"][0]
    assert best["participant_count"] == 2
    assert best["is_full_match"] is True
    assert best["start"].endswith("11:00:00") and best["end"].endswith("12:00:00")
    assert second["venue_recommendations"]  # static fallback at minimum


def test_finalize_requires_host_token(client):
    ev = make_event(client)
    slug = ev["slug"]
    body = {"start": "2026-12-06T11:00:00", "end": "2026-12-06T12:00:00", "venue_name": "Toit"}

    assert client.post(f"/api/events/{slug}/finalize", json=body).status_code == 403
    r = client.post(f"/api/events/{slug}/finalize", json=body, headers={"X-Host-Token": "wrong"})
    assert r.status_code == 403


def test_finalize_and_reopen_flow(client):
    ev = make_event(client)
    slug, token = ev["slug"], {"X-Host-Token": ev["host_token"]}
    body = {"start": "2026-12-06T11:00:00", "end": "2026-12-06T12:00:00", "venue_name": "Toit"}

    r = client.post(f"/api/events/{slug}/finalize", json=body, headers=token)
    assert r.status_code == 200
    assert r.json()["status"] == "CONFIRMED"
    assert r.json()["final_venue_name"] == "Toit"
    assert client.get(f"/api/events/{slug}").json()["status"] == "CONFIRMED"

    r = client.post(f"/api/events/{slug}/reopen", headers=token)
    assert r.status_code == 200
    assert r.json()["status"] == "PLANNING"
    assert r.json()["final_venue_name"] is None


def test_finalize_unknown_event_404(client):
    r = client.post(
        "/api/events/nope1234/finalize",
        json={"start": "2026-12-06T11:00:00", "end": "2026-12-06T12:00:00"},
        headers={"X-Host-Token": "x"},
    )
    assert r.status_code == 404
