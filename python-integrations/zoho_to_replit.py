import sys
import json
sys.path.insert(0, 'python-integrations')
from dotenv import load_dotenv
load_dotenv('python-integrations/.env')
from api_integrations import ZohoCRMClient

# ── Pull quote from Zoho ───────────────────────────────
client = ZohoCRMClient()
quote_id = '7472573000000691085'
raw = client._request('GET', 'Quotes', endpoint=quote_id)
quote = raw['data'][0]

# ── Extract only what we need ──────────────────────────
clean_quote = {
    'quote_id': quote['id'],
    'subject': quote['Subject'],
    'stage': quote['Quote_Stage'],
    'grand_total': quote['Grand_Total'],
    'contact_name': quote['Contact_Name']['name'],
    'account_name': quote['Account_Name']['name'],
    'created_time': quote['Created_Time'],
    'line_items': [
        {
            'product_name': item['product']['name'],
            'quantity': item['quantity'],
            'unit_price': item['unit_price'],
            'total': item['total']
        }
        for item in quote['Product_Details']
    ]
}

# ── Save to a local JSON file ──────────────────────────
with open('python-integrations/quote_data.json', 'w') as f:
    json.dump(clean_quote, f, indent=2)

print("Quote saved successfully:")
print(json.dumps(clean_quote, indent=2))
