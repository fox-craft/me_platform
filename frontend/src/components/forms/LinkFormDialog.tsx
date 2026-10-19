"use client";

import * as React from "react";
import {
  Alert,
  Button,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
  InputAdornment,
  LinearProgress,
  List,
  ListItemButton,
  ListItemText,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import SearchRoundedIcon from "@mui/icons-material/SearchRounded";
import OpenInNewRoundedIcon from "@mui/icons-material/OpenInNewRounded";
import { useEditableForms, useLinkForm } from "@/lib/forms/queries";
import { useLauncherApps } from "@/lib/launcher/context";
import { errorMessage } from "@/lib/notify";
import type { KoboFormOption } from "@/types/forms";

/**
 * Link a FormBuilder form to the project: the forms the user can edit in KoboToolbox, fetched
 * live from it. Deployed forms only; drafts are listed so the user knows to deploy them.
 */
export function LinkFormDialog({
  projectId,
  linkedUids,
  onClose,
}: {
  projectId: string;
  linkedUids: string[];
  onClose: () => void;
}) {
  const forms = useEditableForms(true);
  const link = useLinkForm(projectId);
  const formbuilder = useLauncherApps().find((a) => a.id === "formbuilder")?.href;
  const [search, setSearch] = React.useState("");
  const term = search.trim().toLowerCase();
  const list = (forms.data ?? []).filter((f) => !term || f.name.toLowerCase().includes(term));

  const pick = (form: KoboFormOption) => link.mutate(form.uid, { onSuccess: onClose });

  return (
    <Dialog open onClose={link.isPending ? undefined : onClose} maxWidth="sm" fullWidth scroll="paper">
      <DialogTitle>Link a form</DialogTitle>
      <DialogContent dividers>
        <DialogContentText variant="body2" sx={{ mb: 2 }}>
          Forms you can edit in the FormBuilder. Build and deploy a form there first; once linked, the project&apos;s
          indicators can be mapped to its sections and questions.
        </DialogContentText>
        {link.error && <Alert severity="error" sx={{ mb: 2 }}>{errorMessage(link.error)}</Alert>}
        {forms.error && <Alert severity="error" sx={{ mb: 2 }}>{errorMessage(forms.error)}</Alert>}
        <TextField
          size="small"
          placeholder="Search your forms"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          fullWidth
          sx={{ mb: 1 }}
          slotProps={{ input: { startAdornment: <InputAdornment position="start"><SearchRoundedIcon fontSize="small" /></InputAdornment> } }}
        />
        {(forms.isLoading || link.isPending) && <LinearProgress />}
        {forms.data && list.length === 0 && (
          <Typography variant="body2" color="text.secondary" sx={{ py: 3, textAlign: "center" }}>
            {term ? "No forms match." : "You have no forms in the FormBuilder yet (or haven't opened it yet)."}
          </Typography>
        )}
        <List dense disablePadding>
          {list.map((form) => {
            const linked = linkedUids.includes(form.uid);
            const deployed = form.deploymentStatus === "deployed";
            return (
              <ListItemButton key={form.uid} disabled={linked || !deployed || link.isPending} onClick={() => pick(form)}>
                <ListItemText
                  primary={form.name}
                  secondary={
                    <Stack component="span" direction="row" spacing={1} sx={{ alignItems: "center", flexWrap: "wrap" }}>
                      <span>{form.owner}</span>
                      <span>· {form.submissionCount ?? 0} submissions</span>
                      {form.linkedProjects.length > 0 && (
                        <span>· also in {form.linkedProjects.map((p) => p.code).join(", ")}</span>
                      )}
                    </Stack>
                  }
                />
                {linked ? (
                  <Chip size="small" label="Linked" />
                ) : !deployed ? (
                  <Chip size="small" variant="outlined" label={`${form.deploymentStatus}: deploy it first`} />
                ) : null}
              </ListItemButton>
            );
          })}
        </List>
      </DialogContent>
      <DialogActions>
        {formbuilder && (
          <Button href={formbuilder} target="_blank" rel="noopener" endIcon={<OpenInNewRoundedIcon />} sx={{ mr: "auto" }}>
            Open the FormBuilder
          </Button>
        )}
        <Button onClick={onClose} disabled={link.isPending}>
          Close
        </Button>
      </DialogActions>
    </Dialog>
  );
}
