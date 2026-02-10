import httpx
import json

async def check_details():
    doi = "10.1038/nature23307"
    encoded_doi = "10.1038%252Fnature23307" # Double encode is required for FastAPI to treat it as one segment
    
    url = f"http://localhost:8081/paper/{encoded_doi}/details"
    print(f"Fetching details from API: {url}")
    
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, timeout=60)
        
        if resp.status_code == 200:
            paper = resp.json()
            print("Paper found!")
            print(json.dumps(paper, indent=2))
            print(f"Citation Count: {paper['citation_count']}")
        else:
            print(f"Error: {resp.status_code} - {resp.text}")

if __name__ == "__main__":
    import asyncio
    asyncio.run(check_details())
