import asyncio
import httpx
import sys
from urllib.parse import quote

BASE_URL = "http://localhost:8081"

async def test_health():
    print("Testing /health...")
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{BASE_URL}/health")
            if response.status_code == 200:
                print("[PASS] /health passed")
            else:
                print(f"[FAIL] /health failed with status {response.status_code}")
        except Exception as e:
            print(f"[FAIL] /health failed with error: {e}")

async def test_search_keyword():
    print("Testing /search (keyword)...")
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{BASE_URL}/search", params={"q": "deep learning"})
            if response.status_code == 200:
                data = response.json()
                if data.get("total_results", 0) > 0:
                    print("[PASS] /search (keyword) passed")
                else:
                    print("[WARN] /search (keyword) returned 0 results (might be expected if mock/CrossRef has no matches)")
            else:
                print(f"[FAIL] /search (keyword) failed with status {response.status_code}")
        except Exception as e:
            print(f"[FAIL] /search (keyword) failed with error: {e}")

async def test_search_doi():
    # Using a known DOI
    doi = "10.1038/nature23307" # Just a sample DOI structure, might need a real one for CrossRef
    print(f"Testing /search (DOI: {doi})...")
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{BASE_URL}/search", params={"q": doi})
            if response.status_code == 200:
                data = response.json()
                if data.get("total_results", 0) > 0:
                     print("[PASS] /search (DOI) passed")
                else:
                     print("[WARN] /search (DOI) returned 0 results")
            else:
                print(f"[FAIL] /search (DOI) failed with status {response.status_code}")
        except Exception as e:
            print(f"[FAIL] /search (DOI) failed with error: {e}")

async def test_paper_details():
    # Using a known DOI
    doi = "10.1038/nature23307"
    print(f"Testing /paper/{doi}/details...")
    async with httpx.AsyncClient() as client:
        try:
            # Double URL encode the DOI to handle slashes correctly in path param
            encoded_doi = quote(quote(doi, safe=''), safe='')
            response = await client.get(f"{BASE_URL}/paper/{encoded_doi}/details")
            if response.status_code == 200:
                print("[PASS] /paper/{id}/details passed")
            elif response.status_code == 404:
                print("[WARN] /paper/{id}/details returned 404 (Paper not found)")
            else:
                print(f"[FAIL] /paper/{id}/details failed with status {response.status_code}")
        except Exception as e:
            print(f"[FAIL] /paper/{id}/details failed with error: {e}")

async def main():
    print(f"Targeting Backend at {BASE_URL}")
    await test_health()
    await test_search_keyword()
    # Giving a small delay
    await asyncio.sleep(1)
    await test_search_doi()
    await asyncio.sleep(1)
    await test_paper_details()

if __name__ == "__main__":
    # Force utf-8 for windows console if possible, or just use ASCII
    sys.stdout.reconfigure(encoding='utf-8')
    asyncio.run(main())
