import sys
import json

sys.path.insert(0, "python-integrations")
from dotenv import load_dotenv

load_dotenv("python-integrations/.env")
from api_integrations import TrelloClient

# Load invoice data
with open("python-integrations/invoice_data.json", "r") as f:
    invoice = json.load(f)

print("Loaded invoice:", invoice["invoice_id"])
print("Amount: $", invoice["amount"])
print("Customer:", invoice["customer"])

# Connect to Trello
client = TrelloClient()

# Find the Meals for All POC board
print("\nFinding Meals for All board...")
boards = client.list_boards()
target_board = None
for board in boards:
    if "Meals" in board["name"]:
        target_board = board
        break

if not target_board:
    print("Board not found!")
    sys.exit(1)

print("Found board:", target_board["name"])

# Find the Invoices list
print("\nFinding Invoices list...")
lists = client.list_lists(target_board["id"])
target_list = None
for lst in lists:
    if "Invoice" in lst["name"]:
        target_list = lst
        break

if not target_list:
    print("Invoices list not found - using first list")
    target_list = lists[0]

print("Found list:", target_list["name"])

# Create Trello card
print("\nCreating Trello card...")
card_name = "Invoice #" + str(invoice["invoice_id"]) + " - " + invoice["customer"]
card_desc = (
    "Quote: "
    + invoice["quote_subject"]
    + "\n"
    + "Amount: $"
    + str(invoice["amount"])
    + "\n"
    + "Customer: "
    + invoice["customer"]
    + "\n"
    + "Status: Invoice Created in QuickBooks"
)

card = client.create_card(
    list_id=target_list["id"], name=card_name, description=card_desc
)

print("Card created successfully!")
print("Card name:", card["name"])
print("Card URL:", card["url"])
