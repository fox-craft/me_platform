"""
KPI's production settings plus single sign-on through the platform's Keycloak.

Users sign in to KPI with their platform account: /accounts/login/ hands over to Keycloak (the
gateway redirects it; /accounts/login/?local=1 keeps the password form for the break-glass
super_admin). The first Keycloak sign-in creates the KPI user (or links an existing one with the
same verified email); KeycloakSocialAccountAdapter decides who may use KPI from the token's
platform roles. Self-registration with a KPI password is closed.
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

KOBO_ALLOWED_ROLES = set(env.list('KOBO_ALLOWED_ROLES', str, []))
KOBO_SUPERUSER_ROLES = set(env.list('KOBO_SUPERUSER_ROLES', str, ['SUPER_ADMIN']))

# Accounts are created by the platform (and Keycloak), not by signing up on KPI
CONSTANCE_CONFIG['REGISTRATION_OPEN'] = (False, *CONSTANCE_CONFIG['REGISTRATION_OPEN'][1:])

# Signing out of KPI ends the Keycloak session too (Keycloak asks to confirm, since KPI has no
# id_token to hint with), then comes back to KPI, which asks to sign in again.
LOGOUT_REDIRECT_URL = (
    f'{KEYCLOAK_ISSUER}/protocol/openid-connect/logout?'
    + urlencode({
        'client_id': KEYCLOAK_KOBO_CLIENT_ID,
        'post_logout_redirect_uri': os.environ.get('KOBOFORM_URL', '').rstrip('/') + '/',
    })
)

# KPI's URLs plus the platform's private API (iita_kpi/api.py, service token KOBO_SERVICE_TOKEN)
ROOT_URLCONF = 'iita_kpi.urls'
