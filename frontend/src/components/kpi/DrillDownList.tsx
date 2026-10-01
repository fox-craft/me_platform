"use client";

import * as React from "react";
import NextLink from "next/link";
import {
  Alert,
  Box,
  Button,
  Card,
  CardActionArea,
  InputAdornment,
  MenuItem,
  Skeleton,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import ChevronRightRoundedIcon from "@mui/icons-material/ChevronRightRounded";
import SearchRoundedIcon from "@mui/icons-material/SearchRounded";
import { KpiStatusDots } from "./KpiStatusDots";

export interface DrillDownItem {
  id: string;
  /** where selecting the card goes */
  href: string;
  name: string;
  code: string;
  /** e.g. "3 projects · 8 KPIs · 2023–2025" */
  caption: string;
  onTrack: number;
  atRisk: number;
  offTrack: number;
}

/** Cards shown at first, and how many "Show more" adds. */
const STEP = 5;
const SIZES = [5, 10, 20, 50];
/** The "All" choice of the size selector. */
const ALL = Number.MAX_SAFE_INTEGER;

/**
 * The drill-down column of a dashboard: the programs (institution level) or projects (program
 * level) as cards leading one level down, each with its KPI status counts. The list can be long,
 * so it shows a few cards at a time: a size selector and a "Show more" button reveal the rest,
 * and a search over name and code narrows it (all on the loaded cards, no request).
 */
export function DrillDownList({
  title,
  items,
  loading = false,
  error,
  emptyText,
  note,
}: {
  /** plural: "Programs", "Projects" */
  title: string;
  items: DrillDownItem[] | undefined;
  loading?: boolean;
  error?: Error | null;
  emptyText: string;
  /** how the cards relate to the figures of the page */
  note?: React.ReactNode;
}) {
  const [search, setSearch] = React.useState("");
  // the size picked in the selector, and how many cards are shown ("Show more" goes past the size)
  const [size, setSize] = React.useState(STEP);
  const [limit, setLimit] = React.useState(STEP);
  const term = search.trim().toLowerCase();
  const all = items ?? [];
  const matching = term
    ? all.filter((i) => i.name.toLowerCase().includes(term) || i.code.toLowerCase().includes(term))
    : all;
  const shown = matching.slice(0, limit);
  const what = title.toLowerCase();

  return (
    <Stack spacing={1.5}>
      <Stack direction="row" sx={{ justifyContent: "space-between", alignItems: "center" }}>
        <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
          {title}
        </Typography>
        <Typography variant="caption" color="text.secondary">
          select to drill down
        </Typography>
      </Stack>

      <TextField
        size="small"
        placeholder={`Search ${what}`}
        value={search}
        onChange={(e) => {
          setSearch(e.target.value);
          // a new search starts from the top of the list again
          setLimit(size);
        }}
        slotProps={{
          input: {
            startAdornment: (
              <InputAdornment position="start">
                <SearchRoundedIcon fontSize="small" />
              </InputAdornment>
            ),
          },
          htmlInput: { "aria-label": `Search ${what}` },
        }}
        fullWidth
      />

      {items && (
        <Stack direction="row" spacing={1} sx={{ justifyContent: "space-between", alignItems: "center" }}>
          <Typography variant="caption" color="text.secondary" className="tabular-nums" aria-live="polite">
            Displaying {shown.length} out of {matching.length}
            {term ? ` matching (${all.length} in total)` : ""}
          </Typography>
          <TextField
            select
            size="small"
            variant="standard"
            value={size}
            onChange={(e) => {
              setSize(Number(e.target.value));
              setLimit(Number(e.target.value));
            }}
            slotProps={{ htmlInput: { "aria-label": `${title} shown at a time` }, input: { disableUnderline: true } }}
            sx={{ "& .MuiSelect-select": { typography: "caption", py: 0 } }}
          >
            {SIZES.map((n) => (
              <MenuItem key={n} value={n}>
                Show {n}
              </MenuItem>
            ))}
            <MenuItem value={ALL}>Show all</MenuItem>
          </TextField>
        </Stack>
      )}

      {error && (
        <Alert severity="error">
          Could not load the {what}: {error.message}
        </Alert>
      )}
      {loading && Array.from({ length: 4 }, (_, i) => <Skeleton key={i} variant="rounded" height={88} />)}

      {shown.map((item) => (
        <Card key={item.id} variant="outlined">
          <CardActionArea component={NextLink} href={item.href} sx={{ p: 2 }}>
            <Stack direction="row" sx={{ justifyContent: "space-between", alignItems: "flex-start" }}>
              <Stack spacing={0.5} sx={{ minWidth: 0 }}>
                <Typography variant="body2" sx={{ fontWeight: 700 }} noWrap title={item.name}>
                  {item.name}{" "}
                  <Typography component="span" variant="caption" color="text.secondary">
                    ({item.code})
                  </Typography>
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  {item.caption}
                </Typography>
                <Box sx={{ pt: 0.5 }}>
                  <KpiStatusDots onTrack={item.onTrack} atRisk={item.atRisk} offTrack={item.offTrack} />
                </Box>
              </Stack>
              <ChevronRightRoundedIcon fontSize="small" color="action" />
            </Stack>
          </CardActionArea>
        </Card>
      ))}
      {shown.length < matching.length && (
        <Button size="small" onClick={() => setLimit((n) => n + STEP)}>
          Show more ({Math.min(STEP, matching.length - shown.length)} of {matching.length - shown.length} remaining)
        </Button>
      )}
      {items && !loading && shown.length === 0 && (
        <Typography variant="body2" color="text.secondary">
          {all.length === 0 ? emptyText : `No ${what} match "${search.trim()}".`}
        </Typography>
      )}

      {note && (
        <Box
          sx={{ p: 2, borderRadius: 2, bgcolor: "statusOnTrack.light", border: "1px solid", borderColor: "divider" }}
        >
          <Typography variant="caption" sx={{ color: "statusOnTrack.dark" }}>
            {note}
          </Typography>
        </Box>
      )}
    </Stack>
  );
}
