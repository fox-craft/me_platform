"""
Private API for the M&E platform's API (Spring Boot), at /iita-api/ on KPI. Not for browsers:
every call must carry the shared service token (KOBO_SERVICE_TOKEN) as a Bearer token.

- GET    /iita-api/forms/?email=…              survey forms the KPI user with that email can edit
- GET    /iita-api/forms/<uid>/                one form with its structure (groups, questions, choices)
- POST   /iita-api/collectors/                 {asset_uid, name} → a data collector for that form
- PUT    /iita-api/collectors/<uid>/           {name} → rename
- POST   /iita-api/collectors/<uid>/rotate/    new token (old links stop working)
- DELETE /iita-api/collectors/<uid>/           revoke

Data collectors are KPI's own (kobo.apps.data_collectors): one collector group per form, so a
collector reaches exactly the forms it was given. KPI's signals create and remove the
collector's Enketo links; collectors' submissions are logged in the project history with the
collector's name.
"""
import hmac
import json
import os

from django.contrib.auth import get_user_model
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django_redis import get_redis_connection

from kobo.apps.data_collectors.constants import DC_ENKETO_URL_TEMPLATE
from kobo.apps.data_collectors.models import DataCollector, DataCollectorGroup
from kobo.apps.data_collectors.utils import get_redis_key_for_token_and_xform
from kpi.constants import ASSET_TYPE_SURVEY, PERM_CHANGE_ASSET
from kpi.models import Asset
from kpi.utils.object_permission import get_objects_for_user

from django.conf import settings


def _authorized(request) -> bool:
    expected = os.environ.get('KOBO_SERVICE_TOKEN', '')
    given = request.headers.get('Authorization', '').removeprefix('Bearer ').strip()
    return bool(expected) and hmac.compare_digest(given, expected)


def service_api(view):
    @csrf_exempt
    def wrapped(request, *args, **kwargs):
        if not _authorized(request):
            return JsonResponse({'error': 'unauthorized'}, status=401)
        try:
            return view(request, *args, **kwargs)
        except (Asset.DoesNotExist, DataCollector.DoesNotExist):
            return JsonResponse({'error': 'not_found'}, status=404)
        except (KeyError, ValueError) as e:
            return JsonResponse({'error': 'bad_request', 'message': str(e)}, status=400)
    return wrapped


def _body(request) -> dict:
    return json.loads(request.body or b'{}')


# ---------------------------------------------------------------- forms

def _form_summary(asset: Asset) -> dict:
    return {
        'uid': asset.uid,
        'name': asset.name,
        'owner': asset.owner.username if asset.owner else None,
        'deployment_status': asset.deployment_status,
        'date_modified': asset.date_modified.isoformat() if asset.date_modified else None,
        'date_deployed': (
            asset.latest_deployed_version.date_modified.isoformat()
            if asset.has_deployment and asset.latest_deployed_version else None
        ),
        'submission_count': asset.deployment.submission_count if asset.has_deployment else 0,
        'formbuilder_url': f'{settings.KOBOFORM_URL}/#/forms/{asset.uid}/summary',
    }


@service_api
@require_http_methods(['GET'])
def forms(request):
    email = request.GET['email'].strip()
    users = list(get_user_model().objects.filter(email__iexact=email, is_active=True))
    if not users:
        # they haven't opened the form builder yet, so KPI doesn't know them
        return JsonResponse({'kpi_user': False, 'forms': []})
    assets = {}
    for user in users:
        qs = get_objects_for_user(user, PERM_CHANGE_ASSET, Asset.objects.filter(asset_type=ASSET_TYPE_SURVEY))
        for asset in qs.select_related('owner').order_by('-date_modified')[:500]:
            assets[asset.uid] = asset
    return JsonResponse({
        'kpi_user': True,
        'usernames': [u.username for u in users],
        'forms': [_form_summary(a) for a in assets.values()],
    })


def _label(row: dict) -> str | None:
    label = row.get('label')
    if isinstance(label, list):
        label = next((item for item in label if item), None)
    return label


def _structure(content: dict) -> dict:
    """
    Groups and questions of a survey, with paths as they appear in submissions
    (group/subgroup/question). A question's `groups` are its enclosing group names, innermost
    last: the pipeline's block key is one of them.
    """
    choices: dict[str, list] = {}
    for choice in content.get('choices', []) or []:
        choices.setdefault(choice.get('list_name'), []).append(
            {'name': choice.get('name') or choice.get('$autoname'), 'label': _label(choice)}
        )
    groups, questions, stack = [], [], []
    for row in content.get('survey', []) or []:
        row_type = (row.get('type') or '').strip()
        name = row.get('name') or row.get('$autoname')
        if row_type in ('begin_group', 'begin group', 'begin_repeat', 'begin repeat'):
            stack.append(name)
            groups.append({
                'name': name,
                'path': '/'.join(stack),
                'label': _label(row),
                'repeat': 'repeat' in row_type,
                'parents': stack[:-1],
            })
        elif row_type in ('end_group', 'end group', 'end_repeat', 'end repeat'):
            if stack:
                stack.pop()
        elif name and row_type not in ('note',):
            base_type = row_type.split(' ')[0]
            list_name = row.get('select_from_list_name') or (
                row_type.split(' ')[1] if ' ' in row_type else None
            )
            questions.append({
                'name': name,
                'path': '/'.join([*stack, name]),
                'type': base_type,
                'label': _label(row),
                'groups': list(stack),
                'choices': choices.get(list_name, []) if base_type.startswith('select') else [],
            })
    return {'groups': groups, 'questions': questions}


@service_api
@require_http_methods(['GET'])
def form(request, uid):
    asset = Asset.objects.select_related('owner').get(uid=uid, asset_type=ASSET_TYPE_SURVEY)
    # the deployed version is what submissions follow; a draft only has its current content
    version = asset.latest_deployed_version if asset.has_deployment else None
    content = version.version_content if version else asset.content
    return JsonResponse({**_form_summary(asset), **_structure(content or {})})


# ---------------------------------------------------------------- data collectors

def _enketo_url(collector: DataCollector, asset_uid: str) -> str | None:
    redis_client = get_redis_connection('enketo_redis_main')
    enketo_id = redis_client.get(get_redis_key_for_token_and_xform(collector.token, asset_uid))
    return f'{settings.ENKETO_URL}/x/{enketo_id.decode()}' if enketo_id else None


def _collector(collector: DataCollector) -> dict:
    asset = collector.group.assets.first() if collector.group else None
    return {
        'uid': collector.uid,
        'name': collector.name,
        'asset_uid': asset.uid if asset else None,
        # KoboCollect server URL: the token authenticates, no username or password
        'collect_url': DC_ENKETO_URL_TEMPLATE.format(collector.token),
        'enketo_url': _enketo_url(collector, asset.uid) if asset else None,
    }


def _group_for(asset: Asset) -> DataCollectorGroup:
    """The form's collector group (one per form), created when it has none."""
    if asset.data_collector_group_id:
        return asset.data_collector_group
    group = DataCollectorGroup.objects.create(name=f'IITA M&E · {asset.name}'[:200], owner=asset.owner)
    asset.data_collector_group = group
    asset.save(update_fields=['data_collector_group'], adjust_content=False)
    return group


@service_api
@require_http_methods(['POST'])
def collectors(request):
    body = _body(request)
    asset = Asset.objects.get(uid=body['asset_uid'], asset_type=ASSET_TYPE_SURVEY)
    if not asset.has_deployment:
        raise ValueError(f'Form {asset.uid} is not deployed')
    with transaction.atomic():
        # lock the form: concurrent requests for it must share one group, not each create one
        asset = Asset.objects.select_for_update().get(pk=asset.pk)
        group = _group_for(asset)
        collector = DataCollector(name=(body.get('name') or '')[:200])
        collector.save()
        # joining the group afterwards is what KPI's signal turns into the Enketo link
        collector.group = group
        collector.save()
    return JsonResponse(_collector(collector), status=201)


@service_api
@require_http_methods(['GET', 'PUT', 'DELETE'])
def collector(request, uid):
    collector = DataCollector.objects.select_related('group').get(uid=uid)
    if request.method == 'DELETE':
        collector.delete()  # KPI's signal removes its Enketo links
        return JsonResponse({}, status=204)
    if request.method == 'PUT':
        collector.name = (_body(request).get('name') or collector.name or '')[:200]
        collector.save()
    return JsonResponse(_collector(collector))


@service_api
@require_http_methods(['POST'])
def rotate_collector(request, uid):
    collector = DataCollector.objects.select_related('group').get(uid=uid)
    collector.rotate_token()
    return JsonResponse(_collector(collector))
