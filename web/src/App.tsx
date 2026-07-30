import { useEffect, useMemo, useState } from "react";
import { MapContainer, TileLayer, GeoJSON } from "react-leaflet";
import type { FeatureCollection, Geometry } from "geojson";
import type { Layer, PathOptions } from "leaflet";
import "leaflet/dist/leaflet.css";
import {
  buildRows,
  riskColor,
  type DistrictRow,
  type StatsPayload,
} from "./lib/stats";

type DistrictFeatureProps = {
  district: number;
  district_label?: string;
};

const BASE = import.meta.env.BASE_URL;

export default function App() {
  const [stats, setStats] = useState<StatsPayload | null>(null);
  const [geo, setGeo] = useState<FeatureCollection<Geometry, DistrictFeatureProps> | null>(null);
  const [crimeId, setCrimeId] = useState("ALL");
  const [slotId, setSlotId] = useState("ALL");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      fetch(`${BASE}data/stats.json`).then((r) => {
        if (!r.ok) throw new Error("stats.json non trovato");
        return r.json();
      }),
      fetch(`${BASE}data/districts.geojson`).then((r) => {
        if (!r.ok) throw new Error("districts.geojson non trovato");
        return r.json();
      }),
    ])
      .then(([s, g]) => {
        setStats(s);
        setGeo(g);
      })
      .catch((e: Error) => setError(e.message));
  }, []);

  const rows = useMemo(() => {
    if (!stats) return [];
    return buildRows(stats, crimeId, slotId);
  }, [stats, crimeId, slotId]);

  const byDistrict = useMemo(() => {
    const m = new Map<number, DistrictRow>();
    rows.forEach((r) => m.set(r.district, r));
    return m;
  }, [rows]);

  const safer = rows.slice(0, 5);
  const riskier = [...rows].reverse().slice(0, 5);
  const total = rows.reduce((s, r) => s + r.n, 0);

  if (error) {
    return (
      <div className="shell">
        <p className="error">Errore caricamento dati: {error}</p>
      </div>
    );
  }

  if (!stats || !geo) {
    return (
      <div className="shell">
        <p className="loading">Caricamento mappa…</p>
      </div>
    );
  }

  function styleFeature(feature?: { properties?: DistrictFeatureProps }): PathOptions {
    const d = feature?.properties?.district;
    const row = d != null ? byDistrict.get(Number(d)) : undefined;
    const risk = row?.risk ?? 0;
    return {
      fillColor: riskColor(risk),
      fillOpacity: 0.78,
      color: "#ffffff",
      weight: 1.4,
    };
  }

  function onEachFeature(
    feature: { properties?: DistrictFeatureProps },
    layer: Layer,
  ) {
    const d = Number(feature.properties?.district);
    const row = byDistrict.get(d);
    if (!row) return;
    layer.bindPopup(
      `<strong>Distretto ${d}</strong><br/>${row.n.toLocaleString("it-IT")} segnalazioni<br/>${row.label}`,
    );
  }

  return (
    <div className="shell">
      <header className="hero">
        <h1>Chicago Zone</h1>
        <p>
          Scegli fascia oraria e tipo di crimine: la mappa mostra subito quali
          distretti risultano più tranquilli e quali hanno più segnalazioni.
        </p>
      </header>

      <div className="controls">
        <label>
          <span>Quando?</span>
          <select value={slotId} onChange={(e) => setSlotId(e.target.value)}>
            {stats.time_slots.map((s) => (
              <option key={s.id} value={s.id}>
                {s.label}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span>Che cosa ti interessa?</span>
          <select value={crimeId} onChange={(e) => setCrimeId(e.target.value)}>
            {stats.crime_types.map((c) => (
              <option key={c.id} value={c.id}>
                {c.label}
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="legend">
        <span>
          <i className="dot safe" /> Più tranquilla
        </span>
        <span>
          <i className="dot mid" /> Attenzione
        </span>
        <span>
          <i className="dot hot" /> Più segnalazioni
        </span>
      </div>

      <div className="layout">
        <div className="map-wrap">
          <MapContainer
            center={[41.84, -87.68]}
            zoom={10}
            scrollWheelZoom
            className="map"
          >
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
              url="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png"
            />
            <GeoJSON
              key={`${crimeId}|${slotId}`}
              data={geo}
              style={styleFeature}
              onEachFeature={onEachFeature}
            />
          </MapContainer>
          <p className="caption">
            {total.toLocaleString("it-IT")} eventi · anni {stats.meta.year_from}–
            {stats.meta.year_to} · clicca un distretto per i dettagli
          </p>
        </div>

        <aside className="side">
          <RankPanel title="Zone più tranquille" rows={safer} />
          <RankPanel title="Zone con più segnalazioni" rows={riskier} />
          <p className="note">
            Il confronto è relativo alla selezione attuale: verde = meno eventi,
            rosso = più eventi tra i Police District di Chicago.
          </p>
        </aside>
      </div>
    </div>
  );
}

function RankPanel({ title, rows }: { title: string; rows: DistrictRow[] }) {
  return (
    <section className="panel">
      <h2>{title}</h2>
      <ul>
        {rows.map((r) => (
          <li key={r.district}>
            <div>
              <strong>Distretto {r.district}</strong>
              <small>{r.n.toLocaleString("it-IT")} segnalazioni</small>
            </div>
            <span className={`badge ${r.level}`}>{r.label}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
