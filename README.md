# Peta Banjir Bangka Belitung

A flood map for people in Bangka Belitung. Tap a desa to see its flood
records, BNPB flood hazard, rob risk, and kolong, plus BMKG's current rob
warning. The UI is in Bahasa Indonesia and works offline after the first visit.

## Data

`data/build.py` downloads the sources, caches them in `data/raw/`, and writes
the map layers to `static/data/` and the validation results to
`data/report.md`. The `/sumber` page lists every source.

```sh
python3 -m venv .venv
.venv/bin/pip install -r data/requirements.txt
.venv/bin/python data/build.py
```

A first run downloads about 100 MB. Later runs
reuse `data/raw/` and take about a minute. Delete a file in `data/raw/` to
fetch it again.

Hand-collected records live in `data/curated/`:

- `events.csv`: flood events from news and BPBD pages, one row per desa and
  date, with a source URL.
- `rawan.csv`: official lists of flood-prone places.
- `bmkg_rob_history.csv`: past BMKG rob warnings by kecamatan.

## Develop

```sh
pnpm install
pnpm dev
```

Without Cloudflare, `/api/rob` returns 404 and the map shows no BMKG warning.
To run the relay locally, build and then run
`pnpm dlx wrangler pages dev build`.

Before you commit, run `pnpm format:check`, `pnpm check`, and `pnpm build`.

## Deploy to Cloudflare Pages

- Build command: `pnpm build`
- Output directory: `build`
- `functions/api/rob.ts` deploys as a Pages Function. It fetches BMKG's rob
  warning, keeps only Bangka Belitung, and caches it.
- Optional: bind a KV namespace as `ROB_HISTORY`. The relay then keeps the last
  good warning to serve when BMKG is down, and saves each warning under
  `warning:<start date>`.

The service worker precaches the app and every map layer, so a rebuilt
`static/data/` reaches users on their next visit.
