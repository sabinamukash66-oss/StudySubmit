FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 STUDYSUBMIT_DB=/srv/data/studysubmit.sqlite
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --system --uid 10001 study && mkdir -p /srv/data && chown study /srv/data
COPY app app
COPY scripts scripts
USER study
EXPOSE 8000
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
