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

## Pubblicare online (GitHub + Streamlit)

Vedi **[DEPLOY.md](DEPLOY.md)** per mettere l’app su GitHub e renderla sempre accessibile su `*.streamlit.app` (gratis).

## Note

- I confini sono i Police District ufficiali del Chicago Data Portal.
- Il confronto è **relativo** alla selezione (non un indice assoluto di sicurezza).
- La previsione XGBoost è disponibile in fondo, in “Previsione avanzata”.
