# KPI (the FormBuilder) with the M&E System platform's look: the stock image, its theme sources
# patched by apply_theme.py and its frontend recompiled with its own toolchain (the same webpack
# build and collectstatic steps as KPI's Dockerfile). Build context: kobo/theme.
#   ./kobo/kobo.sh build-theme      (or: docker build -f kobo/theme/kpi/Dockerfile kobo/theme)
ARG KPI_VERSION=2.026.37
FROM kobotoolbox/kpi:${KPI_VERSION}

COPY kpi/apply_theme.py /tmp/iita-theme/apply_theme.py
COPY assets /tmp/iita-theme/assets

WORKDIR /srv/src/kpi
RUN python3 /tmp/iita-theme/apply_theme.py /srv/src/kpi /tmp/iita-theme/assets \
    && npm run copy-fonts \
    && rm -rf jsapp/compiled webpack-stats.json staticfiles \
    && SKIP_TS_CHECK=true ./node_modules/.bin/webpack --config webpack/prod.config.js \
    && python manage.py collectstatic --noinput --ignore rest_framework \
    && rm -rf /tmp/iita-theme
