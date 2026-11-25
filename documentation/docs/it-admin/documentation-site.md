# Documentation site

This site is part of the platform: a static site built with **Zensical** (the MkDocs successor from the Material for
MkDocs team) and served by the `docs` container at **`app.<domain>/guides/`** (a path of the app's own hostname: no extra DNS name or certificate).

## How it is built and deployed

- Sources: `documentation/` in the repository. `mkdocs.yml` is the configuration (Zensical reads it) and the pages are
  Markdown under `documentation/docs/`.
- The **SSV documentation** (PDFs, plain HTML, the training mini-site) is copied in from `docs/SSV-v1.4-Documentation/`
  during the image build.
- `documentation/Dockerfile` builds the site in a Python image and serves it from nginx. The `docs` service in
  `docker-compose.yml` builds it, so **`docker compose up -d` deploys it with the platform**, and the gateway routes
  `/guides/` on `app.<domain>` to it.

## Edit the pages

```sh
cd documentation
python3 -m venv .venv && .venv/bin/pip install zensical
./sync-ssv.sh                       # copies the SSV documents in (once, and when they change)
.venv/bin/zensical serve            # live preview at http://localhost:8000
```

Add a page by creating a Markdown file and listing it under `nav` in `mkdocs.yml`. Diagrams use Mermaid code fences.

## Publish a change

```sh
git pull
docker compose up -d --build docs
```

## Access

The site is **public to anyone who can reach `app.<domain>/guides/`** (it is served before sign-in); it holds no secrets, but the IT pages describe the
infrastructure. If you want to limit it, restrict the `/guides/` location at the server's nginx (or in the gateway) to your
network or VPN.

## Updating the SSV documents

Regenerate the SSV documents into `docs/SSV-v1.4-Documentation/`, then rebuild (`docker compose up -d --build docs`).
