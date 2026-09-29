import { alpha, type Theme } from "@mui/material/styles";

// ---- data ----

export interface Ref {
  id: string;
  code: string;
  name: string;
}

/** Filters over /v2/data-logs/{geojson,tiles}; every one is optional. */
export interface DataLogFilters {
  programId?: string;
  projectId?: string;
  assetUid?: string;
  latestOnly: boolean;
}

export const DEFAULT_FILTERS: DataLogFilters = { latestOnly: true };

export interface DataLogPointProps {
  dataLogId: string;
  pointIndex: number;
  projectId: string | null;
  projectCode: string | null;
  programId: string | null;
  programCode: string | null;
  assetUid: string | null;
  submissionCount: number | null;
  createdDate: string | null;
}

/** "CODE — Name", or just the code when no separate name is known. */
export function refLabel(ref: Ref): string {
  return ref.name && ref.name !== ref.code ? `${ref.code} — ${ref.name}` : ref.code;
}

/** Programs and projects that have points, from a data-log FeatureCollection. */
export function refsFromFeatures(features: { properties: DataLogPointProps }[]): { programs: Ref[]; projects: Ref[] } {
  const programs = new Map<string, Ref>();
  const projects = new Map<string, Ref>();
  for (const { properties: p } of features) {
    if (p.programId && p.programCode) programs.set(p.programId, { id: p.programId, code: p.programCode, name: p.programCode });
    if (p.projectId && p.projectCode) projects.set(p.projectId, { id: p.projectId, code: p.projectCode, name: p.projectCode });
  }
  const byCode = (a: Ref, b: Ref) => a.code.localeCompare(b.code);
  return { programs: [...programs.values()].sort(byCode), projects: [...projects.values()].sort(byCode) };
}

/** Query string for the data-log map endpoints; unset filters are left out. */
export function filterQuery(filters: DataLogFilters): string {
  const params = new URLSearchParams();
  if (filters.programId) params.set("programId", filters.programId);
  if (filters.projectId) params.set("projectId", filters.projectId);
  if (filters.assetUid?.trim()) params.set("assetUid", filters.assetUid.trim());
  if (!filters.latestOnly) params.set("latestOnly", "false");
  return params.toString();
}
export const DATA_LOG_GEOJSON_PATH = "/v2/data-logs/geojson";
/**
 * Tiles are fetched by the map itself through the BFF proxy (app/api/backend), which attaches
 * the signed-in user's access token server-side, so the backend scopes the points to what the
 * user may see and the token never reaches browser code. The proxy passes the backend's
 * Cache-Control (private, 5 min) through, so the browser caches tiles.
 */
export const DATA_LOG_TILE_URL = "/api/backend/v2/data-logs/tiles/{z}/{x}/{y}.mvt";
export const DATA_LOG_TILE_LAYER = "data_logs";

// ---- layers ----

export type LayerStyle = "points" | "clusters";

export interface OverlayLayer {
  id: string;
  label: string;
  description: string;
  visible: boolean;
  /** points: vector tiles (MVT); clusters: GeoJSON clustered in the browser */
  style: LayerStyle;
}

/** Overlays shown in the layer list; add future layers here. */
export const INITIAL_OVERLAYS: OverlayLayer[] = [
  {
    id: "data-logs",
    label: "Data logs",
    description: "Kobo submission locations, coloured by program",
    visible: true,
    style: "points",
  },
];

export interface Basemap {
  id: string;
  label: string;
  url: string;
  attribution: string;
  maxZoom: number;
  subdomains?: string;
  /** preview swatch colour for the layer list */
  swatch: string;
}

/** Free basemaps that need no API key. */
export const BASEMAPS: Basemap[] = [
  {
    id: "carto-voyager",
    label: "Voyager",
    url: "https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png",
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>',
    maxZoom: 20,
    subdomains: "abcd",
    swatch: "#e9e4d8",
  },
  {
    id: "carto-positron",
    label: "Light",
    url: "https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png",
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>',
    maxZoom: 20,
    subdomains: "abcd",
    swatch: "#f2f2f0",
  },
  {
    id: "carto-dark",
    label: "Dark",
    url: "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png",
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>',
    maxZoom: 20,
    subdomains: "abcd",
    swatch: "#262a33",
  },
  {
    id: "osm",
    label: "OpenStreetMap",
    url: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    maxZoom: 19,
    swatch: "#aad3df",
  },
  {
    id: "opentopomap",
    label: "Topographic",
    url: "https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png",
    attribution: 'Map data &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>, SRTM | style &copy; <a href="https://opentopomap.org">OpenTopoMap</a> (CC-BY-SA)',
    maxZoom: 17,
    subdomains: "abc",
    swatch: "#cfd8b0",
  },
];

// ---- styling by program ----

/** Distinct, colour-blind-aware categorical palette that reads on light and dark basemaps. */
const PROGRAM_PALETTE = [
  "#f26522", "#1f77b4", "#2ca02c", "#9467bd", "#d62728", "#17becf",
  "#bcbd22", "#e377c2", "#8c564b", "#ff9896", "#98df8a", "#aec7e8",
  "#ffbb78", "#c5b0d5", "#7f7f7f", "#393b79",
];
export const UNASSIGNED_COLOR = "#9aa7ba";

/** Stable colour per program code: by position in the (sorted) program list, hash as fallback. */
export function programColors(programs: Ref[]): (code: string | null | undefined) => string {
  const byCode = new Map<string, string>();
  [...programs]
    .sort((a, b) => a.code.localeCompare(b.code))
    .forEach((p, i) => byCode.set(p.code, PROGRAM_PALETTE[i % PROGRAM_PALETTE.length]));
  return (code) => {
    if (!code) return UNASSIGNED_COLOR;
    const known = byCode.get(code);
    if (known) return known;
    let hash = 0;
    for (const ch of code) hash = (hash * 31 + ch.charCodeAt(0)) | 0;
    return PROGRAM_PALETTE[Math.abs(hash) % PROGRAM_PALETTE.length];
  };
}

// ---- overlay chrome ----

/** Spacing between the map edge and the floating overlays, and the toolbar's width. */
export const OVERLAY_GAP = 12;
export const TOOLBAR_WIDTH = 44;

/** Semi-transparent "glass" surface for everything floating over the map. */
export const glass = (theme: Theme) => ({
  bgcolor: alpha(theme.palette.background.paper, theme.palette.mode === "dark" ? 0.62 : 0.72),
  backdropFilter: "blur(14px) saturate(160%)",
  WebkitBackdropFilter: "blur(14px) saturate(160%)",
  border: `1px solid ${alpha(theme.palette.mode === "dark" ? "#ffffff" : theme.palette.brand.navy, 0.12)}`,
  boxShadow: `0 8px 24px ${alpha("#000", theme.palette.mode === "dark" ? 0.35 : 0.12)}`,
  borderRadius: 2,
  color: "text.primary",
});
