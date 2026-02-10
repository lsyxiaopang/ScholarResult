import httpx
import asyncio
import json

async def test_search_stream():
    print("Testing /search/stream...")
    async with httpx.AsyncClient(timeout=60) as client:
        async with client.stream("GET", "http://localhost:8081/search/stream?q=test") as response:
            async for line in response.aiter_lines():
                if line:
                    print(line)

async def test_citation_stream():
    print("\nTesting /citations/stream...")
    # Use a DOI that likely works or is cached from previous: 10.1038/nature23307
    # Double Encode: 10.1038/nature23307 -> 10.1038%2Fnature23307 -> 10.1038%252Fnature23307
    doi = "10.1038%252Fnature23307" 
    async with httpx.AsyncClient(timeout=60) as client:
        async with client.stream("GET", f"http://localhost:8081/citations/{doi}/stream?start=0&pages=1") as response:
            async for line in response.aiter_lines():
                if line:
                    print(line)

if __name__ == "__main__":
    # asyncio.run(test_search_stream())
    asyncio.run(test_citation_stream())
