# API Interaction Protocol: Asynchronous Query Handling

## 1. Problem Definition
Currently, the application uses a synchronous **Request-Response** model for searching and fetching citations.
- **The Issue**: When a user triggers a search or citation fetch, the backend performs multiple time-consuming tasks (Scraping Google Scholar + Enriching metadata via CrossRef) before sending *any* data back.
- **User Experience**: The UI appears "stuck" or frozen for several seconds (often 5-15s) with no feedback until the entire payload is ready.

## 2. Proposed Solution: Server-Sent Events (SSE)
To provide immediate feedback and incremental results, we should switch to a **Streaming Protocol** using Server-Sent Events (SSE). This allows the backend to push updates to the frontend as they happen.

### 2.1 New Endpoints
Instead of waiting for a single JSON response, the frontend will subscribe to a stream.

- `GET /search/stream?q={query}`
- `GET /citations/{paper_id}/stream?start={start}`

### 2.2 Message Protocol
The backend will send a series of events, each containing a JSON payload.

#### Event Types
| Event Type | Payload Structure | Description |
|------------|-------------------|-------------|
| `status`   | `{ "message": "Applying filters..." }` | Text update to show in a UI toast or status bar. |
| `progress` | `{ "current": 5, "total": 20 }` | Numeric progress (optional, if total is known). |
| `result`   | `{ "paper": { ... } }` | A single paper object found/enriched. Frontend appends this immediately. |
| `done`     | `{ "total_results": 15 }` | Signal that the stream is complete. |
| `error`    | `{ "message": "Failed to scrape" }` | Error notification. stream may continue or close. |

### 2.3 Example Interaction Flow (Citations)

**User**: Clicks "View Citations" for Paper A.
**Frontend**: Opens connection to `GET /citations/PaperA/stream`.

**Backend Stream**:
1. `event: status` -> `data: { "message": "Connecting to Scholar..." }`
   *(UI shows "Connecting..." spinner)*
   
2. `event: status` -> `data: { "message": "Found 10 citations, processing..." }`
   *(UI updates status text)*

3. `event: result` -> `data: { "paper": { "title": "Paper 1", ... } }`
   *(UI immediately renders Paper 1 in the list)*

4. `event: status` -> `data: { "message": "Enriching metadata for Paper 2..." }`

5. `event: result` -> `data: { "paper": { "title": "Paper 2", ... } }`
   *(UI renders Paper 2)*

6. `event: done` -> `data: { "completed": true }`
   *(frontend closes connection, removes loading spinner)*

## 3. Implementation Guidelines

### Backend (FastAPI)
- Use `StreamingResponse` from `fastapi.responses`.
- Refactor `ScholarService` to yield results rather than returning a list.
- Emit `crossref_service` enrichment results as they complete.

### Frontend (React)
- Use `EventSource` API or a wrapper library (like `fetch-event-source` for POST support if needed).
- Maintain a `messages` list state to display the real-time log if desired.
- Append incoming `result` items to the `results` array state immediately.

## 4. Alternative: Polling (Not Recommended)
We could use a "Start Job" -> "Poll Status" model, but this adds latency and complexity (managing job IDs). SSE is native to HTTP and ideal for this "one request, many updates" pattern.
