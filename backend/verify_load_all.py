import httpx
import asyncio
import json
import urllib.parse

async def verify_load_all():
    doi = "10.1038/s41467-023-41214-9"
    # Double encode as per requirement
    encoded_doi = urllib.parse.quote(urllib.parse.quote(doi, safe=''), safe='')
    print(f"Encoded DOI: {encoded_doi}")
    
    # Manual fallback just to be safe
    # encoded_doi = "10.1038%252Fs41467-023-41214-9"

    url = f"http://localhost:8081/citations/{encoded_doi}/stream?start=0&pages=-1"
    print(f"Connecting to: {url}")
    
    async with httpx.AsyncClient(timeout=300) as client: # Long timeout for load all
        try:
            async with client.stream("GET", url) as response:
                print(f"Status: {response.status_code}")
                
                paper_count = 0
                async for line in response.aiter_lines():
                    if not line.strip(): continue
                    
                    if line.startswith("event:"):
                        event_type = line.split(":", 1)[1].strip()
                    elif line.startswith("data:"):
                        data_str = line.split(":", 1)[1].strip()
                        try:
                            data = json.loads(data_str)
                            
                            if event_type == "status":
                                print(f"[STATUS] {data['message']}")
                            elif event_type == "result":
                                paper_count += 1
                                p = data['paper']
                                print(f"[RESULT #{paper_count}] {p['title'][:50]}... (Year: {p['year']})")
                            elif event_type == "error":
                                print(f"[ERROR] {data['message']}")
                            elif event_type == "done":
                                print(f"[DONE] Total Results: {data['total_results']}")
                                break
                                
                        except json.JSONDecodeError:
                            print(f"[RAW] {line}")
                            
        except Exception as e:
            print(f"Connection failed: {e}")

if __name__ == "__main__":
    # Check health first
    try:
        r = httpx.get("http://localhost:8081/version")
        print(f"Version: {r.status_code} - {r.text}")
    except Exception as e:
        print(f"Health check failed: {e}")

    asyncio.run(verify_load_all())
