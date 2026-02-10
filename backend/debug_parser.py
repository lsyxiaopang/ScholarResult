from bs4 import BeautifulSoup
from models import Paper, Author
import os
import re

# Same parsing logic as in scholar_service.py, isolated for testing
# def parse_html(html_path):
#     print(f"Loading {html_path}...")
#     with open(html_path, 'r', encoding='utf-8') as f:
#         soup = BeautifulSoup(f.read(), 'html.parser')
    
#     gs_rs = soup.select('div.gs_r.gs_or.gs_scl')
#     print(f"Found {len(gs_rs)} items.")
    
#     for item in gs_rs: # Just print first few
#         try:
#             title_elem = item.select_one('h3.gs_rt a') or item.select_one('h3.gs_rt')
#             title = title_elem.get_text(strip=True) if title_elem else "Unknown"
            
#             # Journal / Year Parsing
#             meta = item.select_one('div.gs_a')
#             journal = "Unknown"
#             year = None
#             if meta:
#                 meta_text = meta.get_text()
#                 # Clean dashes
#                 clean_meta = re.sub(r'[–—]', '-', meta_text)
#                 parts = clean_meta.split('-')
#                 if len(parts) >= 2:
#                     middle_part = parts[1].strip()
#                     year_match = re.search(r'\b(19|20)\d{2}\b', middle_part)
#                     if year_match:
#                         year = int(year_match.group(0))
#                         journal = middle_part.replace(str(year), "").strip(', ')
#                     else:
#                         journal = middle_part
            
#             # Abstract Parsing
#             abstract = None
#             rs_elem = item.select_one('div.gs_rs')
#             if rs_elem:
#                 # Try validation: is there a better element?
#                 abstract = rs_elem.get_text()
#                 if abstract.startswith("ABSTRACT"):
#                     abstract = abstract[8:].strip()
                
#                 # Check if it ends with ellipsis
#                 if abstract.strip().endswith("…") or abstract.strip().endswith("..."):
#                     print(f"  [WARN] Abstract for '{title[:20]}' is truncated.")

#             # Citation Count Parsing
#             citation_count = 0
#             c_links = item.select('a')
#             for link in c_links:
#                 txt = link.get_text()
#                 if "Cited by" in txt:
#                     try:
#                         citation_count = int(txt.split("Cited by")[-1].strip())
#                         break
#                     except: pass
            
#             print(f"Title: {title}")
#             print(f"Journal: {journal}")
#             print(f"Year: {year}")
#             print(f"Citations: {citation_count}")
#             print(f"Abstract: {abstract[:100]}..." if abstract else "No Abstract")
#             print("-" * 40)
            
#         except Exception as e:
#             print(f"Error parsing item: {e}")

CACHE_DIR = "data/cache" # Assuming CACHE_DIR is defined elsewhere or needs to be defined here for this test.

def test_citation_parsing():
    file_path = os.path.join(CACHE_DIR, "debug_citations_last.html")
    if not os.path.exists(file_path):
        print(f"File not found: {file_path}")
        return

    with open(file_path, "r", encoding="utf-8") as f:
        html = f.read()

    soup = BeautifulSoup(html, 'html.parser')
    gs_rs = soup.select('div.gs_r.gs_or.gs_scl')
    print(f"Found {len(gs_rs)} items.")

    for i, item in enumerate(gs_rs):
        print(f"--- Item {i} ---")
        try:
            title_elem = item.select_one('h3.gs_rt a') or item.select_one('h3.gs_rt')
            # title = title_elem.get_text(strip=True) if title_elem else "Unknown" # Potential error source
            
            if title_elem:
                title = title_elem.get_text(strip=True)
                print(f"Title: {title}")
                url = title_elem.get('href') if title_elem.name == 'a' else None
            else:
                print("Title element not found")
                title = "Unknown"
                url = None

            # Journal / Year Parsing
            meta = item.select_one('div.gs_a')
            journal = "Unknown" # Initialize journal here
            year = None # Initialize year here
            if meta:
                meta_text = meta.get_text()
                print(f"Meta: {meta_text}")
                # ... reproduce logic ...
                import re
                clean_meta = re.sub(r'[–—]', '-', meta_text)
                parts = clean_meta.split('-')
                if len(parts) >= 2:
                    middle_part = parts[1].strip()
                    year_match = re.search(r'\b(19|20)\d{2}\b', middle_part)
                    if year_match:
                        year = int(year_match.group(0))
                        journal = middle_part.replace(str(year), "").strip(', ')
                        print(f"Year: {year}")
                        print(f"Journal: {journal}") # Print journal here
                    else:
                        journal = middle_part
                        print("Year not found in meta")
                        print(f"Journal: {journal}") # Print journal here
            else:
                print("Meta div not found")

            # Abstract Parsing
            abstract = None
            rs_elem = item.select_one('div.gs_rs')
            if rs_elem:
                # Try validation: is there a better element?
                abstract = rs_elem.get_text()
                if abstract.startswith("ABSTRACT"):
                    abstract = abstract[8:].strip()
                
                # Check if it ends with ellipsis
                if abstract.strip().endswith("…") or abstract.strip().endswith("..."):
                    print(f"  [WARN] Abstract for '{title[:20]}' is truncated.")

            # Citation Count Parsing
            citation_count = 0
            c_links = item.select('a')
            for link in c_links:
                txt = link.get_text()
                if "Cited by" in txt:
                    try:
                        citation_count = int(txt.split("Cited by")[-1].strip())
                        break
                    except: pass
            
            print(f"Title: {title}")
            print(f"Journal: {journal}")
            print(f"Year: {year}")
            print(f"Citations: {citation_count}")
            print(f"Abstract: {abstract[:100]}..." if abstract else "No Abstract")
            print("-" * 40)
            
        except Exception as e:
            print(f"Error parsing item: {e}")

if __name__ == "__main__":
    test_citation_parsing()
