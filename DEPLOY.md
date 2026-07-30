# Deploy — Chicago Zone (GitHub Pages)

## App online

https://bruno-feraz.github.io/chicago-zone/

## Come funziona

| Cosa | Dove |
|------|------|
| Codice + analisi (tesi) | repo completo della tesi (quando lo pubblichi) |
| App consumer | questo repo → GitHub Pages |
| Dati in browser | `web/public/data/stats.json` + GeoJSON |

Niente Streamlit, niente server: la pagina è statica.

## Aggiornare i dati

```bash
python scripts/prepare_online_data.py   # se serve il parquet
python scripts/build_web_data.py        # aggiorna stats.json
cd web && npm run build
git add web/public/data && git commit -m "Aggiorna dati mappa" && git push
```

## Prima attivazione Pages (una volta)

Repository → Settings → Pages → Source: **GitHub Actions**

Oppure:

```bash
gh api -X POST repos/Bruno-Feraz/chicago-zone/pages -f build_type=workflow
```
