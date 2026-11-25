# Identity and access

The platform separates **who you are** from **what you may do**:

- **Keycloak** owns identity: passwords, organisation single sign-on, password resets and sessions.
- **The platform database** owns access: roles, permissions, organisation, data scope and assignments.

Under **Admin → Identity & Access**:

| Page | Purpose |
|---|---|
| [Users](users.md) | invite people, approve access requests, set roles, scope and assignments |
| [Roles and permissions](roles.md) | what each role may do, and its data policy |
| [Entities](entities.md) | the organisation tree users belong to |
| [Data scope and privacy](scope-and-privacy.md) | how a person's view of the data is limited |

There is **no self-registration.** People get in because an administrator invited them, or because they signed in
with an organisation account that carries a mapped role and a known organisation.
