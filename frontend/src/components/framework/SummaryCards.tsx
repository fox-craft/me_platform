"use client";

import * as React from "react";
import { Box, Card, CardContent, Skeleton, Stack, Tooltip, Typography } from "@mui/material";

export interface SummaryCard {
  label: string;
  value: React.ReactNode;
  /** a line under the value */
  caption?: string;
  /** shown on hover */
  hint?: string;
  tone?: "warning" | "success";
}

/** The headline figures of a project, program or KPI: one row of cards (wrapping only on narrow screens). */
export function SummaryCards({
  cards,
  loading = false,
  count = 6,
}: {
  cards: SummaryCard[];
  loading?: boolean;
  /** cards in the row, to size the loading state */
  count?: number;
}) {
  const shown: (SummaryCard | null)[] = cards.length ? cards : loading ? Array.from({ length: count }, () => null) : [];
  return (
    <Box
      sx={{
        display: "grid",
        gap: 2,
        gridTemplateColumns: {
          xs: "minmax(0, 1fr)",
          sm: "repeat(2, minmax(0, 1fr))",
          md: `repeat(${Math.max(shown.length, 1)}, minmax(0, 1fr))`,
        },
      }}
    >
      {shown.map((card, i) => (
        <Card key={i} sx={{ height: "100%" }}>
          <CardContent sx={{ "&:last-child": { pb: 2 }, py: 2 }}>
            {card ? (
              <Tooltip title={card.hint ?? ""} placement="top-start">
                <Stack spacing={0.5}>
                  <Typography variant="caption" color="text.secondary">
                    {card.label}
                  </Typography>
                  <Typography
                    variant="subtitle1"
                    component="div"
                    className="tabular-nums"
                    sx={{
                      fontWeight: 700,
                      color:
                        card.tone === "warning" ? "warning.main" : card.tone === "success" ? "success.main" : undefined,
                    }}
                  >
                    {card.value}
                  </Typography>
                  {card.caption && (
                    <Typography variant="caption" color="text.secondary">
                      {card.caption}
                    </Typography>
                  )}
                </Stack>
              </Tooltip>
            ) : (
              <Skeleton height={48} />
            )}
          </CardContent>
        </Card>
      ))}
    </Box>
  );
}
