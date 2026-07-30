# Chicago Zone

App web semplice per capire **dove e quando** i distretti di Chicago risultano più tranquilli.

**Demo online:** https://bruno-feraz.github.io/chicago-zone/

## Cosa fa

1. Mappa dei Police District
2. Filtri: fascia oraria + tipo di crimine
3. Colori: verde = più tranquilla, rosso = più segnalazioni

## Stack

- **React + Vite + Leaflet** (sito statico)
- Dati **pre-aggregati** in `web/public/data/` (niente backend)
- Hosting: **GitHub Pages**

## Sviluppo locale

```bash
# 1) (opzionale) rigenera JSON da parquet
python scripts/prepare_online_data.py
python scripts/build_web_data.py

# 2) avvia frontend
cd web
npm install
npm run dev
```

Apri `http://localhost:5173/chicago-zone/`

## Deploy

Ogni push su `main` pubblica automaticamente via GitHub Actions.

Build manuale:

```bash
cd web && npm run build
```

## Dati

- `web/public/data/stats.json` — conteggi per distretto × crimine × fascia (ultimi 3 anni)
- `web/public/data/districts.geojson` — confini ufficiali Chicago Data Portal

Fonte: Chicago Police Department — Crimes 2001 to Present.
