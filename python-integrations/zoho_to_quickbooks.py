import sys
import time

sys.path.insert(0, "python-integrations")
from dotenv import load_dotenv

load_dotenv("python-integrations/.env")
from api_integrations import ZohoCRMClient, QuickBooksClient

# ── Pull quote DIRECTLY from Zoho ─────────────────────
print("Pulling quote directly from Zoho CRM...")
zoho = ZohoCRMClient()
quote_id = "7472573000000691085"
raw = zoho._request("GET", "Quotes", endpoint=quote_id)
quote = raw["data"][0]

print("Quote:", quote["Subject"])
print("Total: $", quote["Grand_Total"])

# ── Connect to QuickBooks ──────────────────────────────
qbo = QuickBooksClient()

# ── Create customer ────────────────────────────────────
print("\nCreating customer in QuickBooks...")
unique_name = "Zoho Direct - " + str(int(time.time()))
customer = qbo.create_customer(display_name=unique_name)
customer_id = customer["Id"]
print("Customer created:", customer["DisplayName"])

# ── Build line items from Zoho data directly ───────────
line_items = []
for item in quote["Product_Details"]:
    line_items.append(
        {
            "Amount": item["total"],
            "DetailType": "SalesItemLineDetail",
            "SalesItemLineDetail": {
                "ItemRef": {"value": "1"},
                "Qty": item["quantity"],
                "UnitPrice": item["unit_price"],
            },
        }
    )

# ── Create invoice directly from Zoho data ─────────────
print("\nCreating invoice in QuickBooks from Zoho data...")
invoice = qbo.create_invoice(customer_id=customer_id, line_items=line_items)

print("Invoice created successfully!")
print("Invoice ID:", invoice["Id"])
print("Amount: $", invoice["TotalAmt"])
print("Customer:", invoice["CustomerRef"]["name"])
print("\nDone - Invoice created directly from Zoho CRM.")
