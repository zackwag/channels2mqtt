import json
import logging
import os
import sys
import time
from datetime import UTC, datetime

import paho.mqtt.client as mqtt
import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)


def require_env(key):
    value = os.environ.get(key)
    if not value:
        raise OSError(f"Channels2MQTT: Required environment variable '{key}' is not set.")
    return value


def get_bool_env(key, default=False):
    return os.environ.get(key, str(default)).lower() in ("true", "1", "yes")


_TLS_TRUE = ("true", "1", "yes")
_TLS_FALSE = ("false", "0", "no")


def mqtt_tls_from_env(environ):
    """Return paho tls_set() kwargs from the MQTT_TLS / MQTT_*_CERT / MQTT_CLIENT_KEY
    env vars, or None for plain TCP. Raises OSError on a conflicting combination."""
    raw = environ.get("MQTT_TLS", "").strip().lower()
    if raw and raw not in _TLS_TRUE + _TLS_FALSE:
        raise OSError(
            f"Channels2MQTT: MQTT_TLS must be true or false, got {environ['MQTT_TLS']!r}."
        )
    files = {
        name: environ.get(name) or None
        for name in ("MQTT_CA_CERT", "MQTT_CLIENT_CERT", "MQTT_CLIENT_KEY")
    }
    set_files = [name for name, path in files.items() if path]
    if raw in _TLS_FALSE and set_files:
        raise OSError(f"Channels2MQTT: MQTT_TLS is false but {', '.join(set_files)} is set.")
    if bool(files["MQTT_CLIENT_CERT"]) != bool(files["MQTT_CLIENT_KEY"]):
        raise OSError("Channels2MQTT: MQTT_CLIENT_CERT and MQTT_CLIENT_KEY must be set together.")
    if raw not in _TLS_TRUE and not set_files:
        return None
    return {
        "ca_certs": files["MQTT_CA_CERT"],
        "certfile": files["MQTT_CLIENT_CERT"],
        "keyfile": files["MQTT_CLIENT_KEY"],
    }


def load_addon_options(environ, path="/data/options.json"):
    """As a Home Assistant add-on, the Supervisor writes options here instead of setting
    env vars. Copy them in as upper-cased env vars; anything already set wins."""
    try:
        with open(path) as f:
            options = json.load(f)
    except FileNotFoundError:
        return
    for key, value in options.items():
        if value is None or value == "":
            continue
        environ.setdefault(
            key.upper(), str(value).lower() if isinstance(value, bool) else str(value)
        )


# --- Config from environment variables ---
load_addon_options(os.environ)
CHANNELS_HOST = require_env("CHANNELS_HOST")
CHANNELS_PORT = os.environ.get("CHANNELS_PORT", "8089")
MQTT_HOST = require_env("MQTT_HOST")
MQTT_PORT = int(os.environ.get("MQTT_PORT") or "1883")
MQTT_TLS = mqtt_tls_from_env(os.environ)
if MQTT_TLS and MQTT_TLS["certfile"]:
    # A client certificate can be the whole login; username / password are optional as a pair.
    MQTT_USER = os.environ.get("MQTT_USER")
    MQTT_PASS = os.environ.get("MQTT_PASS")
    if bool(MQTT_USER) != bool(MQTT_PASS):
        raise OSError("Channels2MQTT: MQTT_USER and MQTT_PASS must be set together.")
else:
    MQTT_USER = require_env("MQTT_USER")
    MQTT_PASS = require_env("MQTT_PASS")
MQTT_TOPIC = os.environ.get("MQTT_TOPIC", "channels2mqtt/latest_recording")
UPCOMING_TOPIC = os.environ.get("UPCOMING_TOPIC", "channels2mqtt/upcoming_recordings")
ALL_RECORDINGS_TOPIC = os.environ.get("ALL_RECORDINGS_TOPIC", "channels2mqtt/all_recordings")
POLL_INTERVAL = int(os.environ.get("POLL_INTERVAL", "60"))
LATEST_INCLUDE_WATCHED = get_bool_env("LATEST_INCLUDE_WATCHED", False)
ALL_INCLUDE_WATCHED = get_bool_env("ALL_INCLUDE_WATCHED", False)
LATEST_INCLUDE_IN_PROGRESS = get_bool_env("LATEST_INCLUDE_IN_PROGRESS", False)
INCLUDE_IMPORTS = get_bool_env("INCLUDE_IMPORTS", True)

BASE_API = f"http://{CHANNELS_HOST}:{CHANNELS_PORT}/api/v1/all?order=desc"
RECORDINGS_API = BASE_API if LATEST_INCLUDE_WATCHED else f"{BASE_API}&watched=false"
ALL_API = BASE_API if ALL_INCLUDE_WATCHED else f"{BASE_API}&watched=false"
IMPORTS_API = f"{BASE_API}&source=imports"
UPCOMING_API = f"http://{CHANNELS_HOST}:{CHANNELS_PORT}/api/v1/jobs"

DEVICE = {
    "identifiers": ["channels_dvr"],
    "name": "Channels DVR",
    "model": "Channels DVR Server",
    "manufacturer": "Fancy Bits",
}


# --- Latest Recording ---


def publish_recording_discovery(client):
    discovery_payload = {
        "name": "Latest Recording",
        "unique_id": "latest_recording",
        "state_topic": MQTT_TOPIC,
        "value_template": "{{ value_json.title }}",
        "json_attributes_topic": MQTT_TOPIC,
        "icon": "mdi:television-play",
        "device": DEVICE,
    }
    client.publish(
        "homeassistant/sensor/channels_dvr_latest_recording/config",
        json.dumps(discovery_payload),
        retain=True,
    )
    log.info("Channels2MQTT: Published latest recording discovery config")


def exclude_imports(recordings):
    # The API takes a single source, so drop imports by ID instead of allowlisting every other source.
    response = requests.get(IMPORTS_API, timeout=10)
    response.raise_for_status()
    import_ids = {r["id"] for r in response.json()}
    return [r for r in recordings if r.get("id") not in import_ids]


def get_latest_recording():
    try:
        response = requests.get(RECORDINGS_API, timeout=10)
        response.raise_for_status()
        recordings = response.json()
        if not LATEST_INCLUDE_IN_PROGRESS:
            recordings = [r for r in recordings if r.get("completed", False)]
        if not INCLUDE_IMPORTS:
            recordings = exclude_imports(recordings)
        if recordings:
            return recordings[0]
    except requests.RequestException as e:
        log.error(f"Channels2MQTT: Failed to fetch latest recording: {e}")
    return None


def build_recording_payload(recording):
    duration_mins = round(recording.get("duration", 0) / 60)
    return {
        "id": recording.get("id", ""),
        "title": recording.get("title", ""),
        "episode": recording.get("episode_title", ""),
        "season": recording.get("season_number", ""),
        "episode_number": recording.get("episode_number", ""),
        "channel": recording.get("channel", ""),
        "duration_mins": duration_mins,
        "genres": recording.get("genres", []),
        "summary": recording.get("summary", ""),
        "image_url": recording.get("image_url", ""),
        "thumbnail_url": recording.get("thumbnail_url", ""),
        "completed": recording.get("completed", False),
        "corrupted": recording.get("corrupted", False),
        "watched": recording.get("watched", False),
        "created_at": recording.get("created_at", ""),
    }


# --- All Recordings ---


def publish_all_recordings_discovery(client):
    discovery_payload = {
        "name": "All Recordings",
        "unique_id": "all_recordings",
        "state_topic": ALL_RECORDINGS_TOPIC,
        "value_template": "{{ value_json.count }}",
        "json_attributes_topic": ALL_RECORDINGS_TOPIC,
        "icon": "mdi:television-pause",
        "unit_of_measurement": "recordings",
        "device": DEVICE,
    }
    client.publish(
        "homeassistant/sensor/channels_dvr_all_recordings/config",
        json.dumps(discovery_payload),
        retain=True,
    )
    log.info("Channels2MQTT: Published all recordings discovery config")


def get_all_recordings():
    try:
        response = requests.get(ALL_API, timeout=10)
        response.raise_for_status()
        recordings = response.json()
        if not INCLUDE_IMPORTS:
            recordings = exclude_imports(recordings)
        return recordings
    except requests.RequestException as e:
        log.error(f"Channels2MQTT: Failed to fetch all recordings: {e}")
    return []


def process_all_recordings(client):
    recordings = get_all_recordings()
    payload = {
        "count": len(recordings),
        "recordings": [build_recording_payload(r) for r in recordings],
    }
    client.publish(ALL_RECORDINGS_TOPIC, json.dumps(payload), retain=True)
    log.info(f"Channels2MQTT: {len(recordings)} total recording(s) published")


# --- Upcoming Recordings ---


def publish_upcoming_discovery(client):
    discovery_payload = {
        "name": "Upcoming Recordings",
        "unique_id": "upcoming_recordings",
        "state_topic": UPCOMING_TOPIC,
        "value_template": "{{ value_json.count }}",
        "json_attributes_topic": UPCOMING_TOPIC,
        "icon": "mdi:television-guide",
        "unit_of_measurement": "recordings",
        "device": DEVICE,
    }
    client.publish(
        "homeassistant/sensor/channels_dvr_upcoming_recordings/config",
        json.dumps(discovery_payload),
        retain=True,
    )
    log.info("Channels2MQTT: Published upcoming recordings discovery config")


def build_upcoming_payload(job):
    item = job.get("item", {})
    start_dt = datetime.fromtimestamp(job["start_time"], tz=UTC).isoformat()
    end_dt = datetime.fromtimestamp(job["end_time"], tz=UTC).isoformat()
    duration_mins = round(job.get("duration", 0) / 60)
    return {
        "id": job.get("id", ""),
        "title": job.get("name", ""),
        "episode": item.get("episode_title", ""),
        "season": item.get("season_number", ""),
        "episode_number": item.get("episode_number", ""),
        "channels": job.get("channels", []),
        "start_time": start_dt,
        "end_time": end_dt,
        "duration_mins": duration_mins,
        "summary": item.get("summary", ""),
        "image_url": item.get("image_url", ""),
        "genres": item.get("genres", []),
        "cast": item.get("cast", []),
        "content_rating": item.get("content_rating", ""),
        "original_air_date": item.get("original_air_date", ""),
        "tags": item.get("tags", []),
        "skipped": job.get("skipped", False),
        "failed": job.get("failed", False),
    }


def get_upcoming_jobs():
    try:
        response = requests.get(UPCOMING_API, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        log.error(f"Channels2MQTT: Failed to fetch upcoming jobs: {e}")
    return []


def process_upcoming(client):
    now = datetime.now(tz=UTC).timestamp()
    jobs = get_upcoming_jobs()

    upcoming = [
        build_upcoming_payload(job)
        for job in jobs
        if job.get("start_time", 0) >= now and not job.get("skipped", False)
    ]

    payload = {"count": len(upcoming), "recordings": upcoming}

    client.publish(UPCOMING_TOPIC, json.dumps(payload), retain=True)
    log.info(f"Channels2MQTT: {len(upcoming)} upcoming recording(s) published")


# --- Main ---


def main():
    log.info("Channels2MQTT starting...")

    client = mqtt.Client(client_id="channels2mqtt")
    if MQTT_USER:
        client.username_pw_set(MQTT_USER, MQTT_PASS)
    if MQTT_TLS:
        try:
            client.tls_set(**MQTT_TLS)
        except OSError as e:  # covers ssl.SSLError (bad cert/key) and missing files
            log.error(f"Channels2MQTT: Failed to set up MQTT TLS: {e}")
            sys.exit(1)
    client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
    client.loop_start()
    log.info(
        f"Channels2MQTT: Connected to MQTT at {MQTT_HOST}:{MQTT_PORT}{' (TLS)' if MQTT_TLS else ''}"
    )

    publish_recording_discovery(client)
    publish_upcoming_discovery(client)
    publish_all_recordings_discovery(client)

    # Seed seen IDs from all currently known recordings so we don't
    # fire spurious notifications for pre-existing recordings on startup.
    seen_recording_ids = set()
    for r in get_all_recordings():
        seen_recording_ids.add(r.get("id"))
    log.info(f"Channels2MQTT: Seeded {len(seen_recording_ids)} existing recording ID(s)")

    while True:
        # Latest recording
        recording = get_latest_recording()
        if recording:
            current_id = recording.get("id")
            if current_id not in seen_recording_ids:
                payload = build_recording_payload(recording)
                client.publish(MQTT_TOPIC, json.dumps(payload), retain=True)
                log.info(
                    f"Channels2MQTT: New recording detected: {payload['title']} - {payload['episode']}"
                )
                seen_recording_ids.add(current_id)
            else:
                log.debug("Channels2MQTT: No new recording detected.")
        else:
            log.warning("Channels2MQTT: No recordings returned from Channels DVR.")

        # Upcoming recordings
        process_upcoming(client)

        # All recordings
        process_all_recordings(client)

        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    main()
