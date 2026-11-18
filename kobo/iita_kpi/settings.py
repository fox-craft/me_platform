"""
KPI's production settings plus single sign-on through the platform's Keycloak.

Users sign in to KPI with their platform account: /accounts/login/ hands over to Keycloak (the
gateway redirects it; /accounts/login/?local=1 keeps the password form for the break-glass
super_admin). The first Keycloak sign-in creates the KPI user (or links an existing one with the
same verified email); the platform's API decides who may use KPI and which forms they see (iita_kpi/api.py user_access),
KeycloakSocialAccountAdapter only lets those users in. Self-registration with a KPI password is closed.
"""
import os
from urllib.parse import urlencode

from kobo.settings.prod import *  # noqa: F401,F403
from kobo.settings.prod import CONSTANCE_CONFIG, env

KEYCLOAK_ISSUER = os.environ['KEYCLOAK_ISSUER'].rstrip('/')
KEYCLOAK_PROVIDER_ID = 'keycloak'
KEYCLOAK_KOBO_CLIENT_ID = os.environ.get('KEYCLOAK_KOBO_CLIENT_ID', 'kobo-kpi')

SOCIALACCOUNT_PROVIDERS = {
    'openid_connect': {
        'OAUTH_PKCE_ENABLED': True,
        'APPS': [
            {
                'provider_id': KEYCLOAK_PROVIDER_ID,
                'name': 'IITA single sign-on',
                'client_id': KEYCLOAK_KOBO_CLIENT_ID,
                'secret': os.environ['KEYCLOAK_KOBO_CLIENT_SECRET'],
                'settings': {'server_url': KEYCLOAK_ISSUER},
            }
        ],
    }
}

SOCIALACCOUNT_ADAPTER = 'iita_kpi.adapter.KeycloakSocialAccountAdapter'
# Keycloak has the profile already: no KPI sign-up form, and no "continue?" page
SOCIALACCOUNT_AUTO_SIGNUP = True
SOCIALACCOUNT_LOGIN_ON_GET = True
# Keycloak verifies emails, so a sign-in reaches the KPI user who has that email
SOCIALACCOUNT_EMAIL_AUTHENTICATION = True
SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = True

# Accounts are created by the platform (and Keycloak), not by signing up on KPI
CONSTANCE_CONFIG['REGISTRATION_OPEN'] = (False, *CONSTANCE_CONFIG['REGISTRATION_OPEN'][1:])

# Signing out of KPI signs out of the platform: it hands over to the app's sign-out, which ends
# Keycloak's session with the id_token it holds (no confirmation page); Keycloak's logout page
# then ends the other apps' sessions (front-channel logout, iita_kpi/views.py) and returns to the
# platform's sign-in. Without the app's URL KPI falls back to Keycloak's own logout, which asks
# to confirm since KPI has no id_token to hint with.
IITA_APP_URL = os.environ.get('IITA_APP_URL', '').rstrip('/')
LOGOUT_REDIRECT_URL = (
    f'{IITA_APP_URL}/api/auth/federated-logout'
    if IITA_APP_URL
    else f'{KEYCLOAK_ISSUER}/protocol/openid-connect/logout?'
    + urlencode({
        'client_id': KEYCLOAK_KOBO_CLIENT_ID,
        'post_logout_redirect_uri': os.environ.get('KOBOFORM_URL', '').rstrip('/') + '/',
    })
)

# KPI's URLs plus the platform's private API (iita_kpi/api.py, service token KOBO_SERVICE_TOKEN)
ROOT_URLCONF = 'iita_kpi.urls'

# allauth ignores Django's LOGOUT_REDIRECT_URL (its own ACCOUNT_LOGOUT_REDIRECT_URL defaults to "/"):
# KPI ended its session and went home, whose login redirect signed the user straight back in through
# Keycloak's still-open session. Send logouts to the platform's single sign-out instead, and don't
# stop at allauth's "are you sure?" page, since KPI's sign-out link is a plain GET.
ACCOUNT_LOGOUT_REDIRECT_URL = LOGOUT_REDIRECT_URL
ACCOUNT_LOGOUT_ON_GET = True
