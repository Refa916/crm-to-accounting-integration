import sys
import json
import time

sys.path.insert(0, "python-integrations")
from dotenv import load_dotenv

load_dotenv("python-integrations/.env")
from api_integrations import ZohoCRMClient, QuickBooksClient, TrelloClient

print("=" * 55)
print("  CRM-to-Accounting Integration — Meals for All POC")
print("=" * 55)

# ── STEP 1: Pull quote from Zoho ──────────────────────
print("\n[1/4] Pulling quote from Zoho CRM...")
zoho = ZohoCRMClient()
quote_id = "7472573000000691085"
raw = zoho._request("GET", "Quotes", endpoint=quote_id)
quote = raw["data"][0]
print("      Quote:", quote["Subject"])
print("      Total: $", quote["Grand_Total"])

# Save to Replit
clean_quote = {
    "quote_id": quote["id"],
    "subject": quote["Subject"],
    "stage": quote["Quote_Stage"],
    "grand_total": quote["Grand_Total"],
    "contact_name": quote["Contact_Name"]["name"],
    "account_name": quote["Account_Name"]["name"],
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
print("\n[2/4] Creating QuickBooks invoice from Zoho directly...")
qbo = QuickBooksClient()
unique_name_zoho = "Zoho Direct - " + str(int(time.time()))
customer_zoho = qbo.create_customer(display_name=unique_name_zoho)
line_items_zoho = [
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
invoice_zoho = qbo.create_invoice(
    customer_id=customer_zoho["Id"], line_items=line_items_zoho
)
print("      Invoice ID:", invoice_zoho["Id"], "| Amount: $", invoice_zoho["TotalAmt"])
print("      Path: Zoho CRM -> QuickBooks Online")

# ── STEP 3: Create invoice from Replit directly ────────
print("\n[3/4] Creating QuickBooks invoice from Replit...")
unique_name_replit = "Replit Direct - " + str(int(time.time()))
customer_replit = qbo.create_customer(display_name=unique_name_replit)
line_items_replit = [
    {
        "Amount": item["total"],
        "DetailType": "SalesItemLineDetail",
        "SalesItemLineDetail": {
            "ItemRef": {"value": "1"},
            "Qty": item["quantity"],
            "UnitPrice": item["unit_price"],
        },
    }
    for item in clean_quote["line_items"]
]
invoice_replit = qbo.create_invoice(
    customer_id=customer_replit["Id"], line_items=line_items_replit
)
print(
    "      Invoice ID:", invoice_replit["Id"], "| Amount: $", invoice_replit["TotalAmt"]
)
print("      Path: Replit -> QuickBooks Online")

# Save invoice data for Trello
with open("python-integrations/invoice_data.json", "w") as f:
    json.dump(
        {
            "invoice_id": invoice_replit["Id"],
            "amount": invoice_replit["TotalAmt"],
            "customer": invoice_replit["CustomerRef"]["name"],
            "quote_subject": clean_quote["subject"],
        },
        f,
        indent=2,
    )

# ── STEP 4: Create Trello card ─────────────────────────
print("\n[4/4] Creating Trello card...")
trello = TrelloClient()
boards = trello.list_boards()
target_board = next((b for b in boards if "Meals" in b["name"]), None)
if target_board is None:
    available = [b["name"] for b in boards]
    raise ValueError(
        f"No Trello board with 'Meals' in its name was found. "
        f"Available boards: {available}"
    )
lists = trello.list_lists(target_board["id"])
target_list = next((l for l in lists if "Invoice" in l["name"]), lists[0])

card = trello.create_card(
    list_id=target_list["id"],
    name="Invoice #"
    + str(invoice_replit["Id"])
    + " - "
    + invoice_replit["CustomerRef"]["name"],
    description=(
        "Quote: "
        + clean_quote["subject"]
        + "\n"
        + "Amount: $"
        + str(invoice_replit["TotalAmt"])
        + "\n"
        + "Customer: "
        + invoice_replit["CustomerRef"]["name"]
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
print("  Zoho Quote:       ", clean_quote["subject"])
print("  QBO Invoice (Zoho path):  #" + str(invoice_zoho["Id"]))
print("  QBO Invoice (Replit path): #" + str(invoice_replit["Id"]))
print("  Trello Card:      ", card["name"])
print("  Amount:           $", clean_quote["grand_total"])
print("=" * 55)
