# CarveRecover

A forensic file-carving and deleted-file recovery tool. Analysts upload a
disk image, run a byte-signature scan, review recovered candidates, and
download a report.

---

## Install and run

```bash
# 1. Install dependencies
npm install

# 2. Start in mock mode — no backend required
VITE_USE_MOCK=true npm run dev

# 3. Start against the real backend
#    FastAPI must be running on http://localhost:8000 first
VITE_USE_MOCK=false npm run dev

# 4. Production build
npm run build
npm run preview
```

Open http://localhost:5173 in your browser.

**API proxy:** The Vite dev server proxies every `/api` request to
`http://localhost:8000` (configured in `vite.config.js`). No CORS changes
are needed on the backend for local development.
