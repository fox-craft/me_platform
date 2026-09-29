"use client";

import * as React from "react";
import {
  Accordion,
  AccordionDetails,
  AccordionSummary,
  Box,
  Checkbox,
  Chip,
  FormControlLabel,
  Stack,
  Tooltip,
  Typography,
} from "@mui/material";
import ExpandMoreRoundedIcon from "@mui/icons-material/ExpandMoreRounded";
import type { PermissionCatalog } from "@/types/iam";

/**
 * Permission checkboxes grouped by catalog category. `locked` codes are shown checked
 * and disabled (e.g. what a user's roles already grant), with lockedLabel as tooltip.
 */
export function PermissionPicker({
  catalog,
  value,
  onChange,
  locked = [],
  lockedLabel = "Granted by role",
  disabled = false,
}: {
  catalog: PermissionCatalog;
  value: string[];
  onChange: (codes: string[]) => void;
  locked?: string[];
  lockedLabel?: string;
  disabled?: boolean;
}) {
  const selected = React.useMemo(() => new Set(value), [value]);
  const lockedSet = React.useMemo(() => new Set(locked), [locked]);

  function toggle(code: string) {
    const next = new Set(selected);
    if (next.has(code)) next.delete(code);
    else next.add(code);
    onChange([...next]);
  }

  function toggleCategory(codes: string[], checked: boolean) {
    const next = new Set(selected);
    codes.filter((c) => !lockedSet.has(c)).forEach((c) => (checked ? next.add(c) : next.delete(c)));
    onChange([...next]);
  }

  return (
    <Box>
      {Object.entries(catalog).map(([category, permissions]) => {
        const codes = permissions.map((p) => p.code);
        const count = codes.filter((c) => selected.has(c) || lockedSet.has(c)).length;
        const all = count === codes.length;
        return (
          <Accordion
            key={category}
            disableGutters
            variant="outlined"
            sx={{ "&:not(:last-of-type)": { borderBottom: 0 } }}
          >
            <AccordionSummary expandIcon={<ExpandMoreRoundedIcon />}>
              <Stack direction="row" spacing={1.5} sx={{ alignItems: "center", flex: 1 }}>
                <Checkbox
                  size="small"
                  checked={all}
                  indeterminate={count > 0 && !all}
                  disabled={disabled}
                  onClick={(e) => e.stopPropagation()}
                  onChange={(e) => toggleCategory(codes, e.target.checked)}
                  sx={{ p: 0 }}
                />
                <Typography variant="subtitle2">{category}</Typography>
                <Chip size="small" label={`${count}/${codes.length}`} variant="outlined" />
              </Stack>
            </AccordionSummary>
            <AccordionDetails sx={{ pt: 0 }}>
              <Stack>
                {permissions.map((p) => {
                  const isLocked = lockedSet.has(p.code);
                  const control = (
                    <FormControlLabel
                      key={p.code}
                      disabled={disabled || isLocked}
                      control={
                        <Checkbox
                          size="small"
                          checked={isLocked || selected.has(p.code)}
                          onChange={() => toggle(p.code)}
                        />
                      }
                      label={
                        <Stack>
                          <Typography variant="body2">{p.description}</Typography>
                          <Typography variant="caption" color="text.secondary" sx={{ fontFamily: "monospace" }}>
                            {p.code}
                          </Typography>
                        </Stack>
                      }
                      sx={{ alignItems: "flex-start", py: 0.5, "& .MuiCheckbox-root": { pt: 0.25 } }}
                    />
                  );
                  return isLocked ? (
                    <Tooltip key={p.code} title={lockedLabel} placement="left">
                      <span>{control}</span>
                    </Tooltip>
                  ) : (
                    control
                  );
                })}
              </Stack>
            </AccordionDetails>
          </Accordion>
        );
      })}
    </Box>
  );
}
