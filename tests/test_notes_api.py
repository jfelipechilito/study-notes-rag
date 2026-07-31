import pytest

from app.core.config import settings
from app.services.gemini import GeminiError
from tests.conftest import auth_headers, register


def upload(client, token, title="Cells", filename="cells.txt", content=b"Mitosis splits cells."):
    return client.post(
        "/notes",
        headers=auth_headers(token),
        data={"title": title},
        files={"file": (filename, content)},
    )


def test_upload_then_list_note(client, token, fake_gemini):
    response = upload(client, token)
    assert response.status_code == 201, response.text
    assert response.json()["title"] == "Cells"

    listed = client.get("/notes", headers=auth_headers(token))
    assert [note["title"] for note in listed.json()] == ["Cells"]


def test_upload_rejects_unsupported_extension(client, token, fake_gemini):
    response = upload(client, token, filename="lecture.exe")

    assert response.status_code == 415
    assert fake_gemini["embed_texts"] == 0


def test_upload_rejects_a_file_over_the_size_limit(client, token, fake_gemini, monkeypatch):
    monkeypatch.setattr(settings, "max_upload_bytes", 10)

    response = upload(client, token, content=b"far beyond ten bytes")

    assert response.status_code == 413
    assert fake_gemini["embed_texts"] == 0


def test_upload_rejects_a_file_with_no_extractable_text(client, token, fake_gemini):
    response = upload(client, token, content=b"   \n ")

    assert response.status_code == 400


def test_listing_is_paginated(client, token, fake_gemini):
    for index in range(3):
        upload(client, token, title=f"Note {index}")

    page = client.get("/notes?limit=2", headers=auth_headers(token))
    assert [note["title"] for note in page.json()] == ["Note 0", "Note 1"]

    second = client.get("/notes?limit=2&offset=2", headers=auth_headers(token))
    assert [note["title"] for note in second.json()] == ["Note 2"]


def test_delete_removes_the_note(client, token, fake_gemini):
    note_id = upload(client, token).json()["id"]

    assert client.delete(f"/notes/{note_id}", headers=auth_headers(token)).status_code == 204
    assert client.get("/notes", headers=auth_headers(token)).json() == []


def test_cannot_delete_another_users_note(client, token, fake_gemini):
    note_id = upload(client, token).json()["id"]
    intruder = register(client, "intruder@example.com")

    response = client.delete(f"/notes/{note_id}", headers=auth_headers(intruder))

    # 404 rather than 403: a stranger should not learn that the note exists.
    assert response.status_code == 404
    assert client.get("/notes", headers=auth_headers(token)).json() != []


def test_query_never_returns_another_users_chunks(client, token, fake_gemini):
    upload(client, token, title="Private")
    intruder = register(client, "intruder@example.com")

    response = client.post(
        "/query", headers=auth_headers(intruder), json={"question": "Explain mitosis"}
    )

    assert response.status_code == 200
    assert response.json()["sources"] == []


def test_gemini_outage_surfaces_as_502(client, token, monkeypatch):
    def explode(_texts):
        raise GeminiError("embedContent returned 503: upstream is down")

    monkeypatch.setattr("app.services.rag.embed_texts", explode)

    response = upload(client, token)

    assert response.status_code == 502
    # The upstream body stays in the logs, never in the client response.
    assert "upstream is down" not in response.text


@pytest.mark.parametrize("path", ["/notes", "/query"])
def test_endpoints_require_authentication(client, path):
    assert client.get(path).status_code in (401, 405)
