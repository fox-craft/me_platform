# Signing in and your home page

## Sign in

Open the platform's address (for example `https://app.<your-domain>`). You are sent to the **Amilen sign-in page**
(Keycloak), which handles passwords, organisation sign-in and password resets for every platform app.

- **With your organisation account:** if your institution is connected, choose the button for it (for example
  "Amilen Microsoft account"). No separate password is needed.
- **With email and password:** use the account you were invited with. The invitation email has a link to set the
  password. Forgotten it? Use *Forgot password* on the sign-in page.
- **No account yet?** There is no self-registration. If you sign in with an organisation account nobody has set
  up, you get an "account not provisioned" message and an administrator is notified; they place you and activate
  your access, and you receive an email when they do.

## Your home page

After signing in you land where your role usually works:

| If you are… | You land on |
|---|---|
| A partner, project role or member of a non-root organisation | the **Projects** dashboard |
| A program leader | the **Programs** dashboard |
| An enumerator (can collect data but has no dashboards) | **Forms** |
| Anyone else | the **apps** page, to choose from |

## The app launcher

The grid icon in the top bar lists the apps you may open, such as **Dashboards**, **GIS Map**, **Forms**,
**M&E Framework**, **Data**, **Identity & Access**, **FormBuilder**, **Documentation** and **My Account**. Apps you do
not have access to are not shown. FormBuilder, Documentation and My Account **open in a new tab**, so your session stays
open; FormBuilder and My Account are already signed in.

## Your profile

Open the menu at the bottom of the sidebar and choose **View profile**. It shows, read-only: your name and email,
your **tenant** (organisation) and **department / unit**, your roles, how far your data reaches (all organisations,
your organisation, your programs or your projects) with the programs and projects you are assigned to, any privacy
limits (verified results only, donor KPIs only, totals only), and every permission you hold, grouped by area.
Only an administrator can change these (Identity & Access).

The FormBuilder buttons on the Forms pages appear only if your account has the **FormBuilder access** permission.

## Your account

**My Account** opens the Keycloak account console: change your password, set up two-factor authentication and see
or end your sessions.

## Signing out

Sign out from the user menu. **Signing out of any platform app signs you out of all of them**: the dashboards,
FormBuilder and the sign-in page. If you stay inactive and your session expires, you are asked to sign in again
the next time you act.

!!! note
    A session that ends by expiry rather than by signing out is noticed at the next refresh, so another open tab
    can take a few minutes to follow.
