# Demo edition: Integrated Data Collection and M&E System

Branch `demo-branding`: the platform without IITA's name, logo or colours, for demonstrations to prospective clients.
The synthetic data, KPIs, programs and projects are unchanged.

- **Brand**: name "Integrated Data Collection and M&E System", new logo and mark (`frontend/public/logo.png`,
  `logo-light.png` for dark surfaces, `mark.png`, `favicon.ico`; copies in `keycloak/themes/enterprise-theme/*/resources/img`,
  `kobo/theme/assets/brand_*.png`, `documentation/docs/assets`), azure `#1f7ac4` and deep blue `#0b2540` palette.
  "Developed by Amilen Africa" (logo `amilen-logo.png`) shows in the footer of every page, at the foot of the overview
  (home) page, on the app chooser and on the sign-in page.
- **Organisation name**: new databases are seeded as "Amilen Africa" (`app.parent-entity`) with Amilen in the seed text. On an existing database, rename the root entity by hand in Admin > IAM > Entities.
- **Demo Viewer role** (`DEMO_VIEWER`): read-only across every module (dashboards, map, data, framework pages,
  forms, IAM views); no create/edit/delete/approve/assign permissions, no FormBuilder access. It is created on the
  next API start even on an existing database, and the Keycloak realm role is created when the first user gets it
  (a fresh realm import already has it). Invite demo users with Admin > IAM > Users and give them this role.

## Applying it to a running server
1. Rebuild and restart the API (`docker compose up -d --build api`): the Demo Viewer role is created at start.
2. Rebuild the frontend, restart Keycloak (theme) and rebuild the KPI theme image (`./kobo/kobo.sh build-theme`).
3. The Keycloak realm's display name/email sender only change in an existing realm from the admin console
   (Realm settings); the repository's realm file has the new names for new realms.
