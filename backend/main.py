from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import json
import asyncio
from typing import List
from urllib.parse import unquote
from dotenv import load_dotenv

load_dotenv()

from models import SearchResponse, Paper, CitationResponse
from scholar_service import ScholarService
from crossref_service import CrossRefService

app = FastAPI(title="Reference Checker API")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify the frontend origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

scholar_service = ScholarService()
crossref_service = CrossRefService()

@app.on_event("startup")
async def startup_event():
    print("="*50)
    print("BACKEND STARTED: Google Scholar + CrossRef Mode")
    print("="*50)

@app.on_event("shutdown")
async def shutdown_event():
    print("Shutting down Application...")
    scholar_service.shutdown()

@app.get("/version")
def get_version():
    return {"version": "2.1", "mode": "scholar_plus_crossref"}

@app.get("/search", response_model=SearchResponse)
async def search_papers(q: str):
    # Check if query is a DOI (simple check: starts with 10. and has /)
    if q.strip().startswith("10.") and "/" in q:
        # Try direct DOI lookup first for exact match
        details = await crossref_service.get_paper_details(q.strip())
        if details:
             return SearchResponse(results=[details], total_results=1)

    # Use Google Scholar search for keywords
    results = await scholar_service.search_papers(q)
    return SearchResponse(results=results, total_results=len(results))

@app.get("/citations/{paper_id}", response_model=CitationResponse)
async def get_citations(paper_id: str, start: int = 0, pages: int = 1):
    paper_id = unquote(paper_id)
    
    citations = []
    end_reached = False
    warning = None
    
    # 1. Try fetching citations via service (which now handles Selenium + Pagination)
    try:
        citations, end_reached, warning = await scholar_service.get_citations(paper_id, start=start, max_pages=pages)
    except Exception as e:
        warning = f"Unexpected error: {str(e)}"

    # 1.5 Enrich citations with CrossRef data (Parallelized)
    if citations:
        print(f"DEBUG: Enriching {len(citations)} citations with CrossRef data...")
        import asyncio
        from utils import extract_doi_from_url

        async def enrich_paper(p: Paper):
            try:
                # OPTIMIZATION: Check if already enriched (retrieved from cache)
                if p.id.startswith("10.") and "/" in p.id and p.journal and "Unknown" not in p.journal:
                    # heuristic: already has DOI and valid journal -> skip
                    # print(f"DEBUG: Skipping enrichment for cached paper {p.id}")
                    return

                # Strategy A: Check if DOI is in URL
                extracted_doi = extract_doi_from_url(p.url) if p.url else None
                crossref_data = None
                
                if extracted_doi:
                    # print(f"DEBUG: Extracted DOI {extracted_doi} from {p.url}")
                    crossref_data = await crossref_service.get_paper_details(extracted_doi)
                
                # Strategy B: Fallback to Title Search
                if not crossref_data:
                    # print(f"DEBUG: Fallback to title search for '{p.title}'")
                    crossref_data = await crossref_service.search_by_title(p.title)

                if crossref_data:
                    # Merge data: Keep citation_count from Scholar as it's often better
                    p.id = crossref_data.id
                    p.authors = crossref_data.authors
                    p.journal = crossref_data.journal
                    p.year = crossref_data.year
                    p.url = crossref_data.url # Prefer official DOI URL
                    p.is_published = True
            except Exception as e:
                 print(f"Error enriching paper {p.title[:20]}...: {e}")

        # Run all enrichment tasks concurrently
        await asyncio.gather(*[enrich_paper(p) for p in citations])
        print("DEBUG: Enrichment complete.")
        
        # SAVE ENRICHED DATA BACK TO CACHE
        try:
            # We run this in background or just await it (it's sync file IO fast enough)
            scholar_service.update_cache_slice(paper_id, citations, start)
        except Exception as e:
            print(f"DEBUG: Failed to update cache: {e}")


    # 2. If no citations found via direct lookup/service, check if it's a valid DOI via CrossRef (fallback strategy)
    # Note: If start > 0, we assume the user knows the paper exists, so we might not need fallback logic as aggressively.
    if not citations and "/" in paper_id and start == 0:
        print(f"DEBUG: Checking fallback for DOI {paper_id}...")
        try:
             # Just checking existence here mainly
            details = await crossref_service.get_paper_details(paper_id)
            if details and not warning:
                 warning = "Paper found, but no citations retrieved (or blocked)."
        except:
            pass

    return CitationResponse(
        source_paper_id=paper_id,
        citing_papers=citations,
        total_scraped=len(citations),
        end_reached=end_reached,
        warning=warning
    )


@app.get("/search/stream")
async def search_papers_stream(q: str):
    async def event_generator():
        async for event in scholar_service.search_papers_generator(q):
            yield f"event: {event['event']}\ndata: {json.dumps(event['data'])}\n\n"
    
    return StreamingResponse(event_generator(), media_type="text/event-stream")

@app.get("/citations/{paper_id}/stream")
async def get_citations_stream(paper_id: str, start: int = 0, pages: int = 1):
    paper_id = unquote(paper_id)
    
    # Define enrichment callback leveraging existing logic
    from utils import extract_doi_from_url
    
    async def enrich_paper_callback(p: Paper):
        try:
            # OPTIMIZATION: Check if already enriched
            if p.id.startswith("10.") and "/" in p.id and p.journal and "Unknown" not in p.journal:
                return

            extracted_doi = extract_doi_from_url(p.url) if p.url else None
            crossref_data = None
            
            if extracted_doi:
                crossref_data = await crossref_service.get_paper_details(extracted_doi)
            
            if not crossref_data:
                crossref_data = await crossref_service.search_by_title(p.title)

            if crossref_data:
                p.id = crossref_data.id
                p.authors = crossref_data.authors
                p.journal = crossref_data.journal
                p.year = crossref_data.year
                p.url = crossref_data.url
                p.is_published = True
        except Exception as e:
             print(f"Error enriching paper {p.title[:20]}...: {e}")

    async def event_generator():
        async for event in scholar_service.get_citations_generator(
            paper_id, start=start, max_pages=pages, enrichment_callback=enrich_paper_callback
        ):
            yield f"event: {event['event']}\ndata: {json.dumps(event['data'])}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.get("/paper/{paper_id}/details", response_model=Paper)
@app.get("/paper/{paper_id}/details", response_model=Paper)
async def get_paper_details(paper_id: str):
    paper_id = unquote(paper_id)
    print(f"DEBUG: Fetching details for {paper_id} via Scholar Search -> Enrichment...")
    
    found_paper = None
    
    # 1. Try to find via Scholar Search first (to get high citation count)
    # We consume the generator to get the first result
    try:
        async for event in scholar_service.search_papers_generator(paper_id):
            if event["event"] == "result":
                # We found a paper!
                data = event["data"]["paper"]
                found_paper = Paper(**data)
                break # Stop after first result
            if event["event"] == "done" or event["event"] == "error":
                break
    except Exception as e:
        print(f"DEBUG: Scholar search failed for details: {e}")

    # 2. Key Step: Enrichment (Merge CrossRef metadata into Scholar result)
    if found_paper:
        try:
            # Import helper or define locally. We reuse logic from stream
            from utils import extract_doi_from_url
            
            # Check if we need to enrich (if it lacks metadata)
            # Generally always enrich to get clean title/authors from CrossRef
            
            extracted_doi = extract_doi_from_url(found_paper.url) if found_paper.url else None
            crossref_data = None
            
            # Use provided ID if it looks like a DOI
            if paper_id.startswith("10.") and "/" in paper_id:
                 crossref_data = await crossref_service.get_paper_details(paper_id)
            elif extracted_doi:
                 crossref_data = await crossref_service.get_paper_details(extracted_doi)
            
            if not crossref_data:
                 crossref_data = await crossref_service.search_by_title(found_paper.title)

            if crossref_data:
                # Merge: Take the HIGHER citation count (Scholar usually higher, but fallback to CrossRef if Scholar failed/0)
                found_paper.citation_count = max(found_paper.citation_count, crossref_data.citation_count)
                
                found_paper.id = crossref_data.id
                found_paper.authors = crossref_data.authors
                found_paper.journal = crossref_data.journal
                found_paper.year = crossref_data.year
                found_paper.url = crossref_data.url
                found_paper.is_published = True
                
        except Exception as e:
            print(f"DEBUG: Enrichment failed for details: {e}")
            
        return found_paper

    # 3. Fallback: Try CrossRef directly (Low citation count, but better than nothing)
    if "/" in paper_id: 
        print("DEBUG: Fallback to direct CrossRef lookup...")
        details = await crossref_service.get_paper_details(paper_id)
        if details:
            return details
    
    raise HTTPException(status_code=404, detail="Paper not found")

@app.get("/health")
def health_check():
    return {"status": "ok"}
