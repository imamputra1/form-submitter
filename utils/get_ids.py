import argparse
import sys
from adapters.network_fetcher import GFormNetworkFetcher
from adapters.gform_parser import (
    extract_fb_public_load_data,
    map_raw_to_parsed_form,
    sanitize_fb_data,
)

# uv run python utils/get_ids.py "LINK_GFORM_ANDA" > ~/Documents/Library/Mind/Warung/testing_ids.md
def extract_ids(url: str) -> None:
    fetcher = GFormNetworkFetcher()
    try:
        html = fetcher.fetch(url)
        raw_js = extract_fb_public_load_data(html)
        raw_data = sanitize_fb_data(raw_js)
        form = map_raw_to_parsed_form(raw_data)

        print(f"\n=== FORM: {form.title} ===")
        for field in form.fields:
            print(f'"{field.entry_id}": "JAWABAN",  # {field.title} ({field.field_type})')
            
    except Exception as exc:
        print(f"\n[ERROR] Gagal memparsing form di URL: {url}")
        print(f"Detail: {exc}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Google Form Entry ID Extractor")
    parser.add_argument("urls", nargs="*", help="URL Google Form target")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    if not args.urls:
        print("Silakan masukkan URL. Contoh:")
        print("uv run python utils/get_ids.py https://docs.google.com/forms/...")
        sys.exit(1)
        
    for target_url in args.urls:
        extract_ids(target_url)
