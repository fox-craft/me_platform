"""
Private API for the M&E platform's API (Spring Boot), at /iita-api/ on KPI. Not for browsers:
every call must carry the shared service token (KOBO_SERVICE_TOKEN) as a Bearer token.

- PUT    /iita-api/users/                      the platform's FormBuilder access of a user (see user_access)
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

from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django_redis import get_redis_connection

from kobo.apps.data_collectors.constants import DC_ENKETO_URL_TEMPLATE
from kobo.apps.data_collectors.models import DataCollector, DataCollectorGroup
from kobo.apps.data_collectors.utils import get_redis_key_for_token_and_xform
from kpi.constants import (
    ASSET_TYPE_SURVEY,
    PERM_ADD_SUBMISSIONS,
    PERM_CHANGE_ASSET,
    PERM_CHANGE_SUBMISSIONS,
    PERM_VALIDATE_SUBMISSIONS,
    PERM_VIEW_ASSET,
    PERM_VIEW_SUBMISSIONS,
)
from kpi.models import Asset
from kpi.utils.object_permission import get_objects_for_user

from django.conf import settings

from .adapter import kpi_username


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


# ---------------------------------------------------------------- users

# KPI users whose library items (questions, blocks, templates, collections) are the organisation's
# shared library: every FormBuilder user can see and reuse them, not change them
LIBRARY_OWNERS = [u.strip() for u in os.environ.get('KOBO_LIBRARY_OWNERS', 'super_admin').split(',') if u.strip()]

# what a platform user gets on a form of their projects: build and edit it, and work with its data
# (not delete data or manage who else has access)
FORM_PERMS = [
    PERM_VIEW_ASSET,
    PERM_CHANGE_ASSET,
    PERM_ADD_SUBMISSIONS,
    PERM_VIEW_SUBMISSIONS,
    PERM_CHANGE_SUBMISSIONS,
    PERM_VALIDATE_SUBMISSIONS,
]


@service_api
@require_http_methods(['PUT'])
def user_access(request):
    """
    The platform's decision on what a user may do in the FormBuilder, from their platform
    permissions and data scope (backend kobo/KoboAccessSync):
      {email, first_name, last_name, active, all_forms, staff, form_uids, managed_uids}
    - active: may use the FormBuilder. Their KPI account is created (no KPI password; the first
      single sign-on with that email links to it) or activated, else deactivated.
    - all_forms: sees every form (a KPI superuser; `staff` also opens KPI's admin site).
    - every active user can view (and so reuse) the shared library, see LIBRARY_OWNERS: viewing lets
      them add an item to their own form, where it is copied and can be edited, while the library
      item itself stays as it is.
    - otherwise they get form_uids, and lose the forms in managed_uids that aren't in it (the
      forms linked to projects); forms outside managed_uids keep KPI's own sharing.
    """
    body = _body(request)
    email = body['email'].strip()
    active = bool(body.get('active'))
    all_forms = active and bool(body.get('all_forms'))
    staff = all_forms and bool(body.get('staff'))
    User = get_user_model()
    users = list(User.objects.filter(email__iexact=email))
    if not users:
        if not active:
            return JsonResponse({'kpi_user': False})
        user = User(
            username=kpi_username(email),
            email=email,
            first_name=(body.get('first_name') or '')[:150],
            last_name=(body.get('last_name') or '')[:150],
        )
        user.set_unusable_password()
        user.save()
        EmailAddress.objects.update_or_create(
            user=user, email=email, defaults={'verified': True, 'primary': True}
        )
        users = [user]
    for user in users:
        changes = {'is_active': active, 'is_superuser': all_forms, 'is_staff': staff}
        changed = [f for f, v in changes.items() if getattr(user, f) != v]
        if changed:
            for field in changed:
                setattr(user, field, changes[field])
            user.save(update_fields=changed)
        if active:
            _share_library(user)
        if active and not all_forms:
            _sync_form_perms(user, set(body.get('form_uids') or []), set(body.get('managed_uids') or []))
    return JsonResponse({'kpi_user': True, 'usernames': [u.username for u in users]})


def _share_library(user):
    """View access to the library items of LIBRARY_OWNERS (everything of theirs that isn't a survey)."""
    items = Asset.objects.filter(owner__username__in=LIBRARY_OWNERS).exclude(asset_type=ASSET_TYPE_SURVEY)
    for asset in items.exclude(owner_id=user.pk):
        if not user.has_perm(PERM_VIEW_ASSET, asset):
            asset.assign_perm(user, PERM_VIEW_ASSET)


def _sync_form_perms(user, allowed: set, managed: set):
    for asset in Asset.objects.filter(uid__in=managed, asset_type=ASSET_TYPE_SURVEY):
        if asset.owner_id == user.pk:
            continue
        if asset.uid in allowed:
            for perm in FORM_PERMS:
                asset.assign_perm(user, perm)
        else:
            # removing view access takes the permissions that depend on it along
            for perm in reversed(FORM_PERMS):
                asset.remove_perm(user, perm)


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
    group = DataCollectorGroup.objects.create(name=f'M&E System · {asset.name}'[:200], owner=asset.owner)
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
