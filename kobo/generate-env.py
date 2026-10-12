#!/usr/bin/env python3
"""
Generates KoboToolbox's configuration (../kobo-env and kobo-docker's *.override.yml) for this
platform with kobo-install's own templates and renderer, without its interactive setup:

- domain and scheme from the root .env (BASE_DOMAIN, PUBLIC_SCHEME): KPI at formbuilder.<domain>,
  the OpenRosa endpoint at kc.<domain>, Enketo at ee.<domain>;
- behind the platform's gateway (no Let's Encrypt, no published ports);
- SMTP from backend/.env.local.

Secrets (database passwords, Django/Enketo keys, the break-glass super_admin password) are
generated on the first run and kept in kobo-env/.iita-run.json, so re-running keeps them.

usage (repo root): python3 kobo/generate-env.py   (or ./kobo/kobo.sh generate)
"""
import base64
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
KOBO_VERSION = '2.026.37'  # = the me_data submodule's tag; upgrade both together
KOBO_INSTALL_DIR = os.path.join(ROOT, 'kobo', '.kobo-install')
KOBO_DOCKER_DIR = os.path.join(ROOT, 'me_data')
KOBO_ENV_DIR = os.path.join(ROOT, 'kobo-env')
STATE_FILE = os.path.join(KOBO_ENV_DIR, '.iita-run.json')


def read_env(path):
    values = {}
    if not os.path.exists(path):
        return values
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, value = line.split('=', 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def ensure_kobo_install():
    if not os.path.isdir(os.path.join(KOBO_INSTALL_DIR, 'helpers')):
        print(f'Fetching kobo-install {KOBO_VERSION}…')
        subprocess.run(['git', 'clone', '-q', '--depth', '1', '--branch', KOBO_VERSION,
                        'https://github.com/kobotoolbox/kobo-install.git', KOBO_INSTALL_DIR], check=True)
    sys.path.insert(0, KOBO_INSTALL_DIR)


def main():
    platform = read_env(os.path.join(ROOT, '.env'))
    backend = read_env(os.path.join(ROOT, 'backend', '.env.local'))
    domain = platform.get('BASE_DOMAIN', 'me.test')
    https = platform.get('PUBLIC_SCHEME', 'http') == 'https'

    ensure_kobo_install()
    # kobo-install lists the host's network interfaces only for workstation installs (fake DNS
    # to the host's IP); this isn't one, so an empty stand-in for netifaces saves installing it.
    import types
    sys.modules.setdefault('netifaces', types.SimpleNamespace(
        AF_INET=2, interfaces=lambda: [], ifaddresses=lambda interface: {}))
    from helpers.config import Config  # noqa: E402  (kobo-install)
    from helpers.template import Template  # noqa: E402

    # kobo-install's defaults (fresh secrets), then the secrets of an earlier run
    config = Config.get_template()
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            config.update(json.load(f))

    config.update({
        'kobodocker_path': KOBO_DOCKER_DIR,
        'install_mode': 'production',
        'local_installation': False,
        'multi': False,  # front end and back end on this host
        'server_role': 'frontend',
        'public_domain_name': domain,
        'kpi_subdomain': 'formbuilder',
        'kc_subdomain': 'kc',
        'ee_subdomain': 'ee',
        'internal_domain_name': 'docker.internal',
        'private_domain_name': 'kobo.private',
        'use_private_dns': False,
        'https': https,
        # behind the platform gateway: it terminates TLS and routes the subdomains to kobo's nginx
        'proxy': True,
        'use_letsencrypt': False,
        'exposed_nginx_docker_port': '80',
        'expose_backend_ports': False,
        'dev_mode': False,
        'staging_mode': False,
        'debug': False,
        'use_aws': False,
        'use_backup': False,
        'use_celery': True,
        'super_user_username': config.get('super_user_username') or 'super_admin',
        'smtp_host': backend.get('SPRING_SMTP_HOST', ''),
        'smtp_port': backend.get('SPRING_SMTP_PORT', '587'),
        'smtp_user': backend.get('SPRING_SMTP_USER', ''),
        'smtp_password': backend.get('SPRING_SMTP_PASS', ''),
        'smtp_use_tls': True,
        'default_from_email': backend.get('APP_EMAIL_ORIGIN', 'support@kobo.local'),
    })

    # kobo-install's Config reads its answers from .run.conf in its own directory
    with open(os.path.join(KOBO_INSTALL_DIR, Config.CONFIG_FILE), 'w') as f:
        json.dump(config, f, indent=2)
    Template.render(Config(), force=True)

    # Inside Docker the public hostnames resolve to the gateway (a private address), which
    # Enketo refuses by default when fetching forms from KPI.
    enketo_config = os.path.join(KOBO_ENV_DIR, 'enketo_express', 'config.json')
    with open(enketo_config) as f:
        enketo = json.load(f)
    enketo['ip filtering']['allowPrivateIPAddress'] = True
    # The platform's look (kobo/theme): the IITA logo in the form header, linking to the app, and
    # no "Powered by" footer (Enketo's own setting). Colours and font: the gateway's ee. block.
    with open(os.path.join(ROOT, 'kobo', 'theme', 'assets', 'iita_logo.png'), 'rb') as f:
        logo = base64.b64encode(f.read()).decode()
    scheme = 'https' if https else 'http'
    enketo['logo'] = {'source': f'data:image/png;base64,{logo}', 'href': f'{scheme}://app.{domain}'}
    enketo['hide powered by'] = True
    with open(enketo_config, 'w') as f:
        json.dump(enketo, f, indent=4)

    os.makedirs(KOBO_ENV_DIR, exist_ok=True)
    with open(STATE_FILE, 'w') as f:
        json.dump(config, f, indent=2)
    os.chmod(STATE_FILE, 0o600)

    scheme = 'https' if https else 'http'
    print(f'Generated {os.path.relpath(KOBO_ENV_DIR, ROOT)}/ for {scheme}://formbuilder.{domain}')
    print(f"Break-glass KPI superuser: {config['super_user_username']} "
          f'(password in {os.path.relpath(STATE_FILE, ROOT)}, key super_user_password)')


if __name__ == '__main__':
    main()
