# Users

**Admin → Identity & Access → Users**.

## Invite someone

1. Choose **Invite user** and enter the name and email.
2. Pick their **entity** (organisation) and **roles**; add **program or project assignments** if their role is limited
   to them.
3. Save. The user is created as *pending activation* and the platform sets up their accounts, then emails the
   invitation:
    - password users get a **set-password link**;
    - people from an institution connected by single sign-on get "sign in with your organisation account".

The users list shows a **set-up status** while accounts are being created: pending, failed (with the reason, and a
**retry** action) or done. When everything is set up the user becomes **active**. **Resend invitation** sends the email
again.

## Approve an access request

When someone signs in with an organisation account nobody has set up, they get a "not provisioned" message and a
user appears with status **Access request**; the configured admin mailbox is also emailed.

1. Open the request, set their **entity** and **roles**.
2. **Activate**. They are emailed that access was granted.

## Edit access

Open a user and choose **Access** to change:

- **Roles**, **entity** and **active/inactive** state;
- **Data scope and privacy overrides** (see [Data scope and privacy](scope-and-privacy.md));
- **Extra permissions** granted or **removed**, on top of what their roles give;
- **Program and project assignments**.

Changes reach Keycloak and FormBuilder automatically; deactivating a user signs them out and revokes their data
collection links.

!!! warning "You can only give what you have"
    You can grant only the roles and permissions you hold yourself, and only to users in your organisation tree.

## Passwords

Admins can trigger a password reset (the user gets an email from the sign-in service). Users change their own password
and two-factor settings in **My Account**.
