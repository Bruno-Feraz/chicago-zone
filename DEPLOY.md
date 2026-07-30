# Chicago Zone — pubblicazione online

## Stato

| Step | Stato |
|------|--------|
| Repository GitHub | ✅ https://github.com/Bruno-Feraz/chicago-zone |
| App online Streamlit | ⏳ ultimo passo (2 minuti, serve login) |

---

## Deploy Streamlit (ultimo passo)

1. Apri: **https://share.streamlit.io**
2. Accedi con GitHub (account `Bruno-Feraz`)
3. **Create app**
4. Repository: `Bruno-Feraz/chicago-zone`
5. Branch: `main`
6. Main file path: `app.py`
7. **Deploy**

Oppure apri direttamente il form precompilato:

https://share.streamlit.io/deploy?repository=https://github.com/Bruno-Feraz/chicago-zone&branch=main&mainModule=app.py

Dopo il deploy l’URL sarà tipo: `https://chicago-zone.streamlit.app`

---

## In breve

| Cosa | Dove | Costo |
|------|------|-------|
| Codice sorgente | **GitHub** | Gratis |
| App sempre online | **Streamlit Community Cloud** | Gratis |
| Dati (~23 MB) | Nel repo GitHub o URL esterno | Gratis |

L’URL finale sarà tipo: `https://TUO-APP.streamlit.app`

---

## 1. Prepara i file per il deploy

Dalla cartella tesi (con parquet già generato):

```bash
cd "/Users/brunoferr/Desktop/Tesi"
python "project X/scripts/prepare_online_data.py"
```

Crea `project X/data/crimes.parquet` (~23 MB, solo colonne necessarie all’app).

---

## 2. Crea il repository GitHub

### Opzione consigliata: repo solo per l’app

1. Vai su [github.com/new](https://github.com/new)
2. Nome esempio: `chicago-zone`
3. Repository **public** (richiesto da Streamlit Cloud gratuito)
4. Non aggiungere README/licenza da GitHub (li hai già in locale)

Poi dal terminale:

```bash
cd "/Users/brunoferr/Desktop/Tesi/project X"
git init
git add .
git commit -m "Chicago Zone: app mappa sicurezza Chicago"
git branch -M main
git remote add origin https://github.com/TUO-USERNAME/chicago-zone.git
git push -u origin main
```

> **Nota:** il file `data/crimes.parquet` è ~23 MB — va bene su GitHub (limite 100 MB per file).

---

## 3. Pubblica l’app su Streamlit Cloud

1. Vai su [share.streamlit.io](https://share.streamlit.io) e accedi con GitHub
2. **New app**
3. Repository: `TUO-USERNAME/chicago-zone`
4. Branch: `main`
5. Main file path: `app.py`
6. Clic **Deploy**

Primo avvio: 2–5 minuti (installazione dipendenze + geopandas).

---

## 4. Aggiornamenti

Dopo ogni modifica:

```bash
cd "/Users/brunoferr/Desktop/Tesi/project X"
git add .
git commit -m "Descrizione modifica"
git push
```

Streamlit Cloud si aggiorna automaticamente.

---

## Repo intero (tesi + app)

Puoi mettere tutta la cartella `Tesi` su GitHub, ma:

- **Non** caricare l’Excel originale (centinaia di MB)
- **Non** caricare tutti i modelli `.joblib` se non servono
- Su Streamlit imposta Main file: `project X/app.py`

Il `.gitignore` nella root della tesi esclude già parquet e plot pesanti.

---

## Dati troppo grandi? (alternativa)

Se non vuoi il parquet nel repo:

1. Carica `crimes.parquet` come **GitHub Release** o su Google Drive / Dropbox
2. In Streamlit Cloud → **Settings → Secrets**:

```toml
CRIMES_PARQUET_URL = "https://url-diretto-al-file/crimes.parquet"
```

L’app scaricherà il file al primo avvio.

---

## Limiti del piano gratuito

- App pubblica (chi ha il link può usarla)
- Risorse limitate: primo caricamento dati può richiedere qualche secondo
- Se l’app non riceve visite per molto tempo, il cold start può essere lento

Per uso accademico e demo consumer il piano gratuito è sufficiente.
