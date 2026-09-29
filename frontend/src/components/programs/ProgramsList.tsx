"use client";

import * as React from "react";
import NextLink from "next/link";
import {
  Alert,
  Card,
  IconButton,
  InputAdornment,
  LinearProgress,
  Link,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Tooltip,
  Typography,
} from "@mui/material";
import InsightsRoundedIcon from "@mui/icons-material/InsightsRounded";
import SearchRoundedIcon from "@mui/icons-material/SearchRounded";
import { PageHeader } from "@/components/common/PageHeader";
import { ProgressBar } from "@/components/framework/shared";
import { KpiStatusDots } from "@/components/kpi/KpiStatusDots";
import { yearsLabel } from "@/components/kpi/kpi-format";
import { useProgramSummaries } from "@/lib/dashboard/queries";
import { useActivitySummaries } from "@/lib/framework/queries";
import { meanProgress } from "@/lib/dashboard/progress";

/** All programs the user can see: projects, KPI status, years with data and activity progress. */
export function ProgramsList() {
  const [search, setSearch] = React.useState("");
  const programs = useProgramSummaries();
  const projectIds = React.useMemo(
    () => [...new Set((programs.data ?? []).flatMap((p) => p.projectIds))].sort(),
    [programs.data],
  );
  const activities = useActivitySummaries(projectIds);

  const term = search.trim().toLowerCase();
  const rows = (programs.data ?? []).filter(
    (p) => !term || p.name.toLowerCase().includes(term) || p.code.toLowerCase().includes(term),
  );

  return (
    <>
      <PageHeader title="Programs" description="All programs IITA is implementing, with their projects and KPIs." />
      <Card>
        <Stack direction="row" sx={{ p: 2 }}>
          <TextField
            size="small"
            placeholder="Search programs"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            slotProps={{
              input: {
                startAdornment: (
                  <InputAdornment position="start">
                    <SearchRoundedIcon fontSize="small" />
                  </InputAdornment>
                ),
              },
            }}
            sx={{ width: 360, maxWidth: "100%" }}
          />
        </Stack>
        {(programs.isFetching || activities.isFetching) && <LinearProgress />}
        {programs.error && (
          <Alert severity="error" sx={{ mx: 2, mb: 2 }}>
            {programs.error.message}
          </Alert>
        )}
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Program</TableCell>
                <TableCell align="right">Projects</TableCell>
                <TableCell>KPIs</TableCell>
                <TableCell>Data</TableCell>
                <TableCell sx={{ width: 200 }}>Activity progress</TableCell>
                <TableCell align="right" />
              </TableRow>
            </TableHead>
            <TableBody>
              {rows.map((program) => {
                const { progress, withActivities } = meanProgress(program.projectIds, activities.data);
                return (
                  <TableRow key={program.programId} hover>
                    <TableCell sx={{ maxWidth: 420 }}>
                      <Link
                        component={NextLink}
                        href={`/programs/${program.programId}`}
                        underline="hover"
                        sx={{ fontWeight: 600 }}
                      >
                        {program.name}
                      </Link>
                      <Typography variant="caption" color="text.secondary" sx={{ display: "block" }}>
                        {program.code}
                        {program.summary ? ` · ${program.summary}` : ""}
                      </Typography>
                    </TableCell>
                    <TableCell align="right" className="tabular-nums">
                      {program.projects}
                    </TableCell>
                    <TableCell>
                      <Stack spacing={0.5}>
                        <Typography variant="caption" color="text.secondary">
                          {program.kpis} KPIs
                        </Typography>
                        <KpiStatusDots onTrack={program.onTrack} atRisk={program.atRisk} offTrack={program.offTrack} />
                      </Stack>
                    </TableCell>
                    <TableCell>
                      <Typography variant="caption" color="text.secondary">
                        {yearsLabel(program.firstYear, program.lastYear) ?? "no data yet"}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      {progress != null ? (
                        <Tooltip title={`Mean of ${withActivities} project(s) with activities`}>
                          <span>
                            <ProgressBar value={progress} />
                          </span>
                        </Tooltip>
                      ) : (
                        <Typography variant="caption" color="text.secondary">
                          no activities
                        </Typography>
                      )}
                    </TableCell>
                    <TableCell align="right">
                      <Tooltip title="KPI dashboard">
                        <IconButton
                          size="small"
                          component={NextLink}
                          href={`/dashboard/program-kpis/${program.programId}`}
                        >
                          <InsightsRoundedIcon fontSize="small" />
                        </IconButton>
                      </Tooltip>
                    </TableCell>
                  </TableRow>
                );
              })}
              {programs.data && rows.length === 0 && (
                <TableRow>
                  <TableCell colSpan={6}>
                    <Typography variant="body2" color="text.secondary" sx={{ py: 3, textAlign: "center" }}>
                      No programs found.
                    </Typography>
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>
      </Card>
    </>
  );
}
