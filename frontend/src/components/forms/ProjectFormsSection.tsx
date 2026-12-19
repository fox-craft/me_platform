"use client";

import * as React from "react";
import {
  Alert,
  Button,
  Card,
  CardHeader,
  IconButton,
  LinearProgress,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Tooltip,
  Typography,
} from "@mui/material";
import AddLinkRoundedIcon from "@mui/icons-material/AddLinkRounded";
import GroupsRoundedIcon from "@mui/icons-material/GroupsRounded";
import TableRowsRoundedIcon from "@mui/icons-material/TableRowsRounded";
import OpenInNewRoundedIcon from "@mui/icons-material/OpenInNewRounded";
import LinkOffRoundedIcon from "@mui/icons-material/LinkOffRounded";
import AltRouteRoundedIcon from "@mui/icons-material/AltRouteRounded";
import { ConfirmDialog, type ConfirmOptions } from "@/components/common/ConfirmDialog";
import { LinkFormDialog } from "./LinkFormDialog";
import { FormCollectorsDialog } from "./FormCollectorsDialog";
import { FormRoutingDialog } from "./FormRoutingDialog";
import { useProjectForms, useUnlinkForm } from "@/lib/forms/queries";
import { usePermissions } from "@/lib/permissions";
import { errorMessage } from "@/lib/notify";
import type { ProjectForm } from "@/types/forms";

/**
 * The project's data collection forms (FormBuilder surveys): link the forms its indicators
 * are extracted from, and assign who collects data with each.
 */
export function ProjectFormsSection({ projectId }: { projectId: string }) {
  const { has } = usePermissions();
  const canLink = has("forms:link");
  const canView = canLink || has("forms:view") || has("mappings:view");
  // the FormBuilder's links lead to KoboToolbox, where only users with this permission have an account
  const canOpenFormBuilder = has("formbuilder:access");
  const forms = useProjectForms(projectId, { enabled: canView });
  const unlink = useUnlinkForm(projectId);
  const [linking, setLinking] = React.useState(false);
  const [collectorsOf, setCollectorsOf] = React.useState<ProjectForm | null>(null);
  const [confirm, setConfirm] = React.useState<ConfirmOptions | null>(null);
  const [routingOf, setRoutingOf] = React.useState<ProjectForm | null>(null);

  if (!canView) return null;

  return (
    <Card>
      <CardHeader
        title="Forms"
        subheader="Data collection forms from the FormBuilder. Indicators below map their sections and questions."
        slotProps={{ title: { variant: "h6" } }}
        action={
          canLink && (
            <Button startIcon={<AddLinkRoundedIcon />} onClick={() => setLinking(true)}>
              Link a form
            </Button>
          )
        }
      />
      {forms.isFetching && <LinearProgress />}
      {forms.error && (
        <Alert severity="error" sx={{ mx: 2, mb: 2 }}>
          {errorMessage(forms.error)}
        </Alert>
      )}
      <TableContainer>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Form</TableCell>
              <TableCell>Owner</TableCell>
              <TableCell align="right">Indicators</TableCell>
              <TableCell align="right">Data collectors</TableCell>
              <TableCell align="right" />
            </TableRow>
          </TableHead>
          <TableBody>
            {(forms.data ?? []).map((form) => (
              <TableRow key={form.id} hover>
                <TableCell>
                  <Typography variant="body2" sx={{ fontWeight: 600 }}>{form.name}</Typography>
                  <Typography variant="caption" color="text.secondary" sx={{ fontFamily: "monospace" }}>
                    {form.assetUid}
                  </Typography>
                  {form.routing && (
                    <Typography variant="caption" color="text.secondary" sx={{ display: "block" }}>
                      Only submissions where {form.routing.field.split("/").pop()} is {form.routing.values.join(" or ")}
                    </Typography>
                  )}
                </TableCell>
                <TableCell>{form.owner ?? "—"}</TableCell>
                <TableCell align="right">{form.indicatorCount}</TableCell>
                <TableCell align="right">{form.collectorCount}</TableCell>
                <TableCell align="right" sx={{ whiteSpace: "nowrap" }}>
                  {form.dataUrl && canOpenFormBuilder && (canLink || has("data:view")) && (
                    <Tooltip title="View submissions in the FormBuilder">
                      <IconButton size="small" href={form.dataUrl} target="_blank" rel="noopener">
                        <TableRowsRoundedIcon fontSize="small" />
                      </IconButton>
                    </Tooltip>
                  )}
                  {form.formbuilderUrl && canOpenFormBuilder && (
                    <Tooltip title="Open in the FormBuilder">
                      <IconButton size="small" href={form.formbuilderUrl} target="_blank" rel="noopener">
                        <OpenInNewRoundedIcon fontSize="small" />
                      </IconButton>
                    </Tooltip>
                  )}
                  {canLink && (
                    <>
                      <Tooltip title="Shared form: which submissions are this project's">
                        <IconButton size="small" onClick={() => setRoutingOf(form)}>
                          <AltRouteRoundedIcon fontSize="small" />
                        </IconButton>
                      </Tooltip>
                      <Tooltip title="Data collectors">
                        <IconButton size="small" onClick={() => setCollectorsOf(form)}>
                          <GroupsRoundedIcon fontSize="small" />
                        </IconButton>
                      </Tooltip>
                      <Tooltip title={form.indicatorCount > 0 ? "Unmap its indicators first" : "Unlink"}>
                        <span>
                          <IconButton
                            size="small"
                            disabled={form.indicatorCount > 0}
                            onClick={() =>
                              setConfirm({
                                title: `Unlink ${form.name}?`,
                                message:
                                  "It stays in the FormBuilder with its data. Its data collectors' links stop working.",
                                confirmLabel: "Unlink",
                                destructive: true,
                                onConfirm: () => unlink.mutateAsync(form).catch(() => {}),
                              })
                            }
                          >
                            <LinkOffRoundedIcon fontSize="small" />
                          </IconButton>
                        </span>
                      </Tooltip>
                    </>
                  )}
                </TableCell>
              </TableRow>
            ))}
            {forms.data?.length === 0 && (
              <TableRow>
                <TableCell colSpan={5}>
                  <Typography variant="body2" color="text.secondary" sx={{ py: 2, textAlign: "center" }}>
                    No forms linked yet.
                  </Typography>
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </TableContainer>
      {linking && (
        <LinkFormDialog
          projectId={projectId}
          linkedUids={(forms.data ?? []).map((f) => f.assetUid)}
          onClose={() => setLinking(false)}
        />
      )}
      {collectorsOf && <FormCollectorsDialog key={collectorsOf.id} form={collectorsOf} onClose={() => setCollectorsOf(null)} />}
      {routingOf && (
        <FormRoutingDialog key={routingOf.id} projectId={projectId} form={routingOf} onClose={() => setRoutingOf(null)} />
      )}
      <ConfirmDialog options={confirm} onClose={() => setConfirm(null)} />
    </Card>
  );
}
