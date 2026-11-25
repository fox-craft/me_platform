# Roles and permissions

**Admin → Identity & Access → Roles & permissions**.

A **role** is a bundle of permissions plus a **data policy** (see [Data scope and privacy](scope-and-privacy.md)).
Permissions are written `resource:action` (for example `dashboard:view`, `forms:link`) with wildcards (`projects:*`),
and **own** variants (`projects:edit:own`) that apply only to records the person created.

## Built-in roles

Twelve roles come with the platform, for example **Super admin**, **Admin**, **Program leader**, **Project leader**,
**M&E (MEL) staff**, **Data manager**, **Enumerator** and **Senior management**. They are created once and never
overwritten, so your edits survive restarts. **Reset** on a role restores its defaults.

## Edit or create a role

1. Open **Roles & permissions** and choose a role (or **New role**).
2. Use the **permission picker** to tick what the role allows.
3. Set the **data scope** and privacy flags.
4. Save.

New permissions added by a software update are added to built-in roles whose defaults include them, without touching
the rest of your choices.

!!! tip "Per-person exceptions"
    Prefer roles for groups of people, and per-user grants or removals (on the user's access dialog) for exceptions.
