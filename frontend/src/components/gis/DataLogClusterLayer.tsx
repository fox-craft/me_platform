"use client";

import { useCallback, useMemo, useState } from "react";
import L from "leaflet";
import { CircleMarker, Marker, useMap, useMapEvents } from "react-leaflet";
import Supercluster, { type ClusterProperties } from "supercluster";
import type { FeatureCollection, Point } from "geojson";
import type { DataLogPointProps } from "./map-config";

type ClusterProps = { programs: Record<string, number> };

/** A ring whose arcs show the cluster's mix of programs, with the count in the middle. */
function clusterIcon(count: number, programs: Record<string, number>, colorFor: (c: string) => string) {
  const size = Math.round(Math.min(64, 26 + Math.log10(count) * 14));
  let start = 0;
  const stops = Object.entries(programs)
    .sort((a, b) => b[1] - a[1])
    .map(([code, n]) => {
      const end = start + (n / count) * 360;
      const stop = `${colorFor(code)} ${start}deg ${end}deg`;
      start = end;
      return stop;
    })
    .join(", ");
  const label = count >= 1000 ? `${(count / 1000).toFixed(count >= 10000 ? 0 : 1)}k` : String(count);
  return L.divIcon({
    className: "datalog-cluster",
    iconSize: [size, size],
    html: `<div style="width:${size}px;height:${size}px;border-radius:50%;background:conic-gradient(${stops});
      display:flex;align-items:center;justify-content:center;box-shadow:0 2px 8px rgba(0,0,0,.35)">
      <div style="width:${size - 10}px;height:${size - 10}px;border-radius:50%;background:rgba(7,22,42,.82);
        color:#fff;font:600 ${size > 40 ? 13 : 11}px/1 var(--font-public-sans),sans-serif;
        display:flex;align-items:center;justify-content:center">${label}</div></div>`,
  });
}

/**
 * Data logs as clusters: the GeoJSON FeatureCollection (one point per submission),
 * clustered in the browser with supercluster. Unclustered points are coloured by program.
 */
export function DataLogClusterLayer({
  data,
  colorFor,
  onSelect,
}: {
  data: FeatureCollection<Point, DataLogPointProps> | null;
  colorFor: (programCode: string | null | undefined) => string;
  onSelect: (latlng: L.LatLng, props: DataLogPointProps) => void;
}) {
  const map = useMap();
  const index = useMemo(() => {
    const sc = new Supercluster<DataLogPointProps, ClusterProps>({
      radius: 60,
      maxZoom: 16,
      map: (p) => ({ programs: { [p.programCode ?? ""]: 1 } }),
      reduce: (acc, p) => {
        for (const [code, n] of Object.entries(p.programs)) acc.programs[code] = (acc.programs[code] ?? 0) + n;
      },
    });
    sc.load(data?.features ?? []);
    return sc;
  }, [data]);

  const viewport = useCallback(() => {
    const b = map.getBounds();
    return {
      bbox: [b.getWest(), b.getSouth(), b.getEast(), b.getNorth()] as [number, number, number, number],
      zoom: Math.round(map.getZoom()),
    };
  }, [map]);

  const [view, setView] = useState(viewport);
  useMapEvents({ moveend: () => setView(viewport()) });

  const clusters = useMemo(() => {
    const [w, s, e, n] = view.bbox;
    // clamp: supercluster wants longitudes within ±180
    return index.getClusters([Math.max(-180, w), Math.max(-85, s), Math.min(180, e), Math.min(85, n)], view.zoom);
  }, [index, view]);

  return (
    <>
      {clusters.map((f) => {
        const [lon, lat] = f.geometry.coordinates;
        const props = f.properties as (DataLogPointProps | (ClusterProps & ClusterProperties));
        if ("cluster" in props && props.cluster) {
          return (
            <Marker
              key={`c-${props.cluster_id}`}
              position={[lat, lon]}
              icon={clusterIcon(props.point_count, props.programs, (c) => colorFor(c || null))}
              eventHandlers={{
                click: () =>
                  map.flyTo([lat, lon], Math.min(index.getClusterExpansionZoom(props.cluster_id), 18), {
                    duration: 0.5,
                  }),
              }}
            />
          );
        }
        const point = props as DataLogPointProps;
        return (
          <CircleMarker
            key={`p-${point.dataLogId}-${point.pointIndex}`}
            center={[lat, lon]}
            radius={6}
            pathOptions={{ color: "#ffffff", weight: 1.5, fillColor: colorFor(point.programCode), fillOpacity: 0.95 }}
            eventHandlers={{ click: (e) => onSelect(e.latlng, point) }}
          />
        );
      })}
    </>
  );
}
