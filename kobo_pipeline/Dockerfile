FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt ./
RUN pip install --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY . ./kobo_pipeline/

RUN chmod +x /app/kobo_pipeline/run_pipeline.sh

CMD ["/app/kobo_pipeline/run_pipeline.sh"]
