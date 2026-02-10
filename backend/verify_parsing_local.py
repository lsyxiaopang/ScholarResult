import os
from bs4 import BeautifulSoup
import re

# Mock classes
class Author:
    def __init__(self, name, id=None, affiliation=None):
        self.name = name
        self.id = id
        self.affiliation = affiliation
    def __repr__(self):
        return f"Author({self.name})"

class Paper:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)
    def dict(self):
        return self.__dict__
    def __repr__(self):
        return f"Paper(title={self.title}, journal={self.journal})"

CACHE_DIR = "data/cache"
DETAILS_FILE = os.path.join(CACHE_DIR, "debug_citations_last.html")

def verify():
    if not os.path.exists(DETAILS_FILE):
        print(f"File not found: {DETAILS_FILE}")
        return

    print(f"Reading {DETAILS_FILE}...")
    with open(DETAILS_FILE, "r", encoding="utf-8") as f:
        html = f.read()

    soup = BeautifulSoup(html, 'html.parser')
    
    # Selector check
    selector = 'div.gs_r.gs_or.gs_scl'
    gs_rs = soup.select(selector)
    print(f"Found {len(gs_rs)} items with selector '{selector}'")
    
    if not gs_rs:
        print("TRYING ALTERNATIVE SELECTORS...")
        alt_1 = 'div.gs_r'
        print(f"div.gs_r count: {len(soup.select(alt_1))}")
        alt_2 = 'div.gs_or'
        print(f"div.gs_or count: {len(soup.select(alt_2))}")
        return

    for i, item in enumerate(gs_rs):
        print(f"\n--- Item {i+1} ---")
        try:
            title_elem = item.select_one('h3.gs_rt a') or item.select_one('h3.gs_rt')
            title = title_elem.get_text(strip=True) if title_elem else "Unknown"
            print(f"Title: {title}")
            
            meta = item.select_one('div.gs_a')
            if meta:
                print(f"Meta text: {meta.get_text()}")
            
            # Author Parsing Logic
            authors = []
            journal = "Unknown"
            year = None
            
            if meta:
                meta_text = meta.get_text()
                clean_meta = re.sub(r'[–—]', '-', meta_text)
                parts = clean_meta.split('-')
                
                # Authors
                author_text = parts[0].strip()
                author_names = [n.strip() for n in author_text.split(',') if n.strip() and n.strip() != '…']
                print(f"Parsed Authors: {author_names}")
                
                # Journal/Year
                if len(parts) >= 2:
                    middle_part = parts[1].strip()
                    year_match = re.search(r'\b(19|20)\d{2}\b', middle_part)
                    if year_match:
                        year = int(year_match.group(0))
                        journal = middle_part.replace(str(year), "").strip(', ')
                    else:
                        journal = middle_part
                print(f"Parsed Journal: {journal}, Year: {year}")

        except Exception as e:
            print(f"Error parsing item: {e}")

if __name__ == "__main__":
    verify()
