from pydantic import BaseModel
from typing import List, Optional

class Author(BaseModel):
    name: str

class Paper(BaseModel):
    id: str  # DOI or Scholar ID
    title: str
    authors: List[Author]
    journal: Optional[str] = None
    year: Optional[int] = None
    citation_count: int = 0
    url: Optional[str] = None
    abstract: Optional[str] = None
    is_published: bool = True
    impact_factor: Optional[float] = None

class SearchResponse(BaseModel):
    results: List[Paper]
    total_results: int

class CitationResponse(BaseModel):
    source_paper_id: str
    citing_papers: List[Paper]
    total_scraped: int
    end_reached: bool
    warning: Optional[str] = None
