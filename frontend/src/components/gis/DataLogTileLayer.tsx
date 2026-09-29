"use client";

import { useEffect, useRef } from "react";
import L from "leaflet";
import { useMap } from "react-leaflet";
import { VectorTile } from "@mapbox/vector-tile";
import { PbfReader } from "pbf";
import {
  DATA_LOG_TILE_LAYER,
  DATA_LOG_TILE_URL,
  filterQuery,
  type DataLogFilters,
  type DataLogPointProps,
} from "./map-config";

interface DrawnPoint {
  x: number; // css px within the tile
  y: number;
  props: DataLogPointProps;
}

const TILE_SIZE = 256;
const HIT_RADIUS = 8;

function pointRadius(zoom: number) {
  return zoom < 5 ? 2.5 : zoom < 8 ? 3.5 : zoom < 12 ? 4.5 : 5.5;
}

/** MVT attributes are snake_case strings; map them onto the GeoJSON property names. */
function toProps(p: Record<string, number | string | boolean>): DataLogPointProps {
  const s = (k: string) => (p[k] == null ? null : String(p[k]));
  return {
    dataLogId: String(p.id ?? ""),
    pointIndex: 0,
    projectId: s("project_id"),
    projectCode: s("project_code"),
    programId: s("program_id"),
    programCode: s("program_code"),
    assetUid: s("asset_uid"),
    submissionCount: p.submission_count == null ? null : Number(p.submission_count),
    createdDate: s("created_date"),
  };
}

/**
 * Data logs as vector tiles (GET /v2/data-logs/tiles/{z}/{x}/{y}.mvt), drawn on canvas
 * tiles and coloured by program. Clicking a point calls onSelect with its data log.
 */
export function DataLogTileLayer({
  filters,
  colorFor,
  onSelect,
}: {
  filters: DataLogFilters;
  colorFor: (programCode: string | null | undefined) => string;
  onSelect: (latlng: L.LatLng, props: DataLogPointProps) => void;
}) {
  const map = useMap();
  const onSelectRef = useRef(onSelect);
  useEffect(() => {
    onSelectRef.current = onSelect;
  }, [onSelect]);

  useEffect(() => {
    const query = filterQuery(filters);
    const drawn = new Map<string, DrawnPoint[]>(); // "z/x/y" -> points
    const aborts = new Map<string, AbortController>();
    const dpr = window.devicePixelRatio || 1;

    const Layer = L.GridLayer.extend({
      createTile(coords: L.Coords, done: L.DoneCallback) {
        const canvas = document.createElement("canvas");
        canvas.width = TILE_SIZE * dpr;
        canvas.height = TILE_SIZE * dpr;
        const key = `${coords.z}/${coords.x}/${coords.y}`;
        const abort = new AbortController();
        aborts.set(key, abort);
        const url =
          DATA_LOG_TILE_URL.replace("{z}", String(coords.z))
            .replace("{x}", String(coords.x))
            .replace("{y}", String(coords.y)) + (query ? `?${query}` : "");

        fetch(url, { signal: abort.signal })
          .then(async (res) => {
            if (res.status !== 200) return; // 204: empty tile; errors: leave it blank
            const tile = new VectorTile(new PbfReader(await res.arrayBuffer()));
            const layer = tile.layers[DATA_LOG_TILE_LAYER];
            if (!layer) return;
            const ctx = canvas.getContext("2d");
            if (!ctx) return;
            ctx.scale(dpr, dpr);
            const radius = pointRadius(coords.z);
            const scale = TILE_SIZE / layer.extent;
            const points: DrawnPoint[] = [];
            for (let i = 0; i < layer.length; i++) {
              const feature = layer.feature(i);
              const props = toProps(feature.properties);
              ctx.fillStyle = colorFor(props.programCode);
              ctx.strokeStyle = "rgba(255,255,255,0.9)";
              ctx.lineWidth = 1;
              for (const ring of feature.loadGeometry()) {
                for (const pt of ring) {
                  const x = pt.x * scale;
                  const y = pt.y * scale;
                  ctx.beginPath();
                  ctx.arc(x, y, radius, 0, Math.PI * 2);
                  ctx.fill();
                  ctx.stroke();
                  points.push({ x, y, props });
                }
              }
            }
            drawn.set(key, points);
          })
          .catch(() => undefined) // aborted or network error: blank tile
          .finally(() => {
            aborts.delete(key);
            done(undefined, canvas);
          });
        return canvas;
      },
    });

    const GridLayer = Layer as unknown as new (options: L.GridLayerOptions) => L.GridLayer;
    const layer = new GridLayer({ tileSize: TILE_SIZE, pane: "overlayPane", maxZoom: 22 });
    layer.on("tileunload", (e: L.TileEvent) => {
      const key = `${e.coords.z}/${e.coords.x}/${e.coords.y}`;
      aborts.get(key)?.abort();
      aborts.delete(key);
      drawn.delete(key);
    });

    const onClick = (e: L.LeafletMouseEvent) => {
      const z = map.getZoom();
      const p = map.project(e.latlng, z);
      const tx = Math.floor(p.x / TILE_SIZE);
      const ty = Math.floor(p.y / TILE_SIZE);
      const points = drawn.get(`${z}/${tx}/${ty}`);
      if (!points) return;
      const lx = p.x - tx * TILE_SIZE;
      const ly = p.y - ty * TILE_SIZE;
      let best: DrawnPoint | undefined;
      let bestDist = HIT_RADIUS * HIT_RADIUS;
      for (const pt of points) {
        const d = (pt.x - lx) ** 2 + (pt.y - ly) ** 2;
        if (d <= bestDist) {
          best = pt;
          bestDist = d;
        }
      }
      if (best) {
        const latlng = map.unproject(L.point(tx * TILE_SIZE + best.x, ty * TILE_SIZE + best.y), z);
        onSelectRef.current(latlng, best.props);
      }
    };

    layer.addTo(map);
    map.on("click", onClick);
    return () => {
      map.off("click", onClick);
      aborts.forEach((a) => a.abort());
      layer.remove();
    };
  }, [map, filters, colorFor]);

  return null;
}
