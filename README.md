# Chicago Zone

Strumento semplice per capire **dove e quando** i distretti di Chicago risultano più tranquilli.

## Cosa fa

1. Mostra subito la **mappa dei Police District**
2. Permette di scegliere **fascia oraria** e **tipo di crimine**
3. Colora le zone: verde = più tranquilla, rosso = più segnalazioni

## Avvio

Dalla root della tesi:

```bash
python main.py --phase prepare   # se manca il parquet
cd "project X"
pip install -r requirements.txt
streamlit run app.py
```

Apri `http://localhost:8501`

## Repository

**https://github.com/Bruno-Feraz/chicago-zone**

## Pubblicare online (Streamlit)

Repo già su GitHub. Per l’app live: [share.streamlit.io](https://share.streamlit.io) → Create app → `Bruno-Feraz/chicago-zone` → `app.py`.

Guida completa: **[DEPLOY.md](DEPLOY.md)**

## Note

- I confini sono i Police District ufficiali del Chicago Data Portal.
- Il confronto è **relativo** alla selezione (non un indice assoluto di sicurezza).
- La previsione XGBoost è disponibile in fondo, in “Previsione avanzata”.
