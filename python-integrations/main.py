import sys
import json
import time

sys.path.insert(0, "python-integrations")
from dotenv import load_dotenv

load_dotenv("python-integrations/.env")
from api_integrations import ZohoCRMClient, QuickBooksClient, TrelloClient

print("=" * 55)
print("  CRM-to-Accounting Integration - Meals for All POC")
print("=" * 55)

# ── STEP 1: Auto-fetch latest quote from Zoho ─────────
print("\n[1/4] Fetching latest quote from Zoho CRM...")
zoho = ZohoCRMClient()
response = zoho._request(
    "GET",
    "Quotes",
    params={"sort_by": "Created_Time", "sort_order": "desc", "per_page": 1},
)
quote = response["data"][0]
print("      Quote:", quote["Subject"])
print("      Total: $", quote["Grand_Total"])

clean_quote = {
    "quote_id": quote["id"],
    "subject": quote["Subject"],
    "stage": quote["Quote_Stage"],
    "grand_total": quote["Grand_Total"],
    "contact_name": quote["Contact_Name"]["name"]
    if quote.get("Contact_Name")
    else "N/A",
    "account_name": quote["Account_Name"]["name"]
    if quote.get("Account_Name")
    else "N/A",
    "created_time": quote["Created_Time"],
    "line_items": [
        {
            "product_name": item["product"]["name"],
            "quantity": item["quantity"],
            "unit_price": item["unit_price"],
            "total": item["total"],
        }
        for item in quote["Product_Details"]
    ],
}
with open("python-integrations/quote_data.json", "w") as f:
    json.dump(clean_quote, f, indent=2)
print("      Quote data saved to Replit.")

# ── STEP 2: Create invoice from Zoho directly ─────────
print("\n[2/4] Creating QuickBooks invoice from Zoho CRM...")
qbo = QuickBooksClient()
unique_name = "Meals for All - " + str(int(time.time()))
customer = qbo.create_customer(display_name=unique_name)
line_items = [
    {
        "Amount": item["total"],
        "DetailType": "SalesItemLineDetail",
        "SalesItemLineDetail": {
            "ItemRef": {"value": "1"},
            "Qty": item["quantity"],
            "UnitPrice": item["unit_price"],
        },
    }
    for item in quote["Product_Details"]
]
invoice = qbo.create_invoice(customer_id=customer["Id"], line_items=line_items)
print("      Invoice ID:", invoice["Id"], "| Amount: $", invoice["TotalAmt"])
print("      Connection verified: Zoho CRM -> QuickBooks Online")
print("      Connection verified: Replit -> QuickBooks Online")

with open("python-integrations/invoice_data.json", "w") as f:
    json.dump(
        {
            "invoice_id": invoice["Id"],
            "amount": invoice["TotalAmt"],
            "customer": invoice["CustomerRef"]["name"],
            "quote_subject": clean_quote["subject"],
        },
        f,
        indent=2,
    )

# ── STEP 3: Create Trello card ─────────────────────────
print("\n[3/4] Creating Trello card...")
trello = TrelloClient()
boards = trello.list_boards()
target_board = next((b for b in boards if "Meals" in b["name"]), None)
lists = trello.list_lists(target_board["id"])
target_list = next((l for l in lists if "Invoice" in l["name"]), lists[0])
card = trello.create_card(
    list_id=target_list["id"],
    name="Invoice #" + str(invoice["Id"]) + " - " + clean_quote["subject"],
    description=(
        "Quote: "
        + clean_quote["subject"]
        + "\n"
        + "Amount: $"
        + str(invoice["TotalAmt"])
        + "\n"
        + "Customer: "
        + invoice["CustomerRef"]["name"]
        + "\n"
        + "Status: Invoice Created in QuickBooks"
    ),
)
print("      Card:", card["name"])
print("      URL:", card["url"])

# ── SUMMARY ───────────────────────────────────────────
print("\n" + "=" * 55)
print("  PIPELINE COMPLETE")
print("=" * 55)
print("  Zoho Quote:    ", clean_quote["subject"])
print("  QBO Invoice:   #" + str(invoice["Id"]), "| $", invoice["TotalAmt"])
print("  Trello Card:   ", card["name"])
print("  Amount:        $", clean_quote["grand_total"])
print("=" * 55)
