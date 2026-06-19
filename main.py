import requests
from bs4 import BeautifulSoup
import os
import time
from urllib.parse import urljoin, unquote

# --- CONFIGURATION ---
BASE_URL = "https://wiki.tacobunny.org/doku.php"
TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJkb2t1d2lraSIsInN1YiI6ImNoYXJsaWUiLCJpYXQiOjE3NjQxMjI0MzF9.9L52+Pv4CMoMr0hkFJo4EhRHlnE84NTtDc22scVZ/x0="
OUTPUT_FOLDER = "sanamaro_complete_dump"

# 1. The Root Namespace
ROOT_NAMESPACE = "sanamaro"

# 2. The Sub-Namespaces
SUB_NAMESPACES = [
    "sanamaro:characters",
    "sanamaro:factions",
    "sanamaro:locations",
    "sanamaro:sessions"
]

# We combine them for the loop
ALL_TARGETS = [ROOT_NAMESPACE] + SUB_NAMESPACES
# ---------------------

def main():
    session = requests.Session()
    session.headers.update({
        "Authorization": f"Bearer {TOKEN}",
        "User-Agent": "NotebookLM-Scraper/Final"
    })

    if not os.path.exists(OUTPUT_FOLDER):
        os.makedirs(OUTPUT_FOLDER)

    print(f"Starting Download for {len(ALL_TARGETS)} namespaces.\n")

    for namespace in ALL_TARGETS:
        print(f"📂 Processing: {namespace}...")
        
        search_url = f"{BASE_URL}?do=search&q=@{namespace}"
        try:
            r = session.get(search_url)
            r.raise_for_status()
        except Exception as e:
            print(f"   ❌ Error searching {namespace}: {e}")
            continue

        soup = BeautifulSoup(r.text, 'html.parser')
        results_area = soup.find('div', {'id': 'dokuwiki__content'}) or soup
        
        links_to_process = []
        
        for a in results_area.find_all('a', href=True):
            href = a['href']
            if 'do=' in href or '#' in href: continue
            
            # Decode URL (handle %3A)
            decoded_href = unquote(href)

            # 1. Basic Check: Is it in the current namespace we are scanning?
            if namespace not in decoded_href: continue

            # 2. SMART FILTER (De-duplication)
            # If we are scanning the ROOT ('sanamaro'), skip files that belong to the sub-folders
            # (because those sub-folders have their own dedicated files coming up)
            if namespace == ROOT_NAMESPACE:
                is_sub_item = False
                for sub in SUB_NAMESPACES:
                    if sub in decoded_href:
                        is_sub_item = True
                        break
                if is_sub_item:
                    continue

            full_url = urljoin(BASE_URL, href)
            
            if full_url not in [x[0] for x in links_to_process]:
                title = a.get_text(strip=True)
                links_to_process.append((full_url, title))

        print(f"   Found {len(links_to_process)} unique pages. Merging...")

        # Create File
        safe_filename = namespace.replace(':', '_') + ".txt"
        output_path = os.path.join(OUTPUT_FOLDER, safe_filename)

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(f"WIKI EXPORT: {namespace}\n")
            f.write(f"Contains {len(links_to_process)} articles.\n")
            f.write("="*40 + "\n\n")

            for i, (url, title) in enumerate(links_to_process):
                clean_id = url.split('/')[-1].replace('?', '').split('&')[0]
                if 'id=' in clean_id: clean_id = clean_id.split('id=')[1]
                
                if clean_id == namespace: continue 

                separator = "&" if "?" in url else "?"
                raw_url = f"{url}{separator}do=export_raw"

                try:
                    page_resp = session.get(raw_url)
                    if "<!DOCTYPE html>" in page_resp.text[:100]: continue

                    f.write(f"\n\n{'#'*40}\n")
                    f.write(f"ARTICLE TITLE: {title}\n")
                    f.write(f"ID: {clean_id}\n")
                    f.write(f"SOURCE: {url}\n")
                    f.write(f"{'#'*40}\n\n")
                    f.write(page_resp.text)
                    
                    time.sleep(0.05)
                except:
                    pass

        print(f"   ✅ Saved: {safe_filename}\n")

    print(f"Done! You have {len(ALL_TARGETS)} clean text files.")

if __name__ == "__main__":
    main()