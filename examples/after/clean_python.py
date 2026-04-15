"""
Item management client for the Example API.

Three focused classes handle authentication, item fetching, and local storage
separately so each one has a single reason to change.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

import requests

API_BASE_URL = "http://api.example.com"
PRICE_THRESHOLD = 100.0
HTTP_OK = 200

logger = logging.getLogger(__name__)


class AuthClient:
    """Handles login and token retrieval against the Example API."""

    _LOGIN_ENDPOINT = f"{API_BASE_URL}/login"

    def login(self, username: str, password: str) -> str:
        """Authenticate and return a bearer token.

        Args:
            username: Login name — must not be empty.
            password: Password — must not be empty.

        Raises:
            ValueError: If either credential is blank.
            RuntimeError: If the API rejects the credentials.
        """
        if not username or not password:
            raise ValueError("username and password are required.")

        resp = requests.post(
            self._LOGIN_ENDPOINT,
            headers={"Content-Type": "application/json"},
            json={"user": username, "pass": password},
            timeout=10,
        )

        if resp.status_code != HTTP_OK:
            logger.warning("Auth failed for user '%s' (status %d).", username, resp.status_code)
            raise RuntimeError(f"Login failed with status {resp.status_code}.")

        logger.info("User '%s' logged in.", username)
        return resp.json()["token"]


class ItemClient:
    """Fetches items from the API and hands them off to a repository.

    Args:
        token: Bearer token from AuthClient.login().
        repository: Where fetched items get stored.
    """

    _ITEMS_ENDPOINT = f"{API_BASE_URL}/items"

    def __init__(self, token: str, repository: ItemRepository) -> None:
        self._headers = {"Authorization": f"Bearer {token}"}
        self._repository = repository

    def fetch(self, item_id: int) -> dict | None:
        """Fetch a single item and add it to the repository.

        Returns None if the API returns a non-200 response.
        """
        resp = requests.get(
            f"{self._ITEMS_ENDPOINT}/{item_id}",
            headers=self._headers,
            timeout=10,
        )

        if resp.status_code != HTTP_OK:
            logger.warning("Could not fetch item %d (status %d).", item_id, resp.status_code)
            return None

        item = resp.json()
        self._repository.add(item)
        return item


class ItemRepository:
    """In-memory collection of items with JSON persistence and basic reporting."""

    def __init__(self) -> None:
        self._items: list[dict] = []

    def add(self, item: dict) -> None:
        self._items.append(item)

    def save(self, filepath: str | Path) -> None:
        """Write all items to a JSON file."""
        with open(filepath, "w", encoding="utf-8") as fh:
            json.dump(self._items, fh, indent=2)
        logger.info("Saved %d item(s) to %s.", len(self._items), filepath)

    def load(self, filepath: str | Path) -> None:
        """Load items from a JSON file and append them to the current collection."""
        with open(filepath, "r", encoding="utf-8") as fh:
            items = json.load(fh)
        self._items.extend(items)
        logger.info("Loaded %d item(s) from %s.", len(items), filepath)

    def print_price_report(self) -> None:
        """Print how many items are priced above PRICE_THRESHOLD."""
        if not self._items:
            print("No items in the repository.")
            return

        expensive = [i for i in self._items if i.get("price", 0) > PRICE_THRESHOLD]
        pct = (len(expensive) / len(self._items)) * 100
        print(f"Items above {PRICE_THRESHOLD}: {len(expensive)} ({pct:.1f}%)")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    auth = AuthClient()
    token = auth.login("admin", "secret123")

    repo = ItemRepository()
    client = ItemClient(token, repo)
    client.fetch(item_id=1)
    client.fetch(item_id=2)

    repo.save("output.json")
    repo.print_price_report()


if __name__ == "__main__":
    main()
