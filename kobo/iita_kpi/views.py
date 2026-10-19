from django.contrib.auth import logout
from django.http import HttpResponse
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
