import httpx
from typing import Optional
from models import Paper, Author

class CrossRefService:
    BASE_URL = "https://api.crossref.org/works"

    async def get_paper_details(self, doi: str) -> Optional[Paper]:
        async with httpx.AsyncClient() as client:
            try:
                print(f"DEBUG: Requesting {self.BASE_URL}/{doi}")
                response = await client.get(f"{self.BASE_URL}/{doi}")
                print(f"DEBUG: Status Code: {response.status_code}")
                if response.status_code == 200:
                    data = response.json()["message"]
                    # print(f"DEBUG: Raw Data: {data}")
                    
                    authors = [
                        Author(name=f"{a.get('given', '')} {a.get('family', '')}".strip()) 
                        for a in data.get("author", [])
                    ]
                    
                    return Paper(
                        id=doi,
                        title=data.get("title", [""])[0],
                        authors=authors,
                        journal=data.get("container-title", [""])[0] if data.get("container-title") else None,
                        year=data.get("published-print", {}).get("date-parts", [[None]])[0][0],
                        citation_count=data.get("is-referenced-by-count", 0),
                        url=data.get("URL"),
                        is_published=True
                    )
            except Exception as e:
                print(f"Error fetching CrossRef data: {repr(e)}")
                return None
    async def search_by_title(self, title: str) -> Optional[Paper]:
        # Basic cleanup
        clean_title = title.strip()
        if not clean_title:
            return None
            
        async with httpx.AsyncClient() as client:
            try:
                params = {
                    "query.title": clean_title,
                    "rows": 1,
                    "select": "DOI,title,author,container-title,published-print,is-referenced-by-count,URL"
                }
                # print(f"DEBUG: CrossRef Title Search: {clean_title}")
                response = await client.get(self.BASE_URL, params=params)
                
                if response.status_code == 200:
                    items = response.json().get("message", {}).get("items", [])
                    if items:
                        data = items[0]
                        
                        # Basic validation: Check if title is somewhat similar?
                        # For now, we trust the top result but could add fuzzy matching later.
                        
                        authors = [
                            Author(name=f"{a.get('given', '')} {a.get('family', '')}".strip()) 
                            for a in data.get("author", [])
                        ]
                        
                        return Paper(
                            id=data.get("DOI"),
                            title=data.get("title", [""])[0],
                            authors=authors,
                            journal=data.get("container-title", [""])[0] if data.get("container-title") else None,
                            year=data.get("published-print", {}).get("date-parts", [[None]])[0][0],
                            citation_count=data.get("is-referenced-by-count", 0),
                            url=data.get("URL"),
                            is_published=True
                        )
            except Exception as e:
                print(f"Error searching CrossRef by title: {repr(e)}")
            
        return None

    async def search_works(self, query: str) -> list[Paper]:
        async with httpx.AsyncClient() as client:
            try:
                # Add mailto for politeness (standard best practice for CrossRef)
                params = {
                    "query": query,
                    "rows": 20,
                    "select": "DOI,title,author,container-title,published-print,is-referenced-by-count,URL"
                }
                print(f"DEBUG: Searching CrossRef with params: {params}")
                response = await client.get(self.BASE_URL, params=params)
                print(f"DEBUG: Search Status: {response.status_code}")
                if response.status_code == 200:
                    items = response.json().get("message", {}).get("items", [])
                    papers = []
                    for data in items:
                        authors = [
                            Author(name=f"{a.get('given', '')} {a.get('family', '')}".strip()) 
                            for a in data.get("author", [])
                        ]
                        
                        papers.append(Paper(
                            id=data.get("DOI"),
                            title=data.get("title", [""])[0],
                            authors=authors,
                            journal=data.get("container-title", [""])[0] if data.get("container-title") else None,
                            year=data.get("published-print", {}).get("date-parts", [[None]])[0][0],
                            citation_count=data.get("is-referenced-by-count", 0),
                            url=data.get("URL"),
                            is_published=True
                        ))
                    return papers
            except Exception as e:
                print(f"Error searching CrossRef: {e}")
                return []
        return []
