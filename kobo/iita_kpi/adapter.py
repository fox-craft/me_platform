import re

from allauth.account.utils import user_field, user_username
from allauth.core.exceptions import ImmediateHttpResponse
from allauth.socialaccount.helpers import render_authentication_error
from django.conf import settings
from django.contrib.auth import get_user_model
from django.urls import Resolver404, resolve
from django.utils.translation import gettext_lazy as t

from kobo.apps.accounts.adapter import SocialAccountAdapter
from kobo.apps.accounts.validators import USERNAME_MAX_LENGTH


def _claims(sociallogin) -> dict:
    """The Keycloak claims allauth kept: userinfo and/or id_token, flat or nested."""
    data = sociallogin.account.extra_data or {}
    merged = {}
    for part in (data.get('id_token'), data.get('userinfo'), data):
        if isinstance(part, dict):
            merged.update({k: v for k, v in part.items() if k not in ('id_token', 'userinfo')})
    return merged


def _roles(sociallogin) -> set:
    roles = _claims(sociallogin).get('roles') or []
    return set(roles if isinstance(roles, list) else [roles])


def _usable_in_urls(username: str) -> bool:
    """
    Data collection URLs start with the username (/<username>/formList, …); a name that is also
    one of KPI's own routes (admin, api, accounts, …) would make that user's forms unreachable.
    """
    try:
        return resolve(f'/{username}/formList').kwargs.get('username') == username
    except Resolver404:
        return False


def kpi_username(*candidates: str) -> str:
    """
    A unique KPI username (lowercase letters, digits and underscores, starting with a
    letter, at most 30 characters, not clashing with KPI's routes) from the first usable
    candidate (e.g. the email's local part).
    """
    base = ''
    for candidate in candidates:
        base = re.sub(r'[^a-z0-9_]+', '_', (candidate or '').split('@')[0].lower()).strip('_')
        if base:
            break
    if not base or not base[0].isalpha():
        base = f'u_{base}' if base else 'user'
    base = base[: USERNAME_MAX_LENGTH - 4]
    users = get_user_model().objects
    username, n = base, 1
    while users.filter(username=username).exists() or not _usable_in_urls(username):
        n += 1
        username = f'{base}_{n}'
    return username


class KeycloakSocialAccountAdapter(SocialAccountAdapter):
    """
    KPI's adapter for platform sign-ins through Keycloak: only users with a platform role
    allowed to use KoboToolbox get in (and are created on their first sign-in); platform super
    admins are KPI superusers, re-checked on every sign-in. Other providers keep KPI's rules.
    """

    @staticmethod
    def _is_keycloak(sociallogin) -> bool:
        return sociallogin.account.provider == settings.KEYCLOAK_PROVIDER_ID

    def _allowed(self, sociallogin) -> bool:
        allowed = settings.KOBO_ALLOWED_ROLES
        return not allowed or bool(_roles(sociallogin) & allowed)

    def is_open_for_signup(self, request, sociallogin):
        if self._is_keycloak(sociallogin):
            return self._allowed(sociallogin)
        return super().is_open_for_signup(request, sociallogin)

    def pre_social_login(self, request, sociallogin):
        super().pre_social_login(request, sociallogin)
        if not self._is_keycloak(sociallogin):
            return
        if not self._allowed(sociallogin):
            raise ImmediateHttpResponse(render_authentication_error(
                request,
                sociallogin.provider,
                error='not_allowed',
                extra_context={
                    'error_title': t('No access to data collection'),
                    'error_message': t(
                        'Your IITA Data Collection and M&E Platform account does not include KoboToolbox. '
                        'Ask your administrator for a role with data collection access.'
                    ),
                },
            ))
        if sociallogin.is_existing:
            self._sync_superuser(sociallogin.user, sociallogin)

    def populate_user(self, request, sociallogin, data):
        user = super().populate_user(request, sociallogin, data)
        if self._is_keycloak(sociallogin):
            claims = _claims(sociallogin)
            user_username(user, kpi_username(
                claims.get('preferred_username'), claims.get('email'), data.get('email')))
            user_field(user, 'first_name', claims.get('given_name') or data.get('first_name'))
            user_field(user, 'last_name', claims.get('family_name') or data.get('last_name'))
        return user

    def save_user(self, request, sociallogin, form=None):
        user = super().save_user(request, sociallogin, form)
        if self._is_keycloak(sociallogin):
            # no KPI password: they always come through Keycloak
            if user.has_usable_password():
                user.set_unusable_password()
                user.save(update_fields=['password'])
            self._sync_superuser(user, sociallogin)
        return user

    @staticmethod
    def _sync_superuser(user, sociallogin):
        superuser = bool(_roles(sociallogin) & settings.KOBO_SUPERUSER_ROLES)
        if user.pk and (user.is_superuser != superuser or user.is_staff != superuser):
            user.is_superuser = superuser
            user.is_staff = superuser
            user.save(update_fields=['is_superuser', 'is_staff'])
