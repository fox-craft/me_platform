"use client";

import * as React from "react";
import Link from "next/link";
import { Alert, Box, Button, Card, Chip, Divider, InputAdornment, Skeleton, Stack, TextField, Typography } from "@mui/material";
import AssignmentRoundedIcon from "@mui/icons-material/AssignmentRounded";
import SearchRoundedIcon from "@mui/icons-material/SearchRounded";
import TableRowsRoundedIcon from "@mui/icons-material/TableRowsRounded";
import SettingsRoundedIcon from "@mui/icons-material/SettingsRounded";
import { PageHeader } from "@/components/common/PageHeader";
import { CollectorLinks } from "./CollectorLinks";
import { useMyForms } from "@/lib/forms/queries";
import { usePermissions } from "@/lib/permissions";
import { errorMessage } from "@/lib/notify";

/**
 * Forms, per project: the data collection forms of the projects the user can access, and the
 * forms they are assigned to as a data collector, with their personal links to fill them in.
 */
export function FormsView() {
  const forms = useMyForms();
  const { has } = usePermissions();
  const canManage = has("forms:link");
  // "View submissions" opens the FormBuilder, where only users with this permission have an account
  const canOpenFormBuilder = has("formbuilder:access");
  const [search, setSearch] = React.useState("");
  const term = search.trim().toLowerCase();
  const projects = (forms.data ?? [])
    .map((p) => ({
      ...p,
      forms: p.forms.filter(
        (f) =>
          !term ||
          f.name.toLowerCase().includes(term) ||
          p.project.name.toLowerCase().includes(term) ||
          p.project.code.toLowerCase().includes(term)
      ),
    }))
    .filter((p) => p.forms.length > 0);

  return (
    <>
      <PageHeader
        title="Forms"
        description="Data collection forms by project. Fill in the ones you are assigned to with your personal link."
      />
      <TextField
        size="small"
        placeholder="Search forms or projects"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        sx={{ mb: 2, maxWidth: 360 }}
        slotProps={{ input: { startAdornment: <InputAdornment position="start"><SearchRoundedIcon fontSize="small" /></InputAdornment> } }}
      />
      {forms.error && <Alert severity="error">{errorMessage(forms.error)}</Alert>}
      {forms.isLoading && <Skeleton variant="rounded" height={160} />}
      {forms.data && projects.length === 0 && (
        <Card sx={{ p: 5 }}>
          <Stack spacing={1.5} sx={{ alignItems: "center", textAlign: "center" }}>
            <AssignmentRoundedIcon sx={{ fontSize: 40, color: "text.disabled" }} />
            <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
              {term ? "No forms match your search" : "No forms yet"}
            </Typography>
            <Typography variant="body2" color="text.secondary" sx={{ maxWidth: 460 }}>
              {canManage
                ? "Build a form in the FormBuilder, then link it to a project from the project's page (M&E Framework → Projects)."
                : "Forms appear here once they are linked to your projects, or when you are assigned to collect data with one."}
            </Typography>
          </Stack>
        </Card>
      )}
      <Stack spacing={2.5}>
        {projects.map(({ project, forms: list }) => (
          <Card key={project.id} sx={{ p: { xs: 2, sm: 2.5 } }}>
            <Stack direction="row" spacing={1} sx={{ mb: 1.5, alignItems: "center", justifyContent: "space-between" }}>
              <Box sx={{ minWidth: 0 }}>
                <Typography variant="overline" color="text.secondary">
                  {project.code}
                </Typography>
                <Typography variant="h6" sx={{ lineHeight: 1.2 }}>
                  {project.name}
                </Typography>
              </Box>
              {canManage && (
                <Button
                  component={Link}
                  href={`/admin/framework/projects/${project.id}`}
                  size="small"
                  color="inherit"
                  startIcon={<SettingsRoundedIcon fontSize="small" />}
                >
                  Manage forms
                </Button>
              )}
            </Stack>
            <Stack divider={<Divider flexItem />} spacing={2}>
              {list.map((form) => (
                <Stack
                  key={form.id}
                  direction={{ xs: "column", md: "row" }}
                  spacing={2}
                  sx={{ justifyContent: "space-between" }}
                >
                  <Stack spacing={0.5} sx={{ minWidth: 0 }}>
                    <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                      {form.name}
                    </Typography>
                    <Stack direction="row" spacing={1} sx={{ flexWrap: "wrap", rowGap: 0.5 }}>
                      <Chip size="small" variant="outlined" label={`${form.indicatorCount} indicator${form.indicatorCount === 1 ? "" : "s"}`} />
                      {canManage && (
                        <Chip size="small" variant="outlined" label={`${form.collectorCount} data collector${form.collectorCount === 1 ? "" : "s"}`} />
                      )}
      
                      {!form.myCollector && (
                        <Typography variant="caption" color="text.secondary" sx={{ alignSelf: "center" }}>
                          You are not assigned to collect data with this form.
                        </Typography>
                      )}
                    </Stack>
                    {form.dataUrl && canOpenFormBuilder && (canManage || has("data:view")) && (
                      <Button
                        href={form.dataUrl}
                        target="_blank"
                        rel="noopener"
                        size="small"
                        color="inherit"
                        startIcon={<TableRowsRoundedIcon fontSize="small" />}
                        sx={{ alignSelf: "flex-start" }}
                      >
                        View submissions
                      </Button>
                    )}
                  </Stack>
                  <Stack spacing={1} sx={{ flexShrink: 0, width: { xs: "100%", md: 420 } }}>
                    <CollectorLinks form={form} />
                    
                  </Stack>
                </Stack>
              ))}
            </Stack>
          </Card>
        ))}
      </Stack>
    </>
  );
}
