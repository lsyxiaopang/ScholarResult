# Frontend Integration Guide: Server-Sent Events (SSE)

This guide details how to consume the new Streaming APIs for Search and Citations.

## 1. API Endpoints

### Search Stream
- **URL**: `GET /search/stream?q={query}`
- **Method**: `GET`
- **Response**: `text/event-stream`

### Citations Stream
- **URL**: `GET /citations/{paper_id}/stream?start={start}&pages={pages}`
- **Params**:
    - `paper_id`: Double URL-encoded ID (especially for DOIs).
    - `start`: Pagination offset (default 0).
    - `pages`: Number of pages to fetch (default 1). Set to **-1** to load ALL pages automatically.

## 2. Event Protocol

The server sends the following event types:

| Event Name | Data Structure | Description |
|------------|----------------|-------------|
| `status`   | `{ "message": "..." }` | Text updates for UI feedback (e.g., "Connecting...", "Found 10 results"). |
| `result`   | `{ "paper": { ... } }` | A single paper object. **Append** this to your results list immediately. |
| `done`     | `{ "total_results": N }`| Signal that the stream has finished. Close the connection. |
| `error`    | `{ "message": "..." }` | Critical error. Display to user and close connection. |

### Paper Object Structure (`result.data.paper`)
```json
{
  "id": "Paper ID (URL or DOI)",
  "title": "Paper Title",
  "authors": [
    { "name": "Author 1" },
    { "name": "Author 2" }
  ],
  "journal": "Journal Name (optional)",
  "year": 2024,
  "citation_count": 42,
  "url": "Link to paper",
  "abstract": "Abstract text...",
  "is_published": true
}
```
**Note**: `authors` is an array of objects `{ "name": "string" }`, **NOT** an array of strings.

## 3. React Implementation Example

Use the native `EventSource` API.

```javascript
const startSearchStream = (query) => {
    setLoading(true);
    setResults([]); // Clear previous results
    setStatusMessage("Connecting...");

    const encodedQuery = encodeURIComponent(query);
    const eventSource = new EventSource(`http://localhost:8081/search/stream?q=${encodedQuery}`);

    eventSource.addEventListener("status", (e) => {
        const data = JSON.parse(e.data);
        setStatusMessage(data.message);
    });

    eventSource.addEventListener("result", (e) => {
        const data = JSON.parse(e.data);
        // Append new paper to state
        setResults(prev => [...prev, data.paper]);
    });

    eventSource.addEventListener("done", (e) => {
        console.log("Stream complete");
        setLoading(false);
        eventSource.close();
    });

    eventSource.addEventListener("error", (e) => {
        // Look for application errors sent as events
        if (e.data) {
             const data = JSON.parse(e.data);
             console.error("Stream Error:", data.message);
        } else {
             // Network errors
             console.error("Network Error");
        }
        setLoading(false);
        eventSource.close();
    });
    
    // Cleanup function to close if component unmounts
    return () => eventSource.close();
};
```

## 4. Special Handling for DOIs
When fetching citations for a DOI (e.g., `10.1038/nature23307`), remember to **double encode** the slash:

```javascript
const paperId = "10.1038/nature23307";
const safeId = encodeURIComponent(encodeURIComponent(paperId));
const url = `http://localhost:8081/citations/${safeId}/stream`;
```
