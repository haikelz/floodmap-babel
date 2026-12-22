export type FloodType = "banjir" | "rob" | "bandang";

export interface Source {
  id: string;
  url: string;
  title?: string;
}

export interface FloodEvent {
  id: string;
  /** YYYY-MM-DD, or YYYY when the source gives only the year. */
  date: string;
  type: FloodType;
  kab: string;
  kec?: string;
  desa?: string[];
  place?: string;
  houses?: number;
  people?: number;
  depth_cm?: number;
  note?: string;
  sources: Source[];
  lat?: number;
  lon?: number;
}

export interface Rawan {
  type: FloodType;
  year: string;
  title: string;
  url: string;
}

export interface Desa {
  name: string;
  kec: string;
  kecId: string;
  kab: string;
  kelurahan: boolean;
  people: number | null;
  areaHa: number | null;
  /** Share of the desa in InaRISK hazard classes rendah, sedang, tinggi. */
  hazardPct: [number, number, number] | null;
  lowlandPct: number;
  kolong: number;
  events: string[];
  rawan: Rawan[];
  bmkg: { start: string; end: string; url: string }[];
}

export interface SourceInfo {
  id: string;
  title: string;
  publisher: string;
  url: string;
  detail: string;
}

export interface Meta {
  built: string;
  overlays: Record<string, [number, number, number, number]>;
  robThresholdM: number;
  kabupaten: Record<string, { name: string; records: string }>;
  sources: SourceInfo[];
}

export interface RobWarning {
  fetched: string;
  start: string;
  end: string;
  /** Kemendagri kecamatan code, such as 19.05.01. */
  kecamatan: { id: string; name: string }[];
  days: { date: string; kecamatan: string[] }[];
  stale?: boolean;
}

export interface Layers {
  hazard: boolean;
  events: boolean;
  lowland: boolean;
  bmkg: boolean;
  robEvents: boolean;
  kolong: boolean;
}
