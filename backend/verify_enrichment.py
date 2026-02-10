import urllib.request
import urllib.parse
import json

def verify_enrichment():
    doi = '10.1038/nature23307'
    # Double Encode
    encoded_doi = urllib.parse.quote(urllib.parse.quote(doi, safe=''), safe='')
    url = f'http://localhost:8081/citations/{encoded_doi}?start=0&pages=1'
    
    print(f"Requesting: {url}")
    try:
        res = urllib.request.urlopen(url).read().decode('utf-8')
        data = json.loads(res)
        results = data.get('citing_papers', [])
        
        print(f"Fetched {len(results)} results.")
        
        enriched_count = 0
        for p in results:
            # Check for DOI-like ID (starts with 10.) vs random ID
            pid = p.get('id', '')
            if pid.startswith('10.'):
                enriched_count += 1
                print(f"[ENRICHED] {pid} - {p.get('title')[:30]}...")
            else:
                print(f"[RAW] {pid} - {p.get('title')[:30]}...")
                
        print(f"Total Enriched: {enriched_count}/{len(results)}")
        
        if enriched_count > 0:
            print("SUCCESS: Enrichment logic is working.")
        else:
            print("WARNING: No results were enriched. Check debug logs.")

    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    verify_enrichment()
