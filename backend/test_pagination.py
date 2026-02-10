import urllib.request
import urllib.parse
import json
import sys

def verify_pagination():
    doi = '10.1038/nature23307'
    encoded_doi = urllib.parse.quote(urllib.parse.quote(doi, safe=''), safe='')
    url = f'http://localhost:8081/citations/{encoded_doi}?start=10&pages=1'
    
    print(f"Requesting: {url}")
    try:
        res = urllib.request.urlopen(url).read().decode('utf-8')
        print("Response received.")
        # print(res) # Debug
        
        data = json.loads(res)
        count = data.get('total_scraped')
        results = data.get('citing_papers', [])
        pages_len = len(results)
        warning = data.get('warning')
        
        print(f"Count: {count}")
        print(f"Results Fetched: {pages_len}")
        print(f"Warning: {warning}")
        
        if count >= 10 and pages_len > 0:
            print("SUCCESS: Pagination returned results.")
        else:
            print("FAILURE: Unexpected counts.")

    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    verify_pagination()
