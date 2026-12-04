# CarveRecover

A forensic file-carving and deleted-file recovery frontend. Analysts upload a
disk image, run a byte-signature scan, review recovered candidates and
download a report. The backend is a separate FastAPI service.

---

## Install and run

```bash
# 1. Install dependencies
npm install

# 2. Start in mock mode (no backend required)
VITE_USE_MOCK=true npm run dev

# 3. Start against the real backend (must be running on port 8000)
npm run dev

# 4. Production build
npm run build
npm run preview
```

Open http://localhost:5173 in your browser.

### Pointing at the real backend

The Vite dev server proxies every `/api` request to `http://localhost:8000`.
Start the FastAPI backend first, then run `npm run dev` without the
`VITE_USE_MOCK` flag.
