"""KPI's URLs plus the platform's private API (iita_kpi.api) under /iita-api/."""
from django.urls import include, path

from . import api, views

urlpatterns = [
    path('iita-sso/frontchannel-logout/', views.frontchannel_logout),
    path('iita-sso/logout/', views.single_logout),
    path('iita-api/users/', api.user_access),
    path('iita-api/forms/', api.forms),
    path('iita-api/forms/<str:uid>/', api.form),
    path('iita-api/collectors/', api.collectors),
    path('iita-api/collectors/<str:uid>/', api.collector),
    path('iita-api/collectors/<str:uid>/rotate/', api.rotate_collector),
    path('', include('kobo.urls')),
]
