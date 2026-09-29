"use client";

import { Alert, Autocomplete, Stack, TextField } from "@mui/material";
import { useProgramOptions, useProjectOptions } from "@/lib/framework/queries";
import { errorMessage } from "@/lib/notify";
import type { DataScope, FrameworkRef, Role } from "@/types/iam";

/**
 * "Own program" / "own project" assignments. Shown when the effective scope is PROGRAM
 * or PROJECT (from `scope`, or the selected roles), or when `always` is set.
 */
export function AssignmentFields({
  roles,
  scope,
  always = false,
  programIds,
  projectIds,
  onChange,
}: {
  roles?: Role[];
  scope?: DataScope | null;
  always?: boolean;
  programIds: string[];
  projectIds: string[];
  onChange: (programIds: string[], projectIds: string[]) => void;
}) {
  const scopes = new Set<DataScope>(scope ? [scope] : (roles ?? []).map((r) => r.dataScope));
  const showPrograms = always || scopes.has("PROGRAM") || programIds.length > 0;
  const showProjects = always || scopes.has("PROJECT") || projectIds.length > 0;
  // cached with the admin framework pages' lookups; only fetched when the fields show
  const programs = useProgramOptions({ enabled: showPrograms });
  const projects = useProjectOptions({ enabled: showProjects });
  const refs = programs.data || projects.data ? { programs: programs.data ?? [], projects: projects.data ?? [] } : null;
  const error = programs.error ?? projects.error;

  if (!showPrograms && !showProjects) return null;
  if (error) return <Alert severity="warning">Programs/projects could not be loaded: {errorMessage(error)}</Alert>;

  const label = (r: FrameworkRef) => `${r.code} · ${r.name}`;
  const pick = (all: FrameworkRef[] | undefined, ids: string[]) => (all ?? []).filter((r) => ids.includes(r.id));

  return (
    <Stack spacing={2}>
      {showPrograms && (
        <Autocomplete
          multiple
          loading={!refs}
          options={refs?.programs ?? []}
          value={pick(refs?.programs, programIds)}
          onChange={(_, next) =>
            onChange(
              next.map((r) => r.id),
              projectIds,
            )
          }
          getOptionLabel={label}
          isOptionEqualToValue={(a, b) => a.id === b.id}
          renderInput={(params) => (
            <TextField
              {...params}
              label="Assigned programs"
              helperText="Program-scoped roles only see these programs."
            />
          )}
        />
      )}
      {showProjects && (
        <Autocomplete
          multiple
          loading={!refs}
          options={refs?.projects ?? []}
          value={pick(refs?.projects, projectIds)}
          onChange={(_, next) =>
            onChange(
              programIds,
              next.map((r) => r.id),
            )
          }
          getOptionLabel={label}
          isOptionEqualToValue={(a, b) => a.id === b.id}
          renderInput={(params) => (
            <TextField
              {...params}
              label="Assigned projects"
              helperText="Project-scoped roles only see these projects."
            />
          )}
        />
      )}
    </Stack>
  );
}
