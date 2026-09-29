"use client";

import "leaflet/dist/leaflet.css";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import L from "leaflet";
import { AttributionControl, Circle, CircleMarker, MapContainer, Popup, TileLayer } from "react-leaflet";
import type { FeatureCollection, Point } from "geojson";
import { Alert, Box, Snackbar, Stack } from "@mui/material";
import { alpha } from "@mui/material/styles";
import { apiGet } from "@/lib/api-client";
import {
  BASEMAPS,
  DATA_LOG_GEOJSON_PATH,
  DEFAULT_FILTERS,
  INITIAL_OVERLAYS,
  OVERLAY_GAP,
  TOOLBAR_WIDTH,
  filterQuery,
  programColors,
  refLabel,
  refsFromFeatures,
  type DataLogFilters,
  type DataLogPointProps,
  type LayerStyle,
  type OverlayLayer,
  type Ref,
} from "./map-config";
import { DataLogTileLayer } from "./DataLogTileLayer";
import { DataLogClusterLayer } from "./DataLogClusterLayer";
import { DataLogPopup } from "./DataLogPopup";
import { MapToolbar, type PanelKey } from "./MapToolbar";
import { LayerList } from "./LayerList";
import { MapLegend, type LegendSection } from "./MapLegend";
import { MapHeader } from "./MapHeader";
import { MapFilterPanel } from "./MapFilterPanel";

type DataLogCollection = FeatureCollection<Point, DataLogPointProps>;

const AFRICA_CENTER: L.LatLngExpression = [2, 20];


/** The GIS page's map: data logs over a free basemap, with floating glass overlays. */
export default function GisMap() {
  const [map, setMap] = useState<L.Map | null>(null);
  const [overlays, setOverlays] = useState<OverlayLayer[]>(INITIAL_OVERLAYS);
  const [basemapId, setBasemapId] = useState(BASEMAPS[3].id);
  const [open, setOpen] = useState<Record<PanelKey, boolean>>({
    layers: false,
    legend: true,
    filters: true,
    header: true,
  });
  const [filters, setFilters] = useState<DataLogFilters>(DEFAULT_FILTERS);
  const [catalog, setCatalog] = useState<{ programs: Ref[]; projects: Ref[] }>({ programs: [], projects: [] });
  const { programs, projects } = catalog;
  const [selected, setSelected] = useState<{ latlng: L.LatLng; props: DataLogPointProps } | null>(null);
  const [location, setLocation] = useState<{ latlng: L.LatLng; accuracy: number } | null>(null);
  const [locating, setLocating] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [dismissedError, setDismissedError] = useState<string | undefined>();

  const basemap = BASEMAPS.find((b) => b.id === basemapId) ?? BASEMAPS[0];
  const dataLogs = overlays.find((o) => o.id === "data-logs")!;
  const colorFor = useMemo(() => programColors(programs), [programs]);

  // GeoJSON responses by query string, so the unfiltered collection is fetched once and
  // shared by the filter options and the (unfiltered) cluster view
  const geoJsonCache = useRef(new Map<string, Promise<DataLogCollection>>());
  const fetchGeoJson = useCallback((query: string) => {
    let request = geoJsonCache.current.get(query);
    if (!request) {
      request = apiGet<DataLogCollection>(`${DATA_LOG_GEOJSON_PATH}${query ? `?${query}` : ""}`);
      request.catch(() => geoJsonCache.current.delete(query)); // retry on the next use
      geoJsonCache.current.set(query, request);
    }
    return request;
  }, []);

  // filter options and program colours: the programs and projects that have points
  useEffect(() => {
    fetchGeoJson(filterQuery(DEFAULT_FILTERS))
      .then((data) => setCatalog(refsFromFeatures(data.features)))
      .catch((e: Error) => setMessage(`Could not load data logs: ${e.message}`));
  }, [fetchGeoJson]);

  // GeoJSON is only needed for the cluster style; keyed by the query so stale responses are ignored
  const geoJsonQuery = dataLogs.visible && dataLogs.style === "clusters" ? filterQuery(filters) : null;
  const [geoJson, setGeoJson] = useState<{ query: string; data: DataLogCollection | null; error?: string } | null>(null);
  useEffect(() => {
    if (geoJsonQuery === null) return;
    let cancelled = false;
    fetchGeoJson(geoJsonQuery)
      .then((data) => !cancelled && setGeoJson({ query: geoJsonQuery, data }))
      .catch((e: Error) => !cancelled && setGeoJson({ query: geoJsonQuery, data: null, error: e.message }));
    return () => {
      cancelled = true;
    };
  }, [geoJsonQuery, fetchGeoJson]);
  const clusterData = geoJson && geoJson.query === geoJsonQuery ? geoJson.data : null;
  const loadingClusters = geoJsonQuery !== null && geoJson?.query !== geoJsonQuery;
  const clusterError = geoJson && geoJson.query === geoJsonQuery ? geoJson.error : undefined;

  const togglePanel = useCallback((panel: PanelKey) => setOpen((o) => ({ ...o, [panel]: !o[panel] })), []);
  const onSelect = useCallback((latlng: L.LatLng, props: DataLogPointProps) => setSelected({ latlng, props }), []);
  const onFiltersChange = useCallback((next: DataLogFilters) => {
    setSelected(null);
    setFilters(next);
  }, []);

  const locate = useCallback(() => {
    if (!map) return;
    setLocating(true);
    map.once("locationfound", (e: L.LocationEvent) => {
      setLocating(false);
      setLocation({ latlng: e.latlng, accuracy: e.accuracy });
    });
    map.once("locationerror", (e: L.ErrorEvent) => {
      setLocating(false);
      setMessage(`Could not find your location: ${e.message}`);
    });
    map.locate({ setView: true, maxZoom: 13, enableHighAccuracy: true });
  }, [map]);

  const legendSections = useMemo<LegendSection[]>(() => {
    if (!dataLogs.visible) return [];
    const selectedProgram = programs.find((p) => p.id === filters.programId);
    if (dataLogs.style === "clusters" && clusterData) {
      const counts = new Map<string, number>();
      for (const f of clusterData.features) {
        const code = f.properties.programCode ?? "";
        counts.set(code, (counts.get(code) ?? 0) + 1);
      }
      return [
        {
          id: dataLogs.id,
          title: dataLogs.label,
          subtitle: `Clusters · ${clusterData.features.length.toLocaleString()} submissions`,
          kind: "cluster",
          items: [...counts.entries()]
            .sort((a, b) => b[1] - a[1])
            .map(([code, count]) => ({
              label: code || "No program",
              color: colorFor(code || null),
              count,
            })),
        },
      ];
    }
    const shown = selectedProgram ? [selectedProgram] : programs;
    return [
      {
        id: dataLogs.id,
        title: dataLogs.label,
        subtitle: "Points · vector tiles, by program",
        kind: "point",
        items: [
          ...shown.map((p) => ({ label: refLabel(p), color: colorFor(p.code) })),
          ...(selectedProgram ? [] : [{ label: "No program", color: colorFor(null) }]),
        ],
      },
    ];
  }, [dataLogs, clusterData, programs, filters.programId, colorFor]);

  const subtitle =
    dataLogs.visible && dataLogs.style === "clusters" && clusterData
      ? `${clusterData.features.length.toLocaleString()} Kobo submission locations, coloured by program`
      : "Kobo submission locations, coloured by program";

  return (
    <Box
      sx={(theme) => ({
        position: "relative",
        flex: 1,
        minHeight: 0,
        borderRadius: 2.5,
        overflow: "hidden",
        border: `1px solid ${theme.palette.divider}`,
        bgcolor: "background.paper",
        "& .leaflet-container": {
          width: "100%",
          height: "100%",
          fontFamily: theme.typography.fontFamily,
          bgcolor: theme.palette.mode === "dark" ? "#0b1622" : "#dfe6ee",
        },
        // popups and attribution in the same glass as the overlays
        "& .leaflet-popup-content-wrapper, & .leaflet-popup-tip": {
          bgcolor: alpha(theme.palette.background.paper, 0.82),
          backdropFilter: "blur(14px)",
          color: theme.palette.text.primary,
          boxShadow: `0 8px 24px ${alpha("#000", 0.3)}`,
        },
        "& .leaflet-popup-content-wrapper": { borderRadius: 2 },
        "& .leaflet-popup-close-button": { color: `${theme.palette.text.secondary} !important` },
        "& .leaflet-control-attribution": {
          bgcolor: `${alpha(theme.palette.background.paper, 0.6)} !important`,
          backdropFilter: "blur(8px)",
          color: theme.palette.text.secondary,
          borderTopRightRadius: 6,
          "& a": { color: theme.palette.text.primary },
        },
        "& .datalog-cluster": { background: "none", border: "none" },
      })}
    >
      <MapContainer
        ref={setMap}
        center={AFRICA_CENTER}
        zoom={3}
        minZoom={2}
        zoomControl={false}
        attributionControl={false}
        worldCopyJump
      >
        <AttributionControl position="bottomleft" prefix={false} />
        <TileLayer
          key={basemap.id}
          url={basemap.url}
          attribution={basemap.attribution}
          maxZoom={basemap.maxZoom}
          subdomains={basemap.subdomains ?? "abc"}
        />

        {dataLogs.visible && dataLogs.style === "points" && (
          <DataLogTileLayer filters={filters} colorFor={colorFor} onSelect={onSelect} />
        )}
        {dataLogs.visible && dataLogs.style === "clusters" && (
          <DataLogClusterLayer data={clusterData} colorFor={colorFor} onSelect={onSelect} />
        )}

        {selected && (
          <Popup position={selected.latlng} eventHandlers={{ remove: () => setSelected(null) }}>
            <DataLogPopup props={selected.props} color={colorFor(selected.props.programCode)} />
          </Popup>
        )}

        {location && (
          <>
            <Circle
              center={location.latlng}
              radius={location.accuracy}
              pathOptions={{ color: "#1f77b4", weight: 1, fillOpacity: 0.12 }}
            />
            <CircleMarker
              center={location.latlng}
              radius={7}
              pathOptions={{ color: "#ffffff", weight: 2, fillColor: "#1f77b4", fillOpacity: 1 }}
            />
          </>
        )}
      </MapContainer>

      {/* header and filters stacked at the top left; the filters move up when the header is off */}
      {(open.header || open.filters) && (
        <Stack
          spacing={1}
          sx={{
            position: "absolute",
            top: OVERLAY_GAP,
            left: OVERLAY_GAP,
            zIndex: 1000,
            width: {
              xs: `calc(100% - ${TOOLBAR_WIDTH + OVERLAY_GAP * 3}px)`,
              md: `calc(50% - ${OVERLAY_GAP * 1.5}px)`,
            },
            maxWidth: 640,
            maxHeight: `calc(100% - ${OVERLAY_GAP * 2}px)`,
            overflowY: "auto",
          }}
        >
          {open.header && <MapHeader title="GIS Map" subtitle={subtitle} loading={loadingClusters} />}
          {open.filters && (
            <MapFilterPanel
              filters={filters}
              onChange={onFiltersChange}
              programs={programs}
              projects={projects}
              onClose={() => togglePanel("filters")}
            />
          )}
        </Stack>
      )}

      <MapToolbar
        onZoomIn={() => map?.zoomIn()}
        onZoomOut={() => map?.zoomOut()}
        onLocate={locate}
        locating={locating}
        open={open}
        onToggle={togglePanel}
      />

      {open.layers && (
        <LayerList
          overlays={overlays}
          onToggleOverlay={(id) =>
            setOverlays((all) => all.map((o) => (o.id === id ? { ...o, visible: !o.visible } : o)))
          }
          onStyleChange={(id, style: LayerStyle) => {
            setSelected(null);
            setOverlays((all) => all.map((o) => (o.id === id ? { ...o, style } : o)));
          }}
          basemapId={basemapId}
          onBasemapChange={setBasemapId}
          onClose={() => togglePanel("layers")}
        />
      )}

      {open.legend && <MapLegend sections={legendSections} />}

      <Snackbar
        open={Boolean(message || (clusterError && clusterError !== dismissedError))}
        autoHideDuration={6000}
        onClose={() => {
          setMessage(null);
          setDismissedError(clusterError);
        }}
        anchorOrigin={{ vertical: "bottom", horizontal: "center" }}
      >
        <Alert
          severity="warning"
          variant="filled"
          onClose={() => {
            setMessage(null);
            setDismissedError(clusterError);
          }}
        >
          {message ?? `Could not load data logs: ${clusterError}`}
        </Alert>
      </Snackbar>
    </Box>
  );
}
