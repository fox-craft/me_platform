from django.contrib.auth import logout
from django.conf import settings
from django.http import HttpResponse, HttpResponseRedirect
from django.views.decorators.cache import never_cache
from django.views.decorators.clickjacking import xframe_options_exempt
from django.views.decorators.http import require_GET


@require_GET
@never_cache
@xframe_options_exempt
def frontchannel_logout(request):
    """
    Keycloak's front-channel logout for KPI: when a Keycloak session ends (in the M&E app or in
    Keycloak), its logout page loads this URL in an iframe, with KPI's session cookie since it is
    the same site. Ending KPI's session here is what makes signing out anywhere sign out
    everywhere. Answers 200, and may be framed by Keycloak.
    """
    logout(request)
    return HttpResponse(status=200)


@never_cache
def single_logout(request):
    """
    Where KPI's Logout menu lands once KPI's own session is gone: the platform's single sign-out,
    which ends Keycloak's session (and so the other apps') instead of reloading KPI, whose login
    redirect would sign the user straight back in.
    """
    logout(request)
    return HttpResponseRedirect(settings.LOGOUT_REDIRECT_URL)
