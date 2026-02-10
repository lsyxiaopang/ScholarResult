import asyncio
from scholar_service import ScholarService
from models import Paper
import json

async def verify():
    service = ScholarService()
    query = "Optical sorting: past, present and future"
    print(f"Searching for: {query}")
    
    # 1. Search for the target paper
    search_results = []
    print("Running Search Generator...")
    async for event in service.search_papers_generator(query):
        if event['event'] == 'result':
            search_results.append(Paper(**event['data']['paper']))
        if len(search_results) > 0: 
            break # Just need one
    
    if not search_results:
        print("Target paper not found.")
        service.shutdown()
        return

    target_paper = search_results[0]
    print(f"Found Target Paper: {target_paper.title}")
    print(f"ID/URL: {target_paper.id}")
    
    # 2. Get Citations
    print("Fetching citations...")
    # direct call to service.get_citations (not generator, but we can verify the logic)
    # Actually, main.py uses generator. Let's use the generator to be exact.
    
    citations = []
    async for event in service.get_citations_generator(target_paper.id, start=0, max_pages=1):
        print(f"EVENT: {event['event']} - {event.get('data', {}).get('message', '')}")
        if event['event'] == 'result':
            citations.append(event['data']['paper'])
    
    if not citations:
        print("No citations found.")
    else:
        first_citing = citations[0]
        print("\n--- First Citing Paper Full Info ---")
        print(json.dumps(first_citing, indent=2, ensure_ascii=False))

    service.shutdown()

if __name__ == "__main__":
    asyncio.run(verify())
