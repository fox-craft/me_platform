# Documentation site

The platform's user and operations guide, built with **Zensical** (the MkDocs successor; it reads `mkdocs.yml`) and
deployed with the platform as the `docs` Compose service, served at **`app.<BASE_DOMAIN>/guides/`**.

```
documentation/
├── mkdocs.yml          site configuration and the navigation (organised by user flow)
├── docs/               the pages (Markdown)
│   ├── dashboards/         1. Dashboard guides
│   ├── dashboard-admin/    2. Dashboard administration: framework/ and iam/
│   ├── data-collection/    3. Data collection, incl. ssv/ (the Standardized Survey Vocabulary)
│   ├── it-admin/           4. IT administration
│   └── stylesheets/        the IITA palette
├── Dockerfile          builds the site (Zensical) and serves it with nginx; build context = repository root
├── Dockerfile.dockerignore
└── sync-ssv.sh         copies docs/SSV-v1.4-Documentation into docs/assets/ssv for local preview
```

The generated **SSV documents** (PDFs, plain HTML, the training mini-site) live in `../docs/SSV-v1.4-Documentation/` and
are copied into the site at `/assets/ssv/` when the image is built.

## Preview and edit

```sh
cd documentation
python3 -m venv .venv && .venv/bin/pip install zensical
./sync-ssv.sh                  # once, and when the SSV documents change
.venv/bin/zensical serve       # http://localhost:8000
```

Add a page: create the Markdown file, then list it under `nav` in `mkdocs.yml`.

## Build and deploy

```sh
docker compose up -d --build docs       # from the repository root
```

The gateway (`nginx/templates/default.conf.template`) routes `/guides/` on `app.<BASE_DOMAIN>` to the container, so
production needs no new DNS name, certificate or host-nginx block. The site is built with relative links, so it works
under the path. The app launcher shows a **Documentation** tile that opens it in a new tab (`DOCS_URL`, set by
`docker-compose.yml`).
