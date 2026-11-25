# Forms and data collectors

A project collects data through one or more **forms** built in KoboToolbox's FormBuilder. The platform links them and
controls who may fill them in.

## Link a form to a project

1. Open the project and its **Forms** section.
2. Choose **Link a form**. The list is read live from FormBuilder and shows **only forms you can edit there**.
3. Pick the form. It now belongs to the project, and its indicators can be mapped to it.

A project with linked forms only accepts indicators that point at one of those forms. Unlinking is refused while
indicators map its blocks.

## Assign data collectors

1. In the form's row, open **Data collectors**.
2. Select the people. They must be in your organisation tree and have permission to collect (the **Enumerator**
   role has it).
3. Save. Within a minute or so the platform creates each person a **personal data-collector link** in
   FormBuilder, and **emails them the link**: a web form link (works offline once opened) and, for Android, the
   KoboCollect server address.

The assignment's status shows whether the link is being created, ready, or failed (with the reason; it retries).

### Rotate or resend

- **New link:** *rotate* a collector's link if it was shared by mistake; the old link stops working and the new one is
  emailed.
- **Resend:** the email can be sent again from the API (`send-link`) if someone lost it.
- **Unassign:** removing a person revokes their links in FormBuilder. Deactivating a user does the same; the assignment
  returns if they are reactivated.

## The Forms page

**Admin → M&E Framework → Forms** (and the **Forms** app) lists each project's forms. Enumerators see only forms they
are assigned to, with their personal links; see [Enumerators](../../data-collection/enumerators.md).

!!! note "FormBuilder access follows the platform"
    A person's FormBuilder account is created and kept in step by the platform from their role and the forms of
    their projects. Permission `formbuilder:access` decides whether they have an account at all.
