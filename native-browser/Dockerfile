FROM node:22-bookworm-slim AS webbuild
WORKDIR /build
COPY package*.json ./
RUN npm ci
COPY app ./app
COPY tools ./tools
RUN npm run build:web && mkdir /bundle && cp -a dist/seren7-web-*/. /bundle/
FROM mcr.microsoft.com/playwright/python:v1.57.0-noble
WORKDIR /srv
RUN pip install --no-cache-dir playwright==1.57.0 aiohttp==3.13.2
COPY --from=webbuild /bundle /srv/app
COPY native-browser/browser_host.py native-browser/pilot_service.py native-browser/public_document.py native-browser/interactive_browser.py native-browser/fetch_engine.py native-browser/search_engine.py native-browser/exa_provider.py /srv/
USER pwuser
ENV PYTHONUNBUFFERED=1
CMD ["python", "pilot_service.py"]
