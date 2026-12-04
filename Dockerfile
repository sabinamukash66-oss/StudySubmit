FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /srv
COPY requirements.txt .
RUN sed '/^playwright/d; /^python-docx/d; /^locust/d; /^matplotlib/d; /^psutil/d' requirements.txt > /tmp/container-requirements.txt \
    && pip install --no-cache-dir --disable-pip-version-check -r /tmp/container-requirements.txt \
    && useradd --system --uid 10001 study
RUN mkdir -p /srv/data && chown study /srv/data
ENV STUDYSUBMIT_DB=/srv/data/studysubmit.sqlite
COPY app app
COPY tests tests
COPY scripts scripts
USER study
EXPOSE 8000
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
