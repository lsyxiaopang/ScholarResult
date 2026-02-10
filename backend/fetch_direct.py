from scholarly import scholarly

def fetch_citations():
    print("Searching for title: Chaotic dynamics in nanoscale NbO2 Mott memristors for analogue computing")
    search_query = scholarly.search_pubs("Chaotic dynamics in nanoscale NbO2 Mott memristors for analogue computing")
    try:
        pub = next(search_query)
        print(f"Found Paper: {pub.get('bib', {}).get('title')}")
        print("Fetching citations...")
        citedby = scholarly.search_citedby(pub)
        
        count = 0
        for item in citedby:
            title = item.get('bib', {}).get('title')
            print(f"- {title}")
            count += 1
            if count >= 3:
                break
        
        if count == 0:
            print("No citations found.")

    except StopIteration:
        print("Paper not found by title.")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    fetch_citations()
