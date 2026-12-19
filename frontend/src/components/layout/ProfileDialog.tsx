"use client";

import * as React from "react";
import {
  Accordion,
  AccordionDetails,
  AccordionSummary,
  Alert,
  Avatar,
  Box,
  Button,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  LinearProgress,
  Stack,
  Typography,
} from "@mui/material";
import ExpandMoreRoundedIcon from "@mui/icons-material/ExpandMoreRounded";
import { useMyProfile } from "@/lib/profile/queries";
import { errorMessage } from "@/lib/notify";
import type { MyProfile, ProfilePlace } from "@/types/profile";
import type { AccessPolicy } from "@/types/index";

const SCOPE: Record<AccessPolicy["scope"], { label: string; text: string }> = {
  GLOBAL: { label: "All organisations", text: "Everything on the platform, across every organisation." },
  TENANT: { label: "Your organisation", text: "Everything in your organisation and the organisations under it." },
  PROGRAM: { label: "Your programs", text: "Only the programs you are assigned to, and their projects." },
  PROJECT: { label: "Your projects", text: "Only the projects you are assigned to." },
};

const ENTITY_TYPE: Record<string, string> = {
  PARENT: "Parent organisation",
  DONOR: "Donor",
  SERVICE_UNIT: "Unit",
  PARTNER: "Partner",
};

const FLAGS: { key: keyof AccessPolicy; label: string; text: string }[] = [
  { key: "publishedOnly", label: "Verified results only", text: "You see only outcomes a reviewer has verified." },
  { key: "donorKpisOnly", label: "Donor KPIs only", text: "You see only the KPIs marked relevant to donors." },
  {
    key: "aggregatesOnly",
    label: "Totals only",
    text: "You see totals by country: no sub-national detail, individual records or map.",
  },
];

const fullName = (p: MyProfile) =>
  [p.firstName, p.lastName === "-" ? "" : p.lastName].filter(Boolean).join(" ") || p.email;

const initials = (name: string) =>
  name
    .split(" ")
    .map((part) => part[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();

const when = (value?: string | null) => (value ? new Date(value).toLocaleString() : "—");
const titleCase = (text: string) => text.replaceAll("_", " ").toLowerCase().replace(/^\w/, (c) => c.toUpperCase());

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <Stack spacing={1.25}>
      <Typography variant="overline" color="text.secondary" sx={{ lineHeight: 1.4 }}>
        {title}
      </Typography>
      {children}
    </Stack>
  );
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <Stack direction={{ xs: "column", sm: "row" }} spacing={{ xs: 0, sm: 2 }}>
      <Typography variant="body2" color="text.secondary" sx={{ width: { sm: 160 }, flexShrink: 0 }}>
        {label}
      </Typography>
      <Box sx={{ minWidth: 0, flex: 1 }}>{children}</Box>
    </Stack>
  );
}

function Place({ place }: { place?: ProfilePlace | null }) {
  if (!place) return <Typography variant="body2">Not set</Typography>;
  return (
    <Stack direction="row" spacing={1} sx={{ alignItems: "center", flexWrap: "wrap", rowGap: 0.5 }}>
      <Typography variant="body2" sx={{ fontWeight: 600 }}>
        {place.name}
        {place.abbrev ? ` (${place.abbrev})` : ""}
      </Typography>
      {place.type && <Chip size="small" variant="outlined" label={ENTITY_TYPE[place.type] ?? place.type} />}
      {place.country && (
        <Typography variant="caption" color="text.secondary">
          {place.country}
        </Typography>
      )}
    </Stack>
  );
}

function Assigned({ title, items }: { title: string; items: { id: string; code: string; name: string }[] }) {
  return (
    <Row label={title}>
      {items.length ? (
        <Stack direction="row" sx={{ flexWrap: "wrap", gap: 0.75 }}>
          {items.map((item) => (
            <Chip key={item.id} size="small" label={`${item.code} · ${item.name}`} />
          ))}
        </Stack>
      ) : (
        <Typography variant="body2" color="text.secondary">
          None assigned
        </Typography>
      )}
    </Row>
  );
}

function Permissions({ profile }: { profile: MyProfile }) {
  const groups = React.useMemo(() => {
    const byCategory = new Map<string, MyProfile["permissions"]>();
    profile.permissions.forEach((p) => byCategory.set(p.category, [...(byCategory.get(p.category) ?? []), p]));
    return [...byCategory.entries()];
  }, [profile.permissions]);

  return (
    <Section title={`Permissions (${profile.permissions.length})`}>
      {profile.allPermissions && (
        <Alert severity="info">You hold every permission, including any added in future versions.</Alert>
      )}
      {groups.length === 0 && (
        <Typography variant="body2" color="text.secondary">
          No permissions.
        </Typography>
      )}
      <Box>
        {groups.map(([category, items]) => (
          <Accordion key={category} disableGutters variant="outlined" square sx={{ "&:not(:last-child)": { borderBottom: 0 } }}>
            <AccordionSummary expandIcon={<ExpandMoreRoundedIcon />}>
              <Typography variant="body2" sx={{ fontWeight: 600 }}>
                {category}
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ ml: 1 }}>
                {items.length}
              </Typography>
            </AccordionSummary>
            <AccordionDetails>
              <Stack spacing={1}>
                {items.map((p) => (
                  <Stack key={p.code} direction={{ xs: "column", sm: "row" }} spacing={{ xs: 0, sm: 2 }}>
                    <Typography variant="caption" sx={{ fontFamily: "monospace", width: { sm: 220 }, flexShrink: 0 }}>
                      {p.code}
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      {p.description}
                    </Typography>
                  </Stack>
                ))}
              </Stack>
            </AccordionDetails>
          </Accordion>
        ))}
      </Box>
    </Section>
  );
}

function Body({ profile }: { profile: MyProfile }) {
  const name = fullName(profile);
  const scope = SCOPE[profile.policy.scope];
  const flags = FLAGS.filter((f) => profile.policy[f.key]);
  const reachText = (count: number | null, noun: string) =>
    count === null ? `All ${noun}s` : `${count} ${noun}${count === 1 ? "" : "s"}`;

  return (
    <Stack spacing={3}>
      <Stack direction="row" spacing={2} sx={{ alignItems: "center" }}>
        <Avatar sx={{ width: 56, height: 56, bgcolor: "primary.main", fontSize: 20 }}>{initials(name)}</Avatar>
        <Stack sx={{ minWidth: 0 }}>
          <Typography variant="h6" noWrap>
            {name}
          </Typography>
          <Typography variant="body2" color="text.secondary" noWrap>
            {profile.email}
          </Typography>
        </Stack>
        {profile.status && (
          <Chip
            size="small"
            sx={{ ml: "auto !important" }}
            color={profile.status === "ACTIVE" ? "success" : "default"}
            label={titleCase(profile.status)}
          />
        )}
      </Stack>

      <Section title="Account">
        <Row label="First name">
          <Typography variant="body2">{profile.firstName || "—"}</Typography>
        </Row>
        <Row label="Last name">
          <Typography variant="body2">{profile.lastName && profile.lastName !== "-" ? profile.lastName : "—"}</Typography>
        </Row>
        <Row label="Sign-in">
          <Typography variant="body2">
            {profile.signInMethods.length ? profile.signInMethods.map(titleCase).join(", ") : "—"}
          </Typography>
        </Row>
        <Row label="Last sign-in">
          <Typography variant="body2">{when(profile.lastLogin)}</Typography>
        </Row>
      </Section>
      <Divider />

      <Section title="Organisation">
        <Row label="Tenant">
          <Place place={profile.tenant} />
        </Row>
        <Row label="Department / unit">
          {profile.department ? <Place place={profile.department} /> : <Typography variant="body2">Not in a unit</Typography>}
        </Row>
        {profile.hierarchy.length > 1 && (
          <Row label="Position">
            <Typography variant="body2">{profile.hierarchy.join("  ›  ")}</Typography>
          </Row>
        )}
      </Section>
      <Divider />

      <Section title="Roles">
        {profile.roles.length === 0 && (
          <Typography variant="body2" color="text.secondary">
            No roles.
          </Typography>
        )}
        {profile.roles.map((role) => (
          <Stack key={role.name} spacing={0.25}>
            <Typography variant="body2" sx={{ fontWeight: 600 }}>
              {role.displayName || titleCase(role.name)}
            </Typography>
            {role.description && (
              <Typography variant="body2" color="text.secondary">
                {role.description}
              </Typography>
            )}
          </Stack>
        ))}
      </Section>
      <Divider />

      <Section title="Data access">
        <Row label="Reach">
          <Typography variant="body2" sx={{ fontWeight: 600 }}>
            {scope.label}
          </Typography>
          <Typography variant="body2" color="text.secondary">
            {scope.text}
          </Typography>
        </Row>
        <Row label="You can see">
          <Typography variant="body2">
            {reachText(profile.reach.programs, "program")} and {reachText(profile.reach.projects, "project").toLowerCase()}
          </Typography>
        </Row>
        {(profile.policy.scope === "PROGRAM" || profile.programs.length > 0) && (
          <Assigned title="Assigned programs" items={profile.programs} />
        )}
        {(profile.policy.scope === "PROJECT" || profile.projects.length > 0) && (
          <Assigned title="Assigned projects" items={profile.projects} />
        )}
        {flags.length > 0 && (
          <Row label="Limits">
            <Stack spacing={0.5}>
              {flags.map((f) => (
                <Typography key={f.key} variant="body2">
                  <strong>{f.label}.</strong>{" "}
                  <Typography component="span" variant="body2" color="text.secondary">
                    {f.text}
                  </Typography>
                </Typography>
              ))}
            </Stack>
          </Row>
        )}
      </Section>
      <Divider />

      <Permissions profile={profile} />
    </Stack>
  );
}

/** The signed-in user's own profile, read-only. Mounted when opened, so it loads fresh data each time. */
export function ProfileDialog({ onClose }: { onClose: () => void }) {
  const profile = useMyProfile();

  return (
    <Dialog open onClose={onClose} maxWidth="md" fullWidth scroll="paper" aria-labelledby="profile-title">
      <DialogTitle id="profile-title">My profile</DialogTitle>
      {profile.isFetching && <LinearProgress />}
      <DialogContent dividers>
        {profile.error && <Alert severity="error">{errorMessage(profile.error)}</Alert>}
        {profile.data && <Body profile={profile.data} />}
      </DialogContent>
      <DialogActions>
        <Typography variant="caption" color="text.secondary" sx={{ mr: "auto", pl: 1 }}>
          Only an administrator can change your roles and access. Password and two-factor: Account &amp; security.
        </Typography>
        <Button onClick={onClose}>Close</Button>
      </DialogActions>
    </Dialog>
  );
}
