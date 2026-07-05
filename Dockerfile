# geopulse — tiny, stdlib-only image. Pulls no model weights or heavy deps;
# geopulse just fetches public feeds and exports ATAK / Google Earth formats.
FROM python:3.12-slim

WORKDIR /app
COPY . /app
RUN pip install --no-cache-dir .

# Default to offline so `docker run geopulse ...` is deterministic and never
# reaches out unless you explicitly override it.
ENV GEOPULSE_OFFLINE=1

ENTRYPOINT ["geopulse"]
CMD ["list-sources"]
