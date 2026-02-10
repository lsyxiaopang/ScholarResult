import re
import urllib.parse

def extract_doi_from_url(url: str) -> str:
    if not url:
        return None
        
    # Decode URL first (e.g. %2F -> /)
    decoded_url = urllib.parse.unquote(url)
    
    # Common DOI patterns
    # 1. Standard 10.xxxx/yyyy
    # We look for "10." followed by 4+ digits, then a slash, then strictly non-whitespace chars
    # Avoiding trailing punctuation is tricky, but basic greedy match usually works if URL is clean.
    doi_pattern = r'(10\.\d{4,9}/[-._;()/:a-zA-Z0-9]+)'
    
    match = re.search(doi_pattern, decoded_url)
    if match:
        candidate = match.group(1)
        # Cleanup trailing dots or slashes which might be part of the URL structure but not DOI
        candidate = candidate.rstrip('.,/')
        return candidate
        
    return None
