"""Syncing an edition's Open Library IDs to its archive.org item.

It lives outside /admin because nginx serves /admin only to the internal network, and super-librarians are
volunteers who use it from anywhere. Its form relies on the session cookie being SameSite=Lax to refuse
cross-site POSTs.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse

from openlibrary.catalog.add_book import update_ia_metadata_for_ol_edition
from openlibrary.core.shell.user import ShellUser  # noqa: TC001
from openlibrary.fastapi.shared.site_page import CurrentUserDep  # noqa: TC001

router = APIRouter(tags=["librarian-tools"])


def require_super_librarian(user: CurrentUserDep) -> ShellUser:
    """Super-librarians and admins."""
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Authentication required", headers={"WWW-Authenticate": "Session"})
    if not user.is_super_librarian:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Only super-librarians and admins can sync archive.org items")
    return user


# Plain def: reading the edition and writing the archive.org item block.
@router.post("/books/OL{edition_id}M/sync_ia.json", dependencies=[Depends(require_super_librarian)])
def sync_ia_metadata(edition_id: str) -> JSONResponse:
    """Write the edition's latest openlibrary_work and openlibrary_edition to its archive.org item's metadata.

    Returns the item's updated metadata, or `{"error": ...}` when the edition has no linked item or work, or the write fails.
    """
    return JSONResponse(update_ia_metadata_for_ol_edition(f"OL{edition_id}M"))
