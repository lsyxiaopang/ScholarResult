import asyncio
import time
import random
import urllib.parse
import json
import os
import threading
from typing import List, Optional, Dict, Any
from models import Paper, Author
from scholarly import scholarly
from bs4 import BeautifulSoup
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By

CACHE_DIR = "data/cache"

class ScholarService:
    def __init__(self):
        self.driver = None
        self.driver_lock = threading.Lock()

    def _get_driver(self):
        """
        Returns a persistent driver instance. Initializes if not exists.
        Thread-safe.
        """
        with self.driver_lock:
            if self.driver:
                try:
                    # Check if alive
                    self.driver.title
                    return self.driver
                except:
                    print("DEBUG: Driver found dead. Restarting...")
                    self.driver = None
            
            print("DEBUG: Initializing Persistent Undetected ChromeDriver...")
            options = uc.ChromeOptions()
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            # options.add_argument("--headless=new") # Disabled for manual CAPTCHA

            self.driver = uc.Chrome(options=options, version_main=144)
            try:
                self.driver.minimize_window()
            except:
                pass
            return self.driver

    def shutdown(self):
        """Closes the persistent driver safely"""
        with self.driver_lock:
            if self.driver:
                print("DEBUG: Shutting down ChromeDriver...")
                try:
                    self.driver.quit()
                except Exception as e:
                    print(f"DEBUG: Error shutting down driver: {e}")
                self.driver = None

    def _expand_abstracts(self, driver):
        """
        Attempts to click 'More' or 'Expand' buttons to reveal full abstracts.
        """
        try:
            # Common selector for Scholar's "more" link in abstract
            # Often it's an anchor tag with class 'gs_or_cit' or text "More"
            # It might be specific to recent Scholar versions.
            # Using Javascript to force click all such visible elements is safer/faster.
            
            # This script looks for "more" links and clicks them.
            driver.execute_script("""
                var links = document.querySelectorAll('a.gs_nph'); // Often 'More' class
                links.forEach(l => {
                    if (l.innerText.includes("More") || l.innerText.includes("Expand")) {
                        l.click();
                    }
                });
                // Also check for specific expand arrows if any
            """)
            time.sleep(0.5) # Wait for expansion
        except Exception as e:
            print(f"DEBUG: Abstract expansion failed: {e}")
            pass

    async def _handle_captcha(self, driver):
        """
        Checks for CAPTCHA and waits for user to solve it.
        Manages window state (Maximize -> Wait -> Minimize).
        """
        try:
            if "Robot" in driver.title or "CAPTCHA" in driver.page_source or "recaptcha" in driver.page_source.lower():
                print("DEBUG: CAPTCHA detected. Maximizing window...")
                try: driver.maximize_window()
                except: pass
                
                print("DEBUG: Waiting for user to solve CAPTCHA...")
                
                start_wait = time.time()
                while time.time() - start_wait < 180: # 3 minutes timeout
                    time.sleep(2)
                    # Check if CAPTCHA is clearly gone
                    if "Robot" not in driver.title:
                        # Double check by looking for results structure
                        soup = BeautifulSoup(driver.page_source, 'html.parser')
                        # We look for the main results container or specific result items
                        if soup.select('div.gs_r') or soup.select('div.gs_or') or soup.select('#gs_res_ccl'):
                             print("DEBUG: CAPTCHA solved (Results wrapper found).")
                             break
                
                # We do NOT minimize here immediately. Let the calling function decide or user close it.
                # But to be nice to the "background" vibe:
                # try: driver.minimize_window()
                # except: pass
        except Exception as e:
            print(f"DEBUG: Error in CAPTCHA handler: {e}")


    async def search_papers(self, query: str) -> List[Paper]:
        try:
            print(f"DEBUG: Searching Google Scholar for: {query}")
            # Run blocking search in a thread
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(None, lambda: self._blocking_search(query))
            return results
        except Exception as e:
            print(f"Error fetching from Google Scholar: {repr(e)}")
            return []

    def _blocking_search(self, query):
        # We can implement this later if needed, but for now we focus on citations
        # If we need search results, we should use the same UC logic
        return []

    async def get_citations(self, result_id: str, start: int = 0, max_pages: int = 1):
        try:
            print(f"DEBUG: Finding citations for: {result_id}, start={start}, pages={max_pages}")
            loop = asyncio.get_event_loop()
            # Use Selenium for citations to bypass blocking
            results_tuple = await loop.run_in_executor(None, lambda: self._fetch_citations_selenium(result_id, start, max_pages))
            return results_tuple
        except Exception as e:
            print(f"Error fetching citations from Scholar: {repr(e)}")
            return ([], False, str(e))

    def _load_cache(self, paper_id: str) -> Dict[str, Any]:
        try:
            safe_id = urllib.parse.quote(paper_id, safe='')
            path = os.path.join(CACHE_DIR, f"{safe_id}.json")
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f"DEBUG: Cache load error: {e}")
        return {}

    def _save_cache(self, paper_id: str, data: Dict[str, Any]):
        try:
            if not os.path.exists(CACHE_DIR):
                os.makedirs(CACHE_DIR)
            
            safe_id = urllib.parse.quote(paper_id, safe='')
            path = os.path.join(CACHE_DIR, f"{safe_id}.json")
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print(f"DEBUG: Cache saved for {paper_id}")
        except Exception as e:
            print(f"DEBUG: Cache save error: {e}")

    def update_cache_with_enriched_data(self, source_id: str, enriched_papers: List[Paper]):
        """
        Updates the cache with papers that have been enriched (e.g. by CrossRef).
        This matches papers by ID or URL to ensure consistency.
        For simplicity, if we are passing the full list of what we just fetched,
        we can try to merge.
        """
        try:
            cache = self._load_cache(source_id)
            if not cache:
                return # Should not happen if we just fetched from it
            
            cached_citations = cache.get("citations", [])
            
            # create map of safe enriched papers
            enriched_map = {p.id: p for p in enriched_papers}
            
            # We iterate through caching and update if we find a match
            # Note: IDs might change during enrichment (url -> doi).
            # So we might need to rely on list order if we know it matches the requested slice?
            # Or simpler: We just assume the `enriched_papers` passed are the *new* state for their respective entries.
            # But the cache might be huge (100 items) and we only enriched 10.
            
            # Let's try matching by Title if ID mismatch, or just update the ones in the slice.
            # BUT `main.py` processes a subset.
            
            # Better strategy: 
            # 1. Load cache.
            # 2. Iterate through enriched_papers.
            # 3. Find corresponding entry in cache (by Title/Original URL/Index?).
            # 4. Update it.
            
            # To make it robust: `scholar_service` knows the *original* IDs (urls). 
            # `main.py` changes IDs to DOIs.
            # We can't match easily unless we kept the original ID.
            
            # Lazy approach for now:
            # JUST SAVE WHAT WE HAVE if it's the full list.
            # If partial, it's hard.
            
            # ALTERNATIVE: `main.py` passes `start` index.
            # We update `citations[start : start + len(enriched_papers)]`.
            pass 
        except Exception as e:
            print(f"DEBUG: Cache update error: {e}")

    def update_cache_slice(self, source_id: str, enriched_papers: List[Paper], start: int):
        try:
            cache = self._load_cache(source_id)
            if not cache: return
            
            citations = cache.get("citations", [])
            
            # Check bounds
            if start + len(enriched_papers) <= len(citations):
                # Update in place
                for i, p in enumerate(enriched_papers):
                    citations[start + i] = {
                        "id": p.id,
                        "title": p.title,
                        "authors": [{"name": a.name} for a in p.authors],
                        "journal": p.journal,
                        "year": p.year,
                        "citation_count": p.citation_count,
                        "url": p.url,
                        "is_published": p.is_published,
                        "abstract": p.abstract
                    }
                cache["citations"] = citations
                self._save_cache(source_id, cache)
                print(f"DEBUG: Updated cache with enriched data for slice {start}-{start+len(enriched_papers)}")
            else:
                print("DEBUG: Cache slice mismatch (cache changed?). Skipping update.")
                
        except Exception as e:
            print(f"DEBUG: Cache update error: {e}")


    def _fetch_citations_selenium(self, result_id: str, start: int = 0, max_pages_limit: int = 1):
        # 0. Check Cache
        cache = self._load_cache(result_id)
        cached_citations = cache.get("citations", [])
        cited_url = cache.get("cited_url")
        
        # If we have enough citations in cache to cover the request, return immediately
        # We assume 10 results per page for calculation purposes, or just check length
        req_end = start + (max_pages_limit * 10)
        
        if len(cached_citations) >= req_end:
            print(f"DEBUG: Cache HIT. Returning {len(cached_citations)} cached citations (Requested range covers {start}-{req_end}).")
            # Convert dicts back to Paper objects if needed, or if modifying models to simplify
            # Reconstruct Paper objects
            results = []
            for c in cached_citations[start:req_end]:
                # Reconstruct Author objects
                authors = [Author(**a) if isinstance(a, dict) else Author(name=str(a)) for a in c.get('authors', [])]
                # Reconstruct Paper
                p = Paper(
                    id=c.get('id'),
                    title=c.get('title'),
                    authors=authors,
                    journal=c.get('journal'),
                    year=c.get('year'),
                    citation_count=c.get('citation_count'),
                    url=c.get('url'),
                    is_published=c.get('is_published', True),
                    abstract=c.get('abstract')
                )
                results.append(p)
            
            # Check if we effectively reached the end (if cache has less than we asked but we know end reached?)
            # For simplicity, if we return from cache, we assume valid.
            return results, False if len(cached_citations) > req_end else True, None

        print(f"DEBUG: Cache MISS or Insufficient Data (Cached: {len(cached_citations)}, Need up to: {req_end}). usage Selenium...")

        # 1. First, search for the paper to get the Cited By URL (if not cached)
        paper_title = "Unknown"
        
        driver = None
        try:
            # Use persistent driver
            driver = self._get_driver()
            
            # If we don't have the cited_url, we MUST find it first
            if not cited_url:
                print("DEBUG: 'Cited By' URL not in cache. Searching for paper...")
                encoded_query = urllib.parse.quote(result_id)
                search_url = f"https://scholar.google.com/scholar?q={encoded_query}"
                print(f"DEBUG: Accessing Search URL: {search_url}")
                
                driver.get(search_url)
                time.sleep(3 + random.uniform(1, 2))
                
                soup = BeautifulSoup(driver.page_source, 'html.parser')
                first_result = soup.select_one('div.gs_r.gs_or.gs_scl')
                
                # ... CAPTCHA / WAIT LOGIC ...
                if not first_result:
                    print("DEBUG: Result not found immediately. Checking for CAPTCHA...")
                    print("DEBUG: PLEASE CHECK THE OPEN CHROME WINDOW. IF THERE IS A CAPTCHA, SOLVE IT NOW.")
                    
                    try:
                        self.driver.maximize_window()
                    except:
                        pass
                    
                    max_wait = 120
                    s_t = time.time()
                    while time.time() - s_t < max_wait:
                        try:
                            time.sleep(2)
                            soup = BeautifulSoup(driver.page_source, 'html.parser')
                            first_result = soup.select_one('div.gs_r.gs_or.gs_scl')
                            if first_result:
                                try:
                                    self.driver.minimize_window()
                                except:
                                    pass
                                break
                            if "Robot" in driver.title:
                                print(f"DEBUG: Waiting for CAPTCHA... ({int(time.time() - s_t)}s)", end='\r')
                        except:
                            pass
                
                if not first_result:
                    # driver.quit()
                    return [], True, "Paper not found or Blocked."

                # Extract Cited By URL
                cites_elem = first_result.select_one('a[href*="cites="]')
                if cites_elem:
                    cited_url = cites_elem.get('href')
                    print(f"DEBUG: Found 'Cited By' link: {cited_url}")
                    # Save cited_url to cache immediately to avoid re-searching
                    cache['cited_url'] = cited_url
                    self._save_cache(result_id, cache)
                else:
                    return [], True, "No citations found."
            else:
                print(f"DEBUG: Using CACHED 'Cited By' URL: {cited_url}")

        except Exception as e:
             print(f"DEBUG: Selenium search failed: {e}")
             # if driver: driver.quit()
             return [], True, f"Search failed: {e}"

        # 2. Fetch citations
        # We need to determine where to start fetching from.
        # If we have 10 items cached, but user asks for start=10 (Page 2), we can just fetch Page 2.
        # HOWEVER, caching logic is simpler if we treat it as append-only or just fetch what's missing.
        # Ideally, we should fetch starting from `len(cached_citations)` to fill the gap up to `req_end`.
        
        # But `driver` needs to load the correct page.
        # For simplicity in this iteration: If cache is insufficient, we'll fetch the *requested page* and APPEND it if it follows our cache.
        # Or simpler: Just fetch the requested pages via Selenium and return them. We save them to cache.
        # NOTE: Merging sparse pages into cache is tricky (e.g. gaps).
        # Strategy: Only append to cache if we are fetching the *next* logical page. 
        # Actually, for "Load More", we usually fetch sequentially.
        
        full_cited_url = f"https://scholar.google.com{cited_url}"
        
        # Determine strict start for Selenium
        # If we have 0 cached, we start at 0.
        # If we have 10 cached, and user asks start=10, we start at 10.
        # We will fetch `max_pages_limit` pages.
        
        selenium_start = start
        if start > 0:
            full_cited_url += f"&start={start}"
            
        print(f"DEBUG: Accessing Citations: {full_cited_url}")
        
        new_results = []
        end_reached = False
        warning = None
        
        try:
            current_url = full_cited_url
            for page_num in range(max_pages_limit):
                driver.get(current_url)
                time.sleep(3 + random.uniform(1, 2))
                
                soup = BeautifulSoup(driver.page_source, 'html.parser')
                gs_rs = soup.select('div.gs_r.gs_or.gs_scl')
                
                if not gs_rs:
                    # Check for CAPTCHA or wait
                    print("DEBUG: No results found immediately on this page. Checking for CAPTCHA...")
                    print("DEBUG: PLEASE CHECK THE OPEN CHROME WINDOW. IF THERE IS A CAPTCHA, SOLVE IT NOW.")
                    
                    try:
                        self.driver.maximize_window()
                    except:
                        pass
                    
                    max_wait_time = 120
                    start_wait = time.time()
                    while time.time() - start_wait < max_wait_time:
                        try:
                            time.sleep(2)
                            soup = BeautifulSoup(driver.page_source, 'html.parser')
                            gs_rs = soup.select('div.gs_r.gs_or.gs_scl')
                            if gs_rs:
                                print("DEBUG: Citation results appeared! Proceeding...")
                                try:
                                    self.driver.minimize_window()
                                except:
                                    pass
                                break
                            
                            if "Robot" in driver.title:
                                print(f"DEBUG: Waiting for CAPTCHA... ({int(time.time() - start_wait)}s)", end='\r')
                        except:
                            pass
                            
                if not gs_rs:
                    end_reached = True
                    warning = "No results found on this page (end of list or blocked)."
                    break
                    
                for item in gs_rs:
                    try:
                        title_elem = item.select_one('h3.gs_rt a') or item.select_one('h3.gs_rt')
                        title = title_elem.get_text(strip=True) if title_elem else "Unknown"
                        url = title_elem.get('href') if title_elem and title_elem.name == 'a' else None
                        
                        meta = item.select_one('div.gs_a')
                        authors_txt = meta.get_text().split('-')[0] if meta else ""
                        authors = [Author(name=a.strip()) for a in authors_txt.split(',')]
                        
                        abstract = item.select_one('div.gs_rs').get_text() if item.select_one('div.gs_rs') else None
                        
                        citation_count = 0
                        c_elem = item.select_one('a[href*="cites="]')
                        if c_elem and "Cited by" in c_elem.get_text():
                            citation_count = int(c_elem.get_text().split("Cited by")[-1].strip())

                        p = Paper(
                            id=url if url else f"cite_{random.randint(10000,99999)}",
                            title=title,
                            authors=authors,
                            journal="Unknown",
                            year=None,
                            citation_count=citation_count,
                            url=url,
                            is_published=True,
                            abstract=abstract
                        )
                        new_results.append(p)
                    except:
                        continue
                
                # Next page setup
                next_link = soup.select_one('#gs_n td[align="left"] a')
                if next_link:
                    current_url = f"https://scholar.google.com{next_link.get('href')}"
                else:
                    end_reached = True
                    break
                    
        except Exception as e:
            warning = str(e)
        finally:
             if driver: pass # driver.quit()

        # Update Cache
        # We only append if the start index matches the end of our current cache (sequential fetch)
        # OR if we want to be smarter, we can try to merge. 
        # For now, simplest: if start == len(cached_citations), we append.
        if start == len(cached_citations):
            # Serialize for JSON
            json_new = []
            for p in new_results:
                json_new.append({
                    "id": p.id, "title": p.title, 
                    "authors": [{"name": a.name} for a in p.authors],
                    "journal": p.journal, "year": p.year, 
                    "citation_count": p.citation_count,
                    "url": p.url, "is_published": p.is_published,
                    "abstract": p.abstract
                })
            cached_citations.extend(json_new)
            cache["citations"] = cached_citations
            self._save_cache(result_id, cache)
            print(f"DEBUG: Appended {len(new_results)} results to cache.")
        else:
            print("DEBUG: Non-sequential fetch. Cache not updated to avoid gaps.")
            
        return new_results, end_reached, warning

    def _wait_and_log(self, query, type="search"):
        delay = random.uniform(2, 5)
        if type == "search":
            encoded_query = urllib.parse.quote(query)
            # This is an approximation of the URL scholarly might hit
            url = f"https://scholar.google.com/scholar?q={encoded_query}"
            print(f"DEBUG: Accessing URL: {url}")
        elif type == "citations_url_direct":
            print(f"DEBUG: Accessing URL: {query}")
        else:
             print(f"DEBUG: Accessing URL: [Querying Citations internally via scholarly object]")
        
        print(f"DEBUG: Waiting {delay:.2f}s to avoid rate limiting...")
        time.sleep(delay)

    def _parse_scholarly_result(self, result) -> Paper:
        bib = result.get('bib', {})
        
        # Parse authors
        author_list = bib.get('author', [])
        if isinstance(author_list, str):
            author_list = [author_list]
        
        authors = [Author(name=name) for name in author_list]
        
        return Paper(
            id=result.get('pub_url', 'unknown'),
            title=bib.get('title', 'Untitled'),
            authors=authors,
            journal=bib.get('venue', 'Unknown Journal'),
            year=bib.get('pub_year'),
            citation_count=result.get('num_citations', 0),
            url=result.get('pub_url'),
            is_published=True,
            impact_factor=None,
            abstract=bib.get('abstract')
        )

    async def search_papers_generator(self, query: str):
        """
        Async generator that yields SSE events for search.
        Format: {"event": "type", "data": {...}}
        """
        yield {"event": "status", "data": {"message": f"Searching Google Scholar for '{query}'..."}}
        
        try:
            # For now, search is fast enough that we might not need granular streaming for the search itself,
            # but we follow the protocol. 
            # We reuse the existing logic but wrapped.
            
            # Since _blocking_search is just returning empty list in current code (based on previous view),
            # we should look at what search_papers actually does. 
            # Ah, search_papers calls _blocking_search which returns []. 
            # Wait, the current implementation of search_papers in the file I viewed earlier returned []?
            # Let me re-verify search_papers logic.
            # It seems 'search_papers' execution logic might be incomplete or I missed it.
            # Re-reading file content...
            # Line 72: def _blocking_search(self, query): return [] 
            # It seems the Search functionality via Selenium wasn't fully refactored, or I missed it in the view.
            # The user wants "get_citations" mostly. 
            # But "search" was also requested in the protocol.
            
            # Let's implement a basic Selenium search generator.
            
            yield {"event": "status", "data": {"message": "Initializing browser..."}}
            # Use run_in_executor to avoid blocking main thread, BUT we want to yield.
            # We can't easily stream from executor. 
            # We will run the synchronous logic here in chunks if possible, 
            # or just run it synchronously since we are in a generator (careful with blocking).
            
            # Better approach for FastAPI streaming with sync blocking code:
            # We'll just yield "status" -> do work -> yield "results".
            
            # Use the persistent driver
            driver = None
            try:
                driver = self._get_driver()
                
                encoded_query = urllib.parse.quote(query)
                # Force English interface for consistent parsing
                url = f"https://scholar.google.com/scholar?q={encoded_query}&hl=en"
                
                yield {"event": "status", "data": {"message": "Navigating to Google Scholar..."}}
                driver.get(url)
                time.sleep(2) # minimal wait
                
                # Check CAPTCHA
                await self._handle_captcha(driver)

                # DEBUG: Save Search HTML
                try:
                    os.makedirs(CACHE_DIR, exist_ok=True)
                    debug_path = os.path.join(CACHE_DIR, f"debug_search_last.html")
                    with open(debug_path, "w", encoding="utf-8") as f:
                        f.write(driver.page_source)
                except Exception as e:
                    print(f"DEBUG: Failed to save search HTML: {e}")

                # Attempt to expand abstracts (Best effort)
                yield {"event": "status", "data": {"message": "Expanding abstracts..."}}
                self._expand_abstracts(driver)

                # Refresh soup after expansion
                soup = BeautifulSoup(driver.page_source, 'html.parser')
                results = soup.select('div.gs_r.gs_or.gs_scl')

                yield {"event": "status", "data": {"message": f"Found {len(results)} results. Processing..."}}
                
                count = 0
                for item in results:
                    try:
                        title_elem = item.select_one('h3.gs_rt a') or item.select_one('h3.gs_rt')
                        title = title_elem.get_text(strip=True) if title_elem else "Unknown"
                        url = title_elem.get('href') if title_elem and title_elem.name == 'a' else None
                        
                        meta = item.select_one('div.gs_a')
                        authors_txt = meta.get_text().split('-')[0] if meta else ""
                        authors = [Author(name=a.strip()) for a in authors_txt.split(',')]
                        
                        abstract = item.select_one('div.gs_rs').get_text() if item.select_one('div.gs_rs') else None
                        
                        citation_count = 0
                        c_elem = item.select_one('a[href*="cites="]')
                        if c_elem and "Cited by" in c_elem.get_text():
                            citation_count = int(c_elem.get_text().split("Cited by")[-1].strip())

                        p = Paper(
                            id=url if url else f"res_{random.randint(1000,9999)}",
                            title=title,
                            authors=authors,
                            journal="Google Scholar",
                            year=None,
                            citation_count=citation_count,
                            url=url,
                            is_published=True,
                            abstract=abstract
                        )
                        yield {"event": "result", "data": {"paper": p.dict()}}
                        count += 1
                    except Exception as e:
                        print(f"Error parsing search result: {e}")
                        continue
                
                yield {"event": "done", "data": {"total_results": count}}

            except Exception as e:
                yield {"event": "error", "data": {"message": str(e)}}

        except Exception as e:
             yield {"event": "error", "data": {"message": str(e)}}


    async def get_citations_generator(self, result_id: str, start: int = 0, max_pages: int = 1, enrichment_callback=None):
        """
        Async generator for fetching citations.
        Streams status updates and results as they are found.
        """
        yield {"event": "status", "data": {"message": f"Checking cache for {result_id}..."}}
        
        # 0. Check Cache First (Fast Path)
        cache = self._load_cache(result_id)
        cached_citations = cache.get("citations", [])
        cited_url = cache.get("cited_url")
        
        req_end = start + (max_pages * 10)
        
        if max_pages != -1 and len(cached_citations) >= req_end:
            yield {"event": "status", "data": {"message": f"Cache hit! Serving {req_end-start} results from local storage."}}
            
            for c in cached_citations[start:req_end]:
                # Mimic delay slightly so UI isn't instant-janky? No, instant is good.
                yield {"event": "result", "data": {"paper": c}} 
            
            yield {"event": "done", "data": {"total_results": len(cached_citations)}}
            return

        yield {"event": "status", "data": {"message": "Cache insufficient. Launching browser..."}}
        
        # 1. Selenium Fetching
        driver = None
        try:
            driver = self._get_driver()
            
            # Resolve Cited By URL
            if not cited_url:
                yield {"event": "status", "data": {"message": "Looking up 'Cited By' link..."}}
                encoded_query = urllib.parse.quote(result_id)
                search_url = f"https://scholar.google.com/scholar?q={encoded_query}"
                driver.get(search_url)
                time.sleep(2)
                
                # ... CAPTCHA logic reuse ...
                soup = BeautifulSoup(driver.page_source, 'html.parser')
                if not soup.select_one('div.gs_r.gs_or.gs_scl'):
                     yield {"event": "status", "data": {"message": "Waiting for CAPTCHA..."}}
                     try: driver.maximize_window() 
                     except: pass
                     
                     s_t = time.time()
                     while time.time() - s_t < 120:
                         time.sleep(2)
                         soup = BeautifulSoup(driver.page_source, 'html.parser')
                         if soup.select_one('div.gs_r.gs_or.gs_scl'):
                             try: driver.minimize_window() 
                             except: pass
                             break

                first_result = soup.select_one('div.gs_r.gs_or.gs_scl')
                if not first_result:
                    yield {"event": "error", "data": {"message": "Paper not found or blocked"}}
                    return

                cites_elem = first_result.select_one('a[href*="cites="]')
                if cites_elem:
                    cited_url = cites_elem.get('href')
                    cache['cited_url'] = cited_url
                    self._save_cache(result_id, cache)
                else:
                    yield {"event": "done", "data": {"total_results": 0}}
                    return
            
            # Fetch Citations Loop
            full_cited_url = f"https://scholar.google.com{cited_url}"
            if "hl=" not in full_cited_url:
                full_cited_url += "&hl=en"
            else:
                 # Force replace if it exists but isn't en (simple replace for now)
                 full_cited_url = full_cited_url.replace("hl=zh-CN", "hl=en")

            if start > 0:
                full_cited_url += f"&start={start}"
            
            current_url = full_cited_url
            total_fetched = 0
            new_results_for_cache = []
            
            page_count = 0
            while True:
                if max_pages != -1 and page_count >= max_pages:
                    break
                
                yield {"event": "status", "data": {"message": f"Fetching page {page_count + 1}..."}}
                driver.get(current_url)
                time.sleep(3)
                
                # ... CAPTCHA logic ...
                soup = BeautifulSoup(driver.page_source, 'html.parser')
                gs_rs = soup.select('div.gs_r.gs_or.gs_scl')
                if not gs_rs:
                    yield {"event": "status", "data": {"message": "Possible CAPTCHA..."}}
                    try: driver.maximize_window() 
                    except: pass
                    s_t = time.time()
                    while time.time() - s_t < 120:
                         time.sleep(2)
                         soup = BeautifulSoup(driver.page_source, 'html.parser')
                         gs_rs = soup.select('div.gs_r.gs_or.gs_scl')
                         if gs_rs:
                             try: driver.minimize_window() 
                             except: pass
                             break
                
                if not gs_rs:
                    break # End reached or blocked
                
                # Expand abstracts
                self._expand_abstracts(driver)
                # Refresh soup
                soup = BeautifulSoup(driver.page_source, 'html.parser')

                # DEBUG DEBUG: Save HTML to file for offline parser testing
                try:
                    debug_path = os.path.join(CACHE_DIR, f"debug_citations_last.html")
                    with open(debug_path, "w", encoding="utf-8") as f:
                        f.write(driver.page_source)
                    # print(f"DEBUG: Saved HTML snapshot to {debug_path}")
                except Exception as e:
                    print(f"DEBUG: Failed to save HTML snapshot: {e}")

                gs_rs = soup.select('div.gs_r.gs_or.gs_scl')

                # Process items
                yield {"event": "status", "data": {"message": f"Found {len(gs_rs)} citations on page. Parsing..."}}
                
                for item in gs_rs:
                    try:
                        title_elem = item.select_one('h3.gs_rt a') or item.select_one('h3.gs_rt')
                        title = title_elem.get_text(strip=True) if title_elem else "Unknown"
                        url = title_elem.get('href') if title_elem and title_elem.name == 'a' else None
                        
                        # Journal / Year Parsing
                        meta = item.select_one('div.gs_a')
                        journal = "Unknown"
                        year = None
                        if meta:
                            meta_text = meta.get_text()
                            # Format usually: Author - Journal, Year - Source
                            # Handle different dashes (hyphen, en-dash, em-dash)
                            import re
                            # Replace all dashes with standard hyphen for splitting
                            clean_meta = re.sub(r'[–—]', '-', meta_text)
                            parts = clean_meta.split('-')
                            if len(parts) >= 2:
                                # Try to find journal/year in the second part
                                middle_part = parts[1].strip()
                                # Simple heuristic: Last 4 digits might be year
                                import re
                                year_match = re.search(r'\b(19|20)\d{2}\b', middle_part)
                                if year_match:
                                    year = int(year_match.group(0))
                                    # Journal is text before year?
                                    journal = middle_part.replace(str(year), "").strip(', ')
                                else:
                                    journal = middle_part
                        
                        # Abstract Parsing
                        abstract = None
                        # Check for expanded content usually in 'div.gs_rs', sometimes updated directly
                        rs_elem = item.select_one('div.gs_rs')
                        if rs_elem:
                            abstract = rs_elem.get_text()
                            if abstract.startswith("ABSTRACT"):
                                abstract = abstract[8:].strip()
                        
                        citation_count = 0
                        c_elem = item.select_one('a[href*="cites="]')
                        if c_elem and "Cited by" in c_elem.get_text():
                            citation_count = int(c_elem.get_text().split("Cited by")[-1].strip())

                        # Author Parsing
                        authors = []
                        if meta:
                            author_text = meta_text.split('-')[0].strip()
                            # Split by comma, but handle "..."
                            author_names = [n.strip() for n in author_text.split(',') if n.strip() and n.strip() != '…']
                            for name in author_names:
                                authors.append(Author(name=name))

                        p = Paper(
                            id=url if url else f"cite_{random.randint(10000,99999)}",
                            title=title,
                            authors=authors,
                            journal=journal,
                            year=year,
                            citation_count=citation_count,
                            url=url,
                            is_published=True,
                            abstract=abstract
                        )
                        
                        # Enrich if callback provided
                        if enrichment_callback:
                             try:
                                 # We yield an "enriching" status? No, too noisy.
                                 await enrichment_callback(p)
                             except Exception as e:
                                 print(f"Enrichment error inside stream: {e}")

                        # Yield the basic result immediately
                        yield {"event": "result", "data": {"paper": p.dict()}}
                        
                        new_results_for_cache.append(p)
                        total_fetched += 1
                        
                    except Exception as e:
                        print(f"Error parsing citation item: {e}")
                        continue
                
                # Next page check
                next_link = soup.select_one('#gs_n td[align="left"] a')
                if next_link:
                    current_url = f"https://scholar.google.com{next_link.get('href')}"
                    
                    # Random wait to be polite and avoid blocks
                    wait_time = random.uniform(3, 8)
                    yield {"event": "status", "data": {"message": f"Waiting {int(wait_time)}s before page {page_count + 2}..."}}
                    await asyncio.sleep(wait_time)
                else:
                    break
                
                page_count += 1

            # Update Cache with new results (Best effort)
            yield {"event": "status", "data": {"message": "Updating cache..."}}
            # ... cache update logic (simplified) ...
            if start == len(cached_citations):
                 json_new = [p.dict() for p in new_results_for_cache] # simplified dict conversion
                 cached_citations.extend(json_new)
                 cache["citations"] = cached_citations
                 self._save_cache(result_id, cache)
            
            yield {"event": "done", "data": {"total_results": total_fetched}}

        except Exception as e:
            yield {"event": "error", "data": {"message": str(e)}}

