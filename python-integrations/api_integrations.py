"""
api_integrations.py
-------------------
Helper clients for:
  - Zoho CRM       (OAuth 2.0 refresh-token flow)
  - QuickBooks Online (OAuth 2.0 refresh-token flow)
  - Trello         (API key + token)

Setup:
  1. Copy .env.example to .env and fill in your credentials.
  2. pip install -r requirements.txt
  3. Import the client classes you need, or run this file directly to see
     a live demo that calls each API.
"""

from __future__ import annotations

import os
import time
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()


# ══════════════════════════════════════════════════════════════════════════════
# Zoho CRM
# ══════════════════════════════════════════════════════════════════════════════

class ZohoCRMClient:
    """
    Thin wrapper around the Zoho CRM v2 REST API.

    Authentication: OAuth 2.0 refresh-token flow.
    The client automatically refreshes the access token whenever it expires.

    Docs: https://www.zoho.com/crm/developer/docs/api/v2/
    """

    TOKEN_PATH = "/oauth/v2/token"

    def __init__(
        self,
        client_id: str = "",
        client_secret: str = "",
        refresh_token: str = "",
        api_base: str = "",
        accounts_url: str = "",
    ) -> None:
        self.client_id = client_id or os.environ["ZOHO_CLIENT_ID"]
        self.client_secret = client_secret or os.environ["ZOHO_CLIENT_SECRET"]
        self.refresh_token = refresh_token or os.environ["ZOHO_REFRESH_TOKEN"]
        self.api_base = (api_base or os.environ.get("ZOHO_API_BASE", "https://www.zohoapis.com")).rstrip("/")
        self.accounts_url = (accounts_url or os.environ.get("ZOHO_ACCOUNTS_URL", "https://accounts.zoho.com")).rstrip("/")

        self._access_token: str = ""
        self._token_expiry: float = 0.0

    # ── Token management ───────────────────────────────────────────────────────

    def _refresh_access_token(self) -> None:
        """Exchange the refresh token for a new access token."""
        response = requests.post(
            f"{self.accounts_url}{self.TOKEN_PATH}",
            params={
                "grant_type": "refresh_token",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "refresh_token": self.refresh_token,
            },
        )
        response.raise_for_status()
        data = response.json()

        if "error" in data:
            raise RuntimeError(f"Zoho token refresh failed: {data['error']}")

        self._access_token = data["access_token"]
        # expires_in is in seconds; subtract 60 s as a safety buffer
        self._token_expiry = time.time() + data.get("expires_in", 3600) - 60

    @property
    def _headers(self) -> dict[str, str]:
        if not self._access_token or time.time() >= self._token_expiry:
            self._refresh_access_token()
        return {"Authorization": f"Zoho-oauthtoken {self._access_token}"}

    # ── Generic request helper ─────────────────────────────────────────────────

    def _request(
        self,
        method: str,
        module: str,
        endpoint: str = "",
        **kwargs: Any,
    ) -> Any:
        url = f"{self.api_base}/crm/v2/{module}"
        if endpoint:
            url = f"{url}/{endpoint}"
        response = requests.request(method, url, headers=self._headers, **kwargs)
        response.raise_for_status()
        return response.json()

    # ── Contacts ───────────────────────────────────────────────────────────────

    def list_contacts(self, page: int = 1, per_page: int = 20) -> list[dict]:
        """Return a page of contact records."""
        data = self._request(
            "GET",
            "Contacts",
            params={"page": page, "per_page": per_page},
        )
        return data.get("data", [])

    def get_contact(self, contact_id: str) -> dict:
        """Fetch a single contact by ID."""
        data = self._request("GET", "Contacts", endpoint=contact_id)
        return data["data"][0]

    def create_contact(self, fields: dict) -> dict:
        """
        Create a new contact.

        Example fields:
            {"Last_Name": "Smith", "Email": "smith@example.com", "Phone": "555-1234"}
        """
        data = self._request("POST", "Contacts", json={"data": [fields]})
        return data["data"][0]

    def update_contact(self, contact_id: str, fields: dict) -> dict:
        """Update an existing contact."""
        data = self._request(
            "PUT",
            "Contacts",
            endpoint=contact_id,
            json={"data": [fields]},
        )
        return data["data"][0]

    def delete_contact(self, contact_id: str) -> dict:
        """Delete a contact by ID."""
        return self._request("DELETE", "Contacts", endpoint=contact_id)

    # ── Leads ──────────────────────────────────────────────────────────────────

    def list_leads(self, page: int = 1, per_page: int = 20) -> list[dict]:
        """Return a page of lead records."""
        data = self._request(
            "GET",
            "Leads",
            params={"page": page, "per_page": per_page},
        )
        return data.get("data", [])

    def create_lead(self, fields: dict) -> dict:
        """
        Create a new lead.

        Example fields:
            {"Last_Name": "Doe", "Company": "Acme Inc", "Email": "doe@acme.com"}
        """
        data = self._request("POST", "Leads", json={"data": [fields]})
        return data["data"][0]

    # ── Deals ──────────────────────────────────────────────────────────────────

    def list_deals(self, page: int = 1, per_page: int = 20) -> list[dict]:
        """Return a page of deal (opportunity) records."""
        data = self._request(
            "GET",
            "Deals",
            params={"page": page, "per_page": per_page},
        )
        return data.get("data", [])

    def create_deal(self, fields: dict) -> dict:
        """
        Create a new deal.

        Example fields:
            {"Deal_Name": "Big Contract", "Stage": "Qualification", "Amount": 10000}
        """
        data = self._request("POST", "Deals", json={"data": [fields]})
        return data["data"][0]

    # ── Search ─────────────────────────────────────────────────────────────────

    def search(self, module: str, criteria: str) -> list[dict]:
        """
        Search any module using Zoho criteria syntax.

        Example:
            client.search("Contacts", "(Email:equals:smith@example.com)")
        """
        data = self._request(
            "GET",
            module,
            endpoint="search",
            params={"criteria": criteria},
        )
        return data.get("data", [])


# ══════════════════════════════════════════════════════════════════════════════
# QuickBooks Online
# ══════════════════════════════════════════════════════════════════════════════

class QuickBooksClient:
    """
    Thin wrapper around the QuickBooks Online (QBO) v3 REST API.

    Authentication: OAuth 2.0 refresh-token flow via Intuit's identity service.
    The client automatically refreshes the access token whenever it expires.

    Docs: https://developer.intuit.com/app/developer/qbo/docs/api/accounting/all-entities
    """

    TOKEN_URL = "https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer"
    SANDBOX_BASE = "https://sandbox-quickbooks.api.intuit.com"
    PRODUCTION_BASE = "https://quickbooks.api.intuit.com"

    def __init__(
        self,
        client_id: str = "",
        client_secret: str = "",
        refresh_token: str = "",
        realm_id: str = "",
        environment: str = "",
    ) -> None:
        self.client_id = client_id or os.environ["QUICKBOOKS_CLIENT_ID"]
        self.client_secret = client_secret or os.environ["QUICKBOOKS_CLIENT_SECRET"]
        self.refresh_token = refresh_token or os.environ["QUICKBOOKS_REFRESH_TOKEN"]
        self.realm_id = realm_id or os.environ["QUICKBOOKS_REALM_ID"]
        env = environment or os.environ.get("QUICKBOOKS_ENVIRONMENT", "sandbox")
        self.api_base = self.SANDBOX_BASE if env == "sandbox" else self.PRODUCTION_BASE

        self._access_token: str = ""
        self._token_expiry: float = 0.0

    # ── Token management ───────────────────────────────────────────────────────

    def _refresh_access_token(self) -> None:
        """Exchange the refresh token for a new access token."""
        response = requests.post(
            self.TOKEN_URL,
            data={
                "grant_type": "refresh_token",
                "refresh_token": self.refresh_token,
            },
            auth=(self.client_id, self.client_secret),
            headers={"Accept": "application/json"},
        )
        response.raise_for_status()
        data = response.json()

        if "error" in data:
            raise RuntimeError(f"QuickBooks token refresh failed: {data['error']}")

        self._access_token = data["access_token"]
        # Store the new refresh token if Intuit rotated it
        if "refresh_token" in data:
            self.refresh_token = data["refresh_token"]
        self._token_expiry = time.time() + data.get("expires_in", 3600) - 60

    @property
    def _headers(self) -> dict[str, str]:
        if not self._access_token or time.time() >= self._token_expiry:
            self._refresh_access_token()
        return {
            "Authorization": f"Bearer {self._access_token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    def _base_url(self) -> str:
        return f"{self.api_base}/v3/company/{self.realm_id}"

    # ── Query helper (QBO uses SQL-like queries) ────────────────────────────────

    def query(self, sql: str) -> list[dict]:
        """
        Run a QBO SQL query and return all matching entities.

        Example:
            client.query("SELECT * FROM Customer WHERE Active = true MAXRESULTS 100")
        """
        response = requests.get(
            f"{self._base_url()}/query",
            headers=self._headers,
            params={"query": sql, "minorversion": 65},
        )
        response.raise_for_status()
        data = response.json()
        query_response = data.get("QueryResponse", {})
        # The key is the entity name (e.g. "Customer", "Invoice")
        for key, value in query_response.items():
            if isinstance(value, list):
                return value
        return []

    # ── Customers ──────────────────────────────────────────────────────────────

    def list_customers(self, max_results: int = 100, active_only: bool = True) -> list[dict]:
        """Return a list of customers."""
        where = "WHERE Active = true" if active_only else ""
        return self.query(f"SELECT * FROM Customer {where} MAXRESULTS {max_results}")

    def get_customer(self, customer_id: str) -> dict:
        """Fetch a single customer by ID."""
        response = requests.get(
            f"{self._base_url()}/customer/{customer_id}",
            headers=self._headers,
            params={"minorversion": 65},
        )
        response.raise_for_status()
        return response.json()["Customer"]

    def create_customer(self, display_name: str, extra_fields: dict | None = None) -> dict:
        """
        Create a new customer.

        Example extra_fields:
            {
                "PrimaryEmailAddr": {"Address": "jane@example.com"},
                "PrimaryPhone": {"FreeFormNumber": "555-0100"},
                "BillAddr": {"Line1": "123 Main St", "City": "Springfield"}
            }
        """
        body: dict = {"DisplayName": display_name, **(extra_fields or {})}
        response = requests.post(
            f"{self._base_url()}/customer",
            headers=self._headers,
            json=body,
            params={"minorversion": 65},
        )
        response.raise_for_status()
        return response.json()["Customer"]

    # ── Invoices ───────────────────────────────────────────────────────────────

    def list_invoices(self, max_results: int = 100) -> list[dict]:
        """Return a list of invoices."""
        return self.query(f"SELECT * FROM Invoice MAXRESULTS {max_results}")

    def get_invoice(self, invoice_id: str) -> dict:
        """Fetch a single invoice by ID."""
        response = requests.get(
            f"{self._base_url()}/invoice/{invoice_id}",
            headers=self._headers,
            params={"minorversion": 65},
        )
        response.raise_for_status()
        return response.json()["Invoice"]

    def create_invoice(
        self,
        customer_id: str,
        line_items: list[dict],
        extra_fields: dict | None = None,
    ) -> dict:
        """
        Create a new invoice.

        Each line item in line_items should follow the QBO Line structure.
        Minimal example:
            {
                "Amount": 150.00,
                "DetailType": "SalesItemLineDetail",
                "SalesItemLineDetail": {
                    "ItemRef": {"value": "1", "name": "Services"},
                    "Qty": 1,
                    "UnitPrice": 150.00
                }
            }
        """
        body: dict = {
            "CustomerRef": {"value": customer_id},
            "Line": line_items,
            **(extra_fields or {}),
        }
        response = requests.post(
            f"{self._base_url()}/invoice",
            headers=self._headers,
            json=body,
            params={"minorversion": 65},
        )
        response.raise_for_status()
        return response.json()["Invoice"]

    # ── Accounts (Chart of Accounts) ───────────────────────────────────────────

    def list_accounts(self, max_results: int = 100) -> list[dict]:
        """Return a list of accounts from the chart of accounts."""
        return self.query(f"SELECT * FROM Account MAXRESULTS {max_results}")

    # ── Payments ───────────────────────────────────────────────────────────────

    def list_payments(self, max_results: int = 100) -> list[dict]:
        """Return a list of payments."""
        return self.query(f"SELECT * FROM Payment MAXRESULTS {max_results}")

    def create_payment(
        self,
        customer_id: str,
        total_amount: float,
        linked_invoices: list[str] | None = None,
    ) -> dict:
        """
        Record a customer payment, optionally linked to one or more invoices.

        linked_invoices: list of invoice IDs to apply the payment to.
        """
        body: dict = {
            "CustomerRef": {"value": customer_id},
            "TotalAmt": total_amount,
        }
        if linked_invoices:
            body["Line"] = [
                {
                    "Amount": total_amount,
                    "LinkedTxn": [{"TxnId": inv_id, "TxnType": "Invoice"}],
                }
                for inv_id in linked_invoices
            ]
        response = requests.post(
            f"{self._base_url()}/payment",
            headers=self._headers,
            json=body,
            params={"minorversion": 65},
        )
        response.raise_for_status()
        return response.json()["Payment"]


# ══════════════════════════════════════════════════════════════════════════════
# Trello
# ══════════════════════════════════════════════════════════════════════════════

class TrelloClient:
    """
    Thin wrapper around the Trello REST API v1.

    Authentication: API key + user token (no OAuth flow needed for single-user scripts).

    Docs: https://developer.atlassian.com/cloud/trello/rest/
    """

    API_BASE = "https://api.trello.com/1"

    def __init__(self, api_key: str = "", token: str = "") -> None:
        self.api_key = api_key or os.environ["TRELLO_API_KEY"]
        self.token = token or os.environ["TRELLO_TOKEN"]

    # ── Generic request helper ─────────────────────────────────────────────────

    def _auth_params(self) -> dict[str, str]:
        return {"key": self.api_key, "token": self.token}

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        params = {**self._auth_params(), **kwargs.pop("params", {})}
        response = requests.request(
            method,
            f"{self.API_BASE}/{path.lstrip('/')}",
            params=params,
            **kwargs,
        )
        response.raise_for_status()
        return response.json()

    # ── Boards ─────────────────────────────────────────────────────────────────

    def list_boards(self) -> list[dict]:
        """Return all boards for the authenticated user."""
        return self._request("GET", "/members/me/boards")

    def get_board(self, board_id: str) -> dict:
        """Fetch a single board by ID."""
        return self._request("GET", f"/boards/{board_id}")

    def create_board(self, name: str, description: str = "", default_lists: bool = True) -> dict:
        """
        Create a new board.

        Set default_lists=False to start with an empty board (no To Do / Doing / Done lists).
        """
        return self._request(
            "POST",
            "/boards",
            params={
                "name": name,
                "desc": description,
                "defaultLists": str(default_lists).lower(),
            },
        )

    # ── Lists ──────────────────────────────────────────────────────────────────

    def list_lists(self, board_id: str) -> list[dict]:
        """Return all lists on a board."""
        return self._request("GET", f"/boards/{board_id}/lists")

    def create_list(self, board_id: str, name: str, position: str = "bottom") -> dict:
        """
        Create a new list on a board.

        position: "top", "bottom", or a positive integer.
        """
        return self._request(
            "POST",
            "/lists",
            params={"name": name, "idBoard": board_id, "pos": position},
        )

    def archive_list(self, list_id: str) -> dict:
        """Archive (close) a list."""
        return self._request("PUT", f"/lists/{list_id}/closed", params={"value": "true"})

    # ── Cards ──────────────────────────────────────────────────────────────────

    def list_cards(self, board_id: str) -> list[dict]:
        """Return all cards on a board."""
        return self._request("GET", f"/boards/{board_id}/cards")

    def list_cards_in_list(self, list_id: str) -> list[dict]:
        """Return all cards in a specific list."""
        return self._request("GET", f"/lists/{list_id}/cards")

    def get_card(self, card_id: str) -> dict:
        """Fetch a single card by ID."""
        return self._request("GET", f"/cards/{card_id}")

    def create_card(
        self,
        list_id: str,
        name: str,
        description: str = "",
        due: str | None = None,
        label_ids: list[str] | None = None,
        member_ids: list[str] | None = None,
        position: str = "bottom",
    ) -> dict:
        """
        Create a new card in a list.

        due:       ISO 8601 datetime string, e.g. "2024-12-31T23:59:59.000Z"
        label_ids: list of Trello label IDs to attach
        member_ids: list of Trello member IDs to assign
        position:  "top", "bottom", or a positive integer
        """
        params: dict = {
            "idList": list_id,
            "name": name,
            "desc": description,
            "pos": position,
        }
        if due:
            params["due"] = due
        if label_ids:
            params["idLabels"] = ",".join(label_ids)
        if member_ids:
            params["idMembers"] = ",".join(member_ids)
        return self._request("POST", "/cards", params=params)

    def update_card(self, card_id: str, **fields: Any) -> dict:
        """
        Update any fields on a card.

        Common fields: name, desc, due, closed (bool), idList, pos.
        Example:
            client.update_card("abc123", name="New title", closed=True)
        """
        return self._request("PUT", f"/cards/{card_id}", params=fields)

    def move_card(self, card_id: str, list_id: str) -> dict:
        """Move a card to a different list."""
        return self.update_card(card_id, idList=list_id)

    def archive_card(self, card_id: str) -> dict:
        """Archive (close) a card."""
        return self.update_card(card_id, closed=True)

    def delete_card(self, card_id: str) -> dict:
        """Permanently delete a card."""
        return self._request("DELETE", f"/cards/{card_id}")

    def add_comment(self, card_id: str, text: str) -> dict:
        """Post a comment on a card."""
        return self._request("POST", f"/cards/{card_id}/actions/comments", params={"text": text})

    # ── Labels ─────────────────────────────────────────────────────────────────

    def list_labels(self, board_id: str) -> list[dict]:
        """Return all labels defined on a board."""
        return self._request("GET", f"/boards/{board_id}/labels")

    def create_label(self, board_id: str, name: str, color: str) -> dict:
        """
        Create a label on a board.

        color options: "red", "orange", "yellow", "green", "blue", "purple",
                       "pink", "sky", "lime", "black", or "" for no color.
        """
        return self._request(
            "POST",
            "/labels",
            params={"name": name, "color": color, "idBoard": board_id},
        )

    # ── Members ────────────────────────────────────────────────────────────────

    def get_member(self, username_or_id: str = "me") -> dict:
        """Fetch a Trello member profile. Defaults to the authenticated user."""
        return self._request("GET", f"/members/{username_or_id}")

    def list_board_members(self, board_id: str) -> list[dict]:
        """Return all members of a board."""
        return self._request("GET", f"/boards/{board_id}/members")


# ══════════════════════════════════════════════════════════════════════════════
# Demo — runs when executed directly
# ══════════════════════════════════════════════════════════════════════════════

def _demo_zoho() -> None:
    print("\n── Zoho CRM ──────────────────────────────────────────")
    client = ZohoCRMClient()
    contacts = client.list_contacts(per_page=5)
    print(f"  Fetched {len(contacts)} contact(s) (showing up to 5):")
    for c in contacts:
        print(f"    • {c.get('Full_Name', 'N/A')}  ({c.get('Email', 'no email')})")


def _demo_quickbooks() -> None:
    print("\n── QuickBooks Online ─────────────────────────────────")
    client = QuickBooksClient()
    customers = client.list_customers(max_results=5)
    print(f"  Fetched {len(customers)} customer(s) (showing up to 5):")
    for c in customers:
        print(f"    • [{c['Id']}] {c.get('DisplayName', 'N/A')}")


def _demo_trello() -> None:
    print("\n── Trello ────────────────────────────────────────────")
    client = TrelloClient()
    boards = client.list_boards()
    print(f"  Found {len(boards)} board(s):")
    for board in boards[:5]:
        lists = client.list_lists(board["id"])
        print(f"    • {board['name']}  ({len(lists)} list(s))")
        for lst in lists[:3]:
            cards = client.list_cards_in_list(lst["id"])
            print(f"        – {lst['name']}: {len(cards)} card(s)")


if __name__ == "__main__":
    print("Running API integration demos …")
    print("(Make sure your .env file is filled in before running.)\n")

    try:
        _demo_zoho()
    except Exception as exc:
        print(f"  Zoho error: {exc}")

    try:
        _demo_quickbooks()
    except Exception as exc:
        print(f"  QuickBooks error: {exc}")

    try:
        _demo_trello()
    except Exception as exc:
        print(f"  Trello error: {exc}")

    print("\nDone.")
