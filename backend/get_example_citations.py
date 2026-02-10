import urllib.request
import urllib.parse
import json

def get_examples():
    doi = '10.1038/nature23307'
    encoded_doi = urllib.parse.quote(urllib.parse.quote(doi, safe=''), safe='')
    url = f'http://localhost:8081/citations/{encoded_doi}?start=0&pages=1'
    
    print(f"Requesting: {url}...")
    try:
        res = urllib.request.urlopen(url).read().decode('utf-8')
        data = json.loads(res)
        results = data.get('citing_papers', [])
        
        # Get top 3
        top_3 = results[:3]
        
        print("\n=== TOP 3 ENRICHED CITATIONS ===\n")
        print(json.dumps(top_3, indent=2))
        
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    get_examples()
