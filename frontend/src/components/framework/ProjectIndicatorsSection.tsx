"use client";

import * as React from "react";
import { describeMapping } from "@/lib/framework/mapping";
import { MEASURE_LABELS } from "@/types/mapping";
import {
  Alert,
  Button,
  Card,
  CardHeader,
  Chip,
  IconButton,
  LinearProgress,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Tooltip,
  Typography,
} from "@mui/material";
import AddRoundedIcon from "@mui/icons-material/AddRounded";
import EditRoundedIcon from "@mui/icons-material/EditRounded";
import DeleteOutlineRoundedIcon from "@mui/icons-material/DeleteOutlineRounded";
import { ConfirmDialog, type ConfirmOptions } from "@/components/common/ConfirmDialog";
import { ProjectKpiFormDialog } from "./ProjectKpiFormDialog";
import { useDeleteProjectKpi, useProjectKpis } from "@/lib/framework/queries";
import { usePermissions } from "@/lib/permissions";
import { AGGREGATION_LABELS, type ProjectKpi } from "@/types/framework";

/** Rows ordered by program then KPI code, derived with select from the cached indicators. */
const byProgramAndCode = (list: ProjectKpi[]) =>
  [...list].sort(
    (a, b) =>
      a.program.code.localeCompare(b.program.code) ||
      a.kpi.code.localeCompare(b.kpi.code, undefined, { numeric: true }),
  );

/** The KPIs a project reports (its indicators) and the Kobo survey blocks they come from. */
export function ProjectIndicatorsSection({ projectId }: { projectId: string }) {
  const { has } = usePermissions();
  const canEdit = has("mappings:edit");
  const canView = has("mappings:view") || canEdit;
  // leaders without mapping rights still open the indicator, to manage (or see) its targets
  const canOpen = canEdit || has("targets:view") || has("targets:enter") || has("targets:edit");
  const indicators = useProjectKpis(projectId, {
    select: byProgramAndCode,
    enabled: canView,
  });
  const remove = useDeleteProjectKpi();
  const [form, setForm] = React.useState<{
    indicator: ProjectKpi | null;
  } | null>(null);
  const [confirm, setConfirm] = React.useState<ConfirmOptions | null>(null);

  if (!canView) return null;

  return (
    <Card>
      <CardHeader
        title="Indicators"
        subheader="KPIs this project reports, and the survey block each is extracted from."
        slotProps={{ title: { variant: "h6" } }}
        action={
          canEdit && (
            <Button startIcon={<AddRoundedIcon />} onClick={() => setForm({ indicator: null })}>
              Add indicator
            </Button>
          )
        }
      />
      {indicators.isFetching && <LinearProgress />}
      {indicators.error && (
        <Alert severity="error" sx={{ mx: 2, mb: 2 }}>
          {indicators.error.message}
        </Alert>
      )}
      <TableContainer>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>KPI</TableCell>
              <TableCell>Program</TableCell>
              <TableCell>Local indicators</TableCell>
              <TableCell>Data source</TableCell>
              <TableCell>Aggregation</TableCell>
              {canOpen && <TableCell align="right" />}
            </TableRow>
          </TableHead>
          <TableBody>
            {(indicators.data ?? []).map((pk) => {
              const disaggregates = Object.keys(pk.effectiveDisaggregatorConfig?.disaggregatorMappings ?? {});
              return (
                <TableRow key={pk.id} hover>
                  <TableCell sx={{ maxWidth: 280 }}>
                    <Typography variant="body2" sx={{ fontWeight: 600 }}>
                      {pk.kpi.code}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                      {pk.kpi.name}
                    </Typography>
                  </TableCell>
                  <TableCell>{pk.program.code}</TableCell>
                  <TableCell sx={{ maxWidth: 260 }}>
                    <Typography variant="caption">{pk.localIndicators.join("; ") || "—"}</Typography>
                  </TableCell>
                  <TableCell>
                    {pk.mapping ? (
                      <Stack>
                        <Typography variant="caption">{describeMapping(pk.mapping)}</Typography>
                        {!!pk.mapping.dimensions?.length && (
                          <Stack direction="row" sx={{ gap: 0.5, mt: 0.5, flexWrap: "wrap" }}>
                            {pk.mapping.dimensions.map((d) => (
                              <Chip key={d.name} size="small" variant="outlined" label={d.name} />
                            ))}
                          </Stack>
                        )}
                      </Stack>
                    ) : pk.blockKey ? (
                      <Stack>
                        <Typography variant="caption" sx={{ fontFamily: "monospace" }}>
                          {pk.blockKey}
                          {pk.valueQuestion ? ` → ${pk.valueQuestion}` : ""}
                        </Typography>
                        {disaggregates.length > 0 && (
                          <Stack direction="row" sx={{ gap: 0.5, mt: 0.5, flexWrap: "wrap" }}>
                            {disaggregates.map((d) => (
                              <Chip key={d} size="small" variant="outlined" label={d} />
                            ))}
                          </Stack>
                        )}
                      </Stack>
                    ) : (
                      <Typography variant="caption" color="text.secondary">
                        Not mapped
                      </Typography>
                    )}
                  </TableCell>
                  <TableCell>
                    {pk.mapping
                      ? MEASURE_LABELS[pk.mapping.measure.type]
                      : !pk.inheritDisaggregatorConfig && pk.disaggregatorConfig?.aggregateMethod
                        ? AGGREGATION_LABELS[pk.disaggregatorConfig.aggregateMethod]
                        : "KPI default"}
                  </TableCell>
                  {canOpen && (
                    <TableCell align="right" sx={{ whiteSpace: "nowrap" }}>
                      <Tooltip title={canEdit ? "Edit" : "Targets and baselines"}>
                        <IconButton size="small" onClick={() => setForm({ indicator: pk })}>
                          <EditRoundedIcon fontSize="small" />
                        </IconButton>
                      </Tooltip>
                      {canEdit && (
                        <Tooltip title="Remove">
                          <IconButton
                            size="small"
                            onClick={() =>
                              setConfirm({
                                title: `Remove ${pk.kpi.code} from this project?`,
                                message: "The pipeline stops extracting it; recorded outcomes are kept.",
                                confirmLabel: "Remove",
                                destructive: true,
                                onConfirm: () => remove.mutateAsync(pk).catch(() => {}),
                              })
                            }
                          >
                            <DeleteOutlineRoundedIcon fontSize="small" />
                          </IconButton>
                        </Tooltip>
                      )}
                    </TableCell>
                  )}
                </TableRow>
              );
            })}
            {indicators.data?.length === 0 && (
              <TableRow>
                <TableCell colSpan={6}>
                  <Typography variant="body2" color="text.secondary" sx={{ py: 2, textAlign: "center" }}>
                    No indicators yet.
                  </Typography>
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </TableContainer>
      {form && (
        <ProjectKpiFormDialog
          key={form.indicator?.id ?? "new"}
          projectId={projectId}
          indicator={form.indicator}
          canMap={canEdit}
          onClose={() => setForm(null)}
        />
      )}
      <ConfirmDialog options={confirm} onClose={() => setConfirm(null)} />
    </Card>
  );
}
