export type Option = { id: string; label: string };

export type StatsPayload = {
  meta: {
    year_from: number;
    year_to: number;
    n_events: number;
    source: string;
  };
  districts: number[];
  crime_types: Option[];
  time_slots: Option[];
  counts: Record<string, Record<string, number>>;
};

export type DistrictRow = {
  district: number;
  n: number;
  risk: number;
  level: "safe" | "mid" | "hot";
  label: string;
};

export function levelFromRisk(risk: number): DistrictRow["level"] {
  if (risk <= 33) return "safe";
  if (risk <= 66) return "mid";
  return "hot";
}

export function levelLabel(level: DistrictRow["level"]): string {
  if (level === "safe") return "Più tranquilla";
  if (level === "mid") return "Attenzione";
  return "Più segnalazioni";
}

export function buildRows(
  stats: StatsPayload,
  crimeId: string,
  slotId: string,
): DistrictRow[] {
  const key = `${crimeId}|${slotId}`;
  const counts = stats.counts[key] ?? {};
  const values = stats.districts.map((d) => counts[String(d)] ?? 0);
  const max = Math.max(...values, 1);

  return stats.districts
    .map((district) => {
      const n = counts[String(district)] ?? 0;
      const risk = (100 * n) / max;
      const level = levelFromRisk(risk);
      return {
        district,
        n,
        risk,
        level,
        label: levelLabel(level),
      };
    })
    .sort((a, b) => a.risk - b.risk);
}

export function riskColor(risk: number): string {
  // verde → ambra → rosso
  if (risk <= 33) {
    const t = risk / 33;
    return lerpColor("#2f9e6b", "#d8c56a", t);
  }
  const t = (risk - 33) / 67;
  return lerpColor("#d8c56a", "#c4473a", t);
}

function lerpColor(a: string, b: string, t: number): string {
  const pa = hexToRgb(a);
  const pb = hexToRgb(b);
  const r = Math.round(pa[0] + (pb[0] - pa[0]) * t);
  const g = Math.round(pa[1] + (pb[1] - pa[1]) * t);
  const bl = Math.round(pa[2] + (pb[2] - pa[2]) * t);
  return `rgb(${r},${g},${bl})`;
}

function hexToRgb(hex: string): [number, number, number] {
  const h = hex.replace("#", "");
  return [
    parseInt(h.slice(0, 2), 16),
    parseInt(h.slice(2, 4), 16),
    parseInt(h.slice(4, 6), 16),
  ];
}
