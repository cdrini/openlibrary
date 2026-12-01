"""/books/OL...M/sync_ia.json: who may sync an edition to its archive.org item, and what it does."""

import pytest
from fastapi.testclient import TestClient

from openlibrary.core.shell.user import ShellUser
from openlibrary.fastapi import ia_sync


def shell_user(is_librarian: bool, is_super_librarian: bool) -> ShellUser:
    return ShellUser(key="/people/u", created=None, ia_id=None, is_librarian=is_librarian, is_super_librarian=is_super_librarian, open_merges_count=0)


ROLES = {
    "visitor": None,
    "member": shell_user(False, False),
    "librarian": shell_user(True, False),
    "super-librarian": shell_user(True, True),
}


@pytest.fixture
def synced(monkeypatch) -> list[str]:
    calls: list[str] = []

    def fake_update(edition_id):
        calls.append(edition_id)
        return {"identifier": "foo00bar", "openlibrary_edition": edition_id}

    monkeypatch.setattr(ia_sync, "update_ia_metadata_for_ol_edition", fake_update)
    return calls


@pytest.fixture
def client(site_page_app, monkeypatch):
    """Requests as a super-librarian, unless the test switches role with ``client.as_role``."""
    role = {"now": "super-librarian"}
    monkeypatch.setattr("openlibrary.fastapi.shared.site_page.load_shell_user", lambda: ROLES[role["now"]])
    test_client = TestClient(site_page_app(ia_sync.router), follow_redirects=False)
    test_client.as_role = lambda name: role.update(now=name)  # type: ignore[attr-defined]
    return test_client


def test_sync_is_for_super_librarians_and_admins(client, synced):
    for role, code in (("visitor", 401), ("member", 403), ("librarian", 403)):
        client.as_role(role)
        assert client.post("/books/OL1M/sync_ia.json").status_code == code
    assert synced == []
    client.as_role("super-librarian")
    response = client.post("/books/OL1M/sync_ia.json")
    assert (response.status_code, response.json()) == (200, {"identifier": "foo00bar", "openlibrary_edition": "OL1M"})
    assert synced == ["OL1M"]


def test_sync_changes_state_so_it_is_post_only(client, synced):
    assert client.get("/books/OL1M/sync_ia.json").status_code == 405
    assert synced == []
