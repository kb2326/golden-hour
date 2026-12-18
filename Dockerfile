# Golden Hour in a container.
#   docker build -t golden-hour .
#   docker run --env-file .env -p 8017:8017 -v golden-hour-data:/data golden-hour        live AI (needs SARVAM_API_KEY)
#   docker run -p 8017:8017 golden-hour --offline                                         offline demo, clearly labelled
# To see /health from outside the container, add -e GOLDEN_HOUR_HEALTH_TOKEN=<secret> and open /health#token=<secret>.
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 GOLDEN_HOUR_DB=/data/golden_hour.db
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY golden_hour golden_hour
COPY data data
RUN useradd --create-home app && mkdir /data && chown app /data
USER app
VOLUME /data
EXPOSE 8017
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8017/api/about')"
ENTRYPOINT ["python", "-m", "golden_hour", "--host", "0.0.0.0"]
