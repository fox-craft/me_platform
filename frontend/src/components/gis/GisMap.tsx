"use client";

import "leaflet/dist/leaflet.css";
import { useCallback, useMemo, useState } from "react";
import L from "leaflet";
import { AttributionControl, Circle, CircleMarker, MapContainer, Popup, TileLayer } from "react-leaflet";
import { Alert, Box, Snackbar, Stack } from "@mui/material";
import { alpha } from "@mui/material/styles";
import { FilterBar } from "@/components/filters/FilterBar";
import { filterQuery } from "@/lib/dashboard/api";
import { toOutcomeFilter, useDashboardFilters } from "@/lib/dashboard/filters";
import { useProgramOptions } from "@/lib/framework/queries";
import { useSubmissionGeoJson, useSubmissionPrograms } from "@/lib/gis/queries";
import {
  BASEMAPS,
  INITIAL_OVERLAYS,
  MAP_OMITTED_FILTERS,
  OVERLAY_GAP,
  TOOLBAR_WIDTH,
  glass,
  programColors,
  refLabel,
  type LayerStyle,
  type SubmissionPointProps,
  type OverlayLayer,
} from "./map-config";
import { SubmissionTileLayer } from "./SubmissionTileLayer";
import { SubmissionClusterLayer } from "./SubmissionClusterLayer";
import { SubmissionPopup } from "./SubmissionPopup";
import { MapToolbar, type PanelKey } from "./MapToolbar";
import { LayerList } from "./LayerList";
import { MapLegend, type LegendSection } from "./MapLegend";
import { MapHeader } from "./MapHeader";

const AFRICA_CENTER: L.LatLngExpression = [2, 20];


/** The GIS page's map: Kobo submissions over a free basemap, with floating glass overlays. */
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
  // the platform filters (shared with the dashboards), as the query string both map endpoints take
  const { filters } = useDashboardFilters();
  const query = useMemo(() => filterQuery(toOutcomeFilter(filters)).replace(/^\?/, ""), [filters]);
  const [selected, setSelected] = useState<{ latlng: L.LatLng; props: SubmissionPointProps; query: string } | null>(null);
  const [location, setLocation] = useState<{ latlng: L.LatLng; accuracy: number } | null>(null);
  const [locating, setLocating] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [dismissedError, setDismissedError] = useState<string | undefined>();

  const basemap = BASEMAPS.find((b) => b.id === basemapId) ?? BASEMAPS[0];
  const layer = overlays.find((o) => o.id === "submissions")!;

  // program colours and legend: the framework's programs
  const programOptions = useProgramOptions();
  const programs = useMemo(() => programOptions.data ?? [], [programOptions.data]);
  const colorFor = useMemo(() => programColors(programs), [programs]);

  // GeoJSON is only needed for the cluster style (points come as vector tiles)
  const clustersShown = layer.visible && layer.style === "clusters";
  const clusters = useSubmissionGeoJson(query, { enabled: clustersShown });
  const clusterData = clustersShown ? (clusters.data ?? null) : null;
  const loadingClusters = clustersShown && clusters.isFetching;
  const loadError = clustersShown && clusters.error ? `Could not load submissions: ${clusters.error.message}` : undefined;

  const togglePanel = useCallback((panel: PanelKey) => setOpen((o) => ({ ...o, [panel]: !o[panel] })), []);
  const onSelect = useCallback((latlng: L.LatLng, props: SubmissionPointProps) => setSelected({ latlng, props, query }), [query]);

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

  // the legend lists the framework's programs that have submissions under the current filters, with counts;
  // names and colours come from the framework, so a new or renamed program shows up without a code change
  const programCounts = useSubmissionPrograms(query);
  const nameOf = useMemo(() => new Map(programs.map((p) => [p.code, refLabel(p)])), [programs]);
  const legendSections = useMemo<LegendSection[]>(() => {
    if (!layer.visible) return [];
    const clustered = layer.style === "clusters" && clusterData;
    const counts = new Map<string, number>(); // program code ("" = none) -> submissions
    if (clustered) {
      for (const f of clusterData.features) {
        const code = f.properties.programCode ?? "";
        counts.set(code, (counts.get(code) ?? 0) + 1);
      }
    } else {
      for (const row of programCounts.data ?? []) counts.set(row.programCode ?? "", row.count);
    }
    const total = [...counts.values()].reduce((sum, n) => sum + n, 0);
    const loading = clustered ? false : programCounts.isLoading;
    return [
      {
        id: layer.id,
        title: layer.label,
        subtitle: loading
          ? "Loading…"
          : `${clustered ? "Clusters" : "Points"} · ${total.toLocaleString()} submission${total === 1 ? "" : "s"}`,
        kind: clustered ? "cluster" : "point",
        items: [...counts.entries()]
          .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
          .map(([code, count]) => ({
            label: code ? (nameOf.get(code) ?? code) : "No program",
            color: colorFor(code || null),
            count,
          })),
        empty: loading ? undefined : "No submissions match the current filters.",
      },
    ];
  }, [layer, clusterData, programCounts.data, programCounts.isLoading, nameOf, colorFor]);

  const subtitle =
    layer.visible && layer.style === "clusters" && clusterData
      ? `${clusterData.features.length.toLocaleString()} submissions, coloured by program`
      : "Kobo submissions, coloured by program";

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
        "& .submission-cluster": { background: "none", border: "none" },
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

        {layer.visible && layer.style === "points" && (
          <SubmissionTileLayer query={query} colorFor={colorFor} onSelect={onSelect} />
        )}
        {layer.visible && layer.style === "clusters" && (
          <SubmissionClusterLayer data={clusterData} colorFor={colorFor} onSelect={onSelect} />
        )}

        {selected && selected.query === query && ( // a filter change closes the popup
          <Popup position={selected.latlng} eventHandlers={{ remove: () => setSelected(null) }}>
            <SubmissionPopup props={selected.props} color={colorFor(selected.props.programCode)} />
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
          {open.header && <MapHeader title="Map Visualization" subtitle={subtitle} loading={loadingClusters} />}
          {open.filters && (
            <Box sx={[glass, { p: 1.25 }]}>
              <FilterBar omit={MAP_OMITTED_FILTERS} />
            </Box>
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
        open={Boolean(message || (loadError && loadError !== dismissedError))}
        autoHideDuration={6000}
        onClose={() => {
          setMessage(null);
          setDismissedError(loadError);
        }}
        anchorOrigin={{ vertical: "bottom", horizontal: "center" }}
      >
        <Alert
          severity="warning"
          variant="filled"
          onClose={() => {
            setMessage(null);
            setDismissedError(loadError);
          }}
        >
          {message ?? loadError}
        </Alert>
      </Snackbar>
    </Box>
  );
}
