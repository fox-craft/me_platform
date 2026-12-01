"use client";

import * as React from "react";
import {
  Alert,
  Autocomplete,
  Button,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import { OptionField } from "@/components/framework/KeyValueEditor";
import { useFormRouting, useFormStructure } from "@/lib/forms/queries";
import { errorMessage } from "@/lib/notify";
import type { ProjectForm } from "@/types/forms";

/**
 * For a form several projects share: the question and answers that make a submission this
 * project's. The pipeline stores only those in the project's data log.
 */
export function FormRoutingDialog({
  projectId,
  form,
  onClose,
}: {
  projectId: string;
  form: ProjectForm;
  onClose: () => void;
}) {
  const structure = useFormStructure(form.assetUid);
  const save = useFormRouting(projectId);
  const [field, setField] = React.useState(form.routing?.field ?? "");
  const [values, setValues] = React.useState<string[]>(form.routing?.values ?? []);
  // asked once per submission, so not inside a repeat
  const repeats = (structure.data?.groups ?? []).filter((g) => g.repeat).map((g) => g.path);
  const questions = structure.data?.questions
    .filter((q) => !repeats.some((r) => q.path.startsWith(`${r}/`)))
    .map((q) => ({ value: q.path, label: [q.label, q.type].filter(Boolean).join(" · ") }));
  const choices = structure.data?.questions.find((q) => q.path === field)?.choices.map((c) => c.name) ?? [];
  const incomplete = !!field !== values.length > 0;

  return (
    <Dialog open onClose={save.isPending ? undefined : onClose} maxWidth="sm" fullWidth>
      <DialogTitle>Which submissions of {form.name} are this project&apos;s?</DialogTitle>
      <DialogContent dividers>
        <Stack spacing={2}>
          <Typography variant="body2" color="text.secondary">
            Leave both empty when only this project uses the form. When projects share it, each needs its own rule.
          </Typography>
          {save.error && <Alert severity="error">{errorMessage(save.error)}</Alert>}
          <OptionField fullWidth label="Question" value={field} options={questions} onChange={setField} />
          <Autocomplete
            multiple
            freeSolo
            autoSelect
            options={choices}
            value={values}
            onChange={(_, next) => setValues(next as string[])}
            renderValue={(items, getItemProps) =>
              items.map((item, index) => {
                const { key, ...rest } = getItemProps({ index });
                return <Chip key={key} size="small" label={item} {...rest} />;
              })
            }
            renderInput={(params) => (
              <TextField {...params} label="Answers meaning this project" helperText="Stored codes; press Enter to add." />
            )}
          />
          <Alert severity="warning">
            This limits what the platform stores and shows. It does not limit FormBuilder: anyone with access to the form
            there, including through this link, can see all its submissions. It applies from the next pipeline run;
            earlier data logs are not changed.
          </Alert>
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={save.isPending}>
          Cancel
        </Button>
        <Button
          variant="contained"
          disabled={save.isPending || incomplete}
          onClick={() =>
            save.mutate(
              { formId: form.id, routing: field ? { field, values } : null },
              { onSuccess: onClose },
            )
          }
        >
          {save.isPending ? "Saving…" : "Save"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
