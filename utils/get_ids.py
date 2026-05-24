import asyncio
from core.engine import Engine

urls = [
#    "https://docs.google.com/forms/d/e/1FAIpQLScTnvT4kOt-rEq6ufMXxPVVPCjchiVUw2AcQD9efr9yJe8pUA/viewform", # L1 URL
#    "https://docs.google.com/forms/d/e/1FAIpQLSeekmvzzYLJdUoj1gBN24BUyoZ9wsOO5FAlO0F-4B2a887L2A/viewform", # L2 URL
#    "https://docs.google.com/forms/d/e/1FAIpQLScrCB40_tIGXUsRQYPfu82tgQSv8-tCUiRwJqK5gacSsxmVNQ/viewform",  # L3 URL
    "https://docs.google.com/forms/d/e/1FAIpQLScBy5_B9eQXE_iB-1lyL7VTWx9vBHUSaQPaCMFa4lm-CoH22g/viewform"
]

for url in urls:
    engine = Engine(url)
    form = engine.parse_form()
    print(f"\n=== FORM: {form.title} ===")
    for field in form.fields:
        print(f'"{field.entry_id}": "JAWABAN",  # {field.title} ({field.field_type})')
