"""Fetch complete D365 OData entity collections for integration."""
import re
from urllib.parse import urljoin, urlsplit

import requests
from fastapi import HTTPException

from app.services.auth_service import get_access_token
from app.services.d365_service import BASE_URL


def fetch_entity_records(entity, company=None):
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", entity):
        raise HTTPException(400, "Invalid D365 entity name")
    url = f"{BASE_URL}/data/{entity}"
    params = {"cross-company": "true"}
    if company:
        params["$filter"] = "dataAreaId eq '" + company.replace("'", "''") + "'"
    headers = {"Authorization": f"Bearer {get_access_token()}", "Accept": "application/json"}
    records = []
    visited = set()
    origin = urlsplit(BASE_URL)
    while url:
        parsed = urlsplit(url)
        if (parsed.scheme, parsed.netloc) != (origin.scheme, origin.netloc):
            raise HTTPException(502, "D365 pagination URL has an unexpected origin")
        if url in visited:
            raise HTTPException(502, "D365 returned a repeated pagination URL")
        visited.add(url)
        response = requests.get(url, headers=headers, params=params, timeout=60,
                                verify=False)
        response.raise_for_status()
        try:
            page = response.json()
        except ValueError as exc:
            raise HTTPException(502, "D365 returned invalid entity JSON") from exc
        if not isinstance(page, dict) or not isinstance(page.get("value"), list):
            raise HTTPException(502, "D365 entity response must contain a value list")
        records.extend(page["value"])
        next_link = page.get("@odata.nextLink")
        if next_link is not None and not isinstance(next_link, str):
            raise HTTPException(502, "D365 returned an invalid pagination URL")
        url = urljoin(url, next_link) if next_link else None
        params = None
    return records