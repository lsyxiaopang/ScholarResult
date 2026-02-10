# Scilndex - Reference Checker Web App

A premium academic reference checking tool featuring a dark-mode dashboard, Google Scholar citation tracking, and detailed metadata via CrossRef.

>This program is designed by Gemini using anti-gravity

## 🚀 Quick Start (Windows)

The easiest way to run the application is to use the included start script. This script handles:
1. Creating a Python virtual environment (so your system Python stays clean).
2. Installing backend dependencies.
3. Installing frontend Node.js dependencies.
4. Launching both servers automatically.

**Steps:**
1. **Clone the repository.**
2. Double-click `start_scilndex.bat` in the root folder.
3. If it's your first run, it will open `backend/.env` for you to paste your `DASHBOARD_API_KEY`.
4. The dashboard should open automatically (or go to `http://localhost:5173`).

## 🍎 Quick Start (Mac/Linux)

For macOS and Linux users, we provide a shell script.

**Steps:**
1. Open Terminal and navigate to the project folder.
2. Make the script executable:
   ```bash
   chmod +x start_scilndex.sh
   ```
3. Run the script:
   ```bash
   ./start_scilndex.sh
   ```
4. Follow the on-screen prompts. It will set up the environment and launch the servers.

---

## 🛠️ Manual Setup

If you prefer to set up the environment manually or are on a non-Windows system, follow these steps.

### Prerequisites

- **Python 3.8+**
- **Node.js 16+**

### 1. Backend Setup

Navigate to the `backend` directory and install dependencies:

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate (Windows)
.\venv\Scripts\activate
# Activate (Mac/Linux)
source venv/bin/activate

# Install requirements
pip install -r requirements.txt
```

**Configuration:**
Create a `.env` file in the `backend` directory (copy from `.env.example`).
```bash
cp .env.example .env
```
Edit `.env` and set your `DASHBOARD_API_KEY`.

**Start the Server:**
```bash
uvicorn main:app --reload --port 8081
```

### 2. Frontend Setup

Navigate to the `frontend` directory:

```bash
cd frontend

# Install dependencies
npm install

# Start the dev server
npm run dev
```

Open your browser to [http://localhost:5173](http://localhost:5173).

## 🏗️ Architecture

- **Backend**: FastAPI (Python)
  - Orchestrates data fetching from Scholar (Dashboard API) and CrossRef.
  - Usage of Server-Sent Events (SSE) for real-time search results.
- **Frontend**: React + Vite
  - High-performance UI with custom dark theme.
  - Lucide icons and responsive design.

## ✨ Features

- **Dark Mode UI**: Professional "Scilndex" design.
- **Unified Search**: Search across multiple data sources.
- **Real-time Results**: Streaming response for faster perception.
- **Citation Analysis**: View Impact Factors, Citation counts, and Abstract details.
