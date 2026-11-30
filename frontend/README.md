# EvoX-DDoS web console

React + TypeScript + Recharts dashboard over the saved EvoX-DDoS runs in `results/`.
It is served by the read-only FastAPI backend in `api/main.py`; the only write-like
action is `POST /api/runs/{run}/predict`, which scores an uploaded CSV with a run's
trusted, locally created model bundle (same as the CLI). Nothing captures or blocks traffic.

## Pages

Overview · Classification · Conformal uncertainty · OOD novelty · SHAP explanations ·
CCRED drift · Joint risk & alerts · Experiments · Compare runs · Score new flows · Run details.
The sidebar selects the run (original / exploratory control / synthetic) and evaluation
scenario; the selection is kept in the URL hash so views can be linked.

## Run (development)

From the project root, with the Python environment from `START_HERE_RELIABILITY.md`:

```bash
python -m pip install -r requirements-api.txt
python -m uvicorn api.main:app --port 8000
```

In a second terminal (Node 20+):

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173, proxies /api to :8000
```

## Run (single port)

```bash
cd frontend && npm run build && cd ..
python -m uvicorn api.main:app --port 8000   # serves the built app at http://127.0.0.1:8000
```

The backend only serves files inside `frontend/dist/`. Restart it after building.
