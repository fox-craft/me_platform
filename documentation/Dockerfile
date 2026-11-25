# The platform's documentation site: Zensical (MkDocs) builds the static site, nginx serves it.
# Build context is the repository root (it needs documentation/ and the generated SSV documents):
#   docker build -f documentation/Dockerfile .
FROM python:3.12-slim AS build
RUN pip install --no-cache-dir "zensical==0.1.3"
WORKDIR /src
COPY documentation/ ./documentation/
# the generated SSV documentation (PDFs, plain HTML, offline training site) is published under /assets/ssv/
COPY docs/SSV-v1.4-Documentation/ ./documentation/docs/assets/ssv/
WORKDIR /src/documentation
RUN zensical build --clean

FROM nginx:alpine
COPY --from=build /src/documentation/site /usr/share/nginx/html
RUN printf 'server {\n  listen 80;\n  absolute_redirect off;\n  root /usr/share/nginx/html;\n  index index.html;\n  location / { try_files $uri $uri/ =404; }\n  location ~* \\.(css|js|png|ico|svg|woff2?)$ { expires 7d; }\n}\n' > /etc/nginx/conf.d/default.conf
