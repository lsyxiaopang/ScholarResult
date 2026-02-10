import urllib.request
import json

def test_crossref_access():
    # DOI for "Chaotic dynamics..."
    doi = "10.1038/nature23307"
    import urllib.parse
    # Double encode to safely pass through FastAPI/Starlette path routing
    paper_id = urllib.parse.quote(urllib.parse.quote(doi, safe=''), safe='')
    url = f"http://localhost:8081/paper/{paper_id}/details"
    
    print(f"Testing GET {url} ...")
    try:
        req = urllib.request.Request(url, method="GET")
        req.add_header("Origin", "http://localhost:3000")
        with urllib.request.urlopen(req) as response:
            print(f"Status Code: {response.getcode()}")
            headers = response.info()
            print("Access-Control-Allow-Origin:", headers.get("Access-Control-Allow-Origin"))
            
            data = json.loads(response.read().decode())
            print("Response Data (Title):", data.get("title"))
            print("Source URL:", data.get("url"))
            
            if response.getcode() == 200 and data.get("title"):
                print("SUCCESS: Endpoint is accessible via GET and returns Data.")
            else:
                print("FAILURE: Invalid response.")
                
    except Exception as e:
        print(f"Request Failed: {e}")

if __name__ == "__main__":
    test_crossref_access()
