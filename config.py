"""Config minima per l'app Chicago Zone (locale + deploy online)."""

from pathlib import Path

APP_ROOT = Path(__file__).resolve().parent

COL_DATE = "Date"
COL_PRIMARY_TYPE = "Primary Type"
COL_DISTRICT = "District"
COL_BEAT = "Beat"
COL_LAT = "Latitude"
COL_LON = "Longitude"
COL_YEAR = "Year"
COL_HOUR = "hour"
COL_TIME_SLOT = "time_slot"

TIME_SLOTS = {
    "00-05 Notte": (0, 6),
    "06-09 Mattina": (6, 10),
    "10-13 Mattina/Pranzo": (10, 14),
    "14-17 Pomeriggio": (14, 18),
    "18-21 Sera": (18, 22),
    "22-23 Notte precoce": (22, 24),
}
