import sys
import json
import time

sys.path.insert(0, "python-integrations")
from dotenv import load_dotenv

load_dotenv("python-integrations/.env")
from api_integrations import QuickBooksClient

# Load quote data
with open("python-integrations/quote_data.json", "r") as f:
    quote = json.load(f)

print("Loaded quote:", quote["subject"])
print("Total: $", quote["grand_total"])

# Connect to QuickBooks
client = QuickBooksClient()

# Create customer
print("\nCreating customer...")
unique_name = "Meals for All - " + str(int(time.time()))
customer = client.create_customer(display_name=unique_name)
customer_id = customer["Id"]
print("Customer created:", customer["DisplayName"], "ID:", customer_id)

# Build line items
line_items = []
for item in quote["line_items"]:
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

# Create invoice
print("\nCreating invoice...")
invoice = client.create_invoice(customer_id=customer_id, line_items=line_items)
print("Invoice ID:", invoice["Id"])
print("Amount:", invoice["TotalAmt"])

# Save for Trello
with open("python-integrations/invoice_data.json", "w") as f:
    json.dump(
        {
            "invoice_id": invoice["Id"],
            "amount": invoice["TotalAmt"],
            "customer": invoice["CustomerRef"]["name"],
            "quote_subject": quote["subject"],
        },
        f,
        indent=2,
    )

print("\nDone - invoice data saved.")
