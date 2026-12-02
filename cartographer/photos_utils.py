# Copyright 2026 sigfridvonshrink
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
import sys
import copy
import json
import hashlib
import math
import re
import shutil
import tempfile
from datetime import datetime, timedelta, timezone
import sqlite3
import ctypes
import errno
import fcntl
import contextlib
import socket

# --- Managed media folders (RUL-folder_names_not_roles). The NAMES are config (single source of truth,
# seeded into photos-00-config.json); the ROLES, their dedup-retention order, which role is
# the inbox / read-only by-dest / strays, and photo-vs-video band membership are pipeline
# logic and stay in code here. Reference folders by role, never by literal name. ---
FOLDER_ROLES = ["sources", "strays", "missing_metadata", "redundant_jpgs",
                "videos_by_date", "photos_by_date", "photos_by_dest"]
DEFAULT_FOLDERS = {
    "sources": "0-sources",
    "strays": "1-strays",
    "missing_metadata": "2-missing-metadata",
    "redundant_jpgs": "3-redundant-jpgs",
    "videos_by_date": "4-videos-by-date",
    "photos_by_date": "5-photos-by-date",
    "photos_by_dest": "6-photos-by-dest",
}
# Dedup retention priority — highest-retained first (lower index wins a duplicate tie).
# `strays` is absent: non-media is never content-deduplicated.
FOLDER_DEDUP_PRIORITY = ["photos_by_dest", "photos_by_date", "videos_by_date",
                         "redundant_jpgs", "missing_metadata", "sources"]
# Roles prep scans/organizes: everything except `strays` (which prep writes but never scans).
_MANAGED_ROLES = ["sources", "missing_metadata", "redundant_jpgs",
                  "videos_by_date", "photos_by_date", "photos_by_dest"]

# --- Media classification by extension (RUL-config_lists_extensions). The extension LISTS are config (single
# source of truth, seeded into photos-00-config.json, frozen per workspace, fingerprinted for
# staleness); the CLASS VOCABULARY (image/raw/video) is pipeline logic and stays in code, with `other`
# as the residual (anything not listed). Extensions are canonical: lowercase, no leading dot. ---
MEDIA_CLASSES = ("image", "raw", "video")   # config-listed classes; "other" is the residual
DEFAULT_MEDIA_EXTENSIONS = {
    "image": ["jpg", "jpeg", "png", "heic", "tiff"],
    "raw":   ["cr2", "cr3", "nef", "arw", "dng"],
    "video": ["mp4", "mov", "avi", "mkv"],
}

CONFIG = {
    "folders": dict(DEFAULT_FOLDERS),
    "media_extensions": {k: list(v) for k, v in DEFAULT_MEDIA_EXTENSIONS.items()},
    "zfs": {
        "enabled": False,                # opt-in; the dataset is auto-detected from the workspace
        "snapshots_required": False,     # if true, failure to snapshot aborts execution
        "snapshot_prefix": "photos-cartographer-",   # snapshot name: <dataset>@<prefix><label>-<plan_id> (label = phase)
        "datasets": {
            "workspace": "auto",         # "auto" = detect from the workspace path; or an explicit dataset
            "library": "auto"            # "auto" = detect from library_root; consumed by merge's pre-mutation library snapshot
        }
    },
    "gpx_root": "/srv/pictures/gpslogs/gpx",
    # Every setting below bounds ONE thing: none is read for a second purpose, so each can be retuned
    # without moving another.
    # A track point this close in time to a photo is the photo's place.
    "gpx_direct_match_max_seconds": 60.0,
    # The interpolation gap is intentionally generous: at a narrow destination (museum/castle/park)
    # the photographer is stationary or slow and GPS goes sparse/absent (indoors, tree cover,
    # battery-save), so bracketing track points can be far apart in TIME yet close in SPACE. The
    # distance + speed caps below are the real safety net (a long gap only interpolates if you moved
    # <1 km net), so the time gap can be large without placing a photo somewhere it wasn't.
    "gpx_interpolation_max_gap_seconds": 1800.0,
    "gpx_interpolation_max_distance_meters": 1000.0,
    "gpx_interpolation_max_speed_kmh": 150.0,
    # Two tracks that cover a photo's time and put it farther apart than this are two devices in two
    # places: nothing says which carried the camera, so the photo is not placed.
    "gpx_tracks_agree_max_distance_meters": 1000.0,
    # Folders directly under gpx_root, best device first: a track ranks as the folder it is filed in, a track
    # in none of them below all of them. Where tracks of different rank cover a photo's time the highest places
    # it and anchors the clock; tracks of one rank that disagree place nothing. Empty: every track ranks alike.
    "gpx_track_precedence": [],
    # Position-based thresholds for the calibration time-anchor inference (BLD-anchor_matching):
    # how close a native-GPS frame must be to a GPX point/segment to anchor its real time, and how
    # far supporting anchors' offsets may spread before they conflict. Consumed by geotag.
    # 50m (not a tighter value) tolerates the poorer GPS agreement typical at destinations — old-town
    # canyons, forested parks, castle courtyards — so clock-offset inference still finds enough anchors.
    "gpx_anchor_max_point_distance_meters": 50.0,
    "gpx_anchor_max_segment_distance_meters": 50.0,
    # How far from a photo's own position the tracks may place it, at the time its camera's agreed offset gives it,
    # before that position counts as contradicted and is offered for review (BLD-contradicted_position).
    "gpx_own_position_contradicted_distance_meters": 50.0,
    "gpx_anchor_offset_spread_max_seconds": 120.0,
    # The longest gap between two track points whose segment may anchor a frame lying beside it.
    "gpx_anchor_max_segment_gap_seconds": 1800.0,
    # A track that leaves a frame's place and is back within this long passed it once, not twice.
    "gpx_anchor_same_pass_max_seconds": 120.0,
    # A track that stayed by a frame's place longer than this cannot say when in the stay the frame was
    # taken: the offset it gives is imprecise, never applied without being accepted, and drift-checked.
    # "By the place" is within this distance of the track's closest approach to the frame.
    "gpx_anchor_stay_max_seconds": 120.0,
    "gpx_anchor_stay_distance_meters": 10.0,
    # An accepted or kept offset still stands while the offset now proposed from the camera's own GPS is
    # within this of it; farther, the proposal is another one and asks again.
    "gpx_anchor_decision_tolerance_seconds": 120.0,
    # The largest camera-clock error the time-anchor inference will entertain: a GPX point/segment can
    # only anchor a frame if its timestamp is within this window of the frame's naive time (treated as
    # UTC). Bounds the offset by construction, so a track that merely passes through the SAME PLACE on a
    # DIFFERENT TRIP (e.g. the same spot years ago) can no longer win on distance and yield an absurd
    # multi-year "correction". 2 days comfortably covers any timezone the camera might be set to (±14 h)
    # plus drift, while you essentially never revisit a destination within 2 days — so the bound is safe.
    # A genuinely huge clock error (battery reset) falls outside this and is left for a manual offset.
    "gpx_anchor_max_clock_error_seconds": 172800.0,
    # How far past either end of the GPX track a photo's resolved time may be placed by velocity
    # extrapolation before it is left unplaced (BLD-track_placement). 300s covers a few
    # edge-of-visit frames (before the first fix / after the last); kept modest because extrapolation
    # has no second bracket and projects the endpoint velocity (risky if the track ended on a drive-away).
    "gpx_extrapolation_max_seconds": 300.0,
    # Extrapolation follows the track's heading over its last stretch of this length (not its last two
    # points, whose jitter a long projection magnifies), and only while the projection stays within the
    # distance below and the track was moving no faster than the speed below; otherwise the photo is
    # placed at the track's end itself.
    "gpx_extrapolation_heading_seconds": 60.0,
    "gpx_extrapolation_max_distance_meters": 1000.0,
    "gpx_extrapolation_max_speed_kmh": 150.0,
    # One camera's clock offsets found from its own GPS on one day in two destinations, farther apart than
    # this, are one clock read two ways: neither takes effect until the user says which.
    "clock_offset_same_day_max_difference_seconds": 120.0,
    # The drift check shows, and is offered only where there is, track within this long of the photos it
    # checks: a correction is scrubbed along that track, so it reaches no farther than this.
    "drift_check_track_window_seconds": 172800.0,
    "camera_time_and_timezone_policy": {
        "default_folder_timezone": "",
        "device_groups": {
            "phones": [],
            "fixed_clock_cameras": []
        },
        # Fixed-clock camera groups that are several bodies — two of one model writing no serial
        # (BLD-several_bodies_groups). An offset its GPS gives never applies itself, and its photos that
        # disagree with it are never read as wrong positions. Empty: every group is one camera.
        "several_bodies_groups": [],
        "single_anchor_auto_apply": False,
        "multi_anchor_auto_apply": True
    },
    "filename_timestamp_format": "%Y-%m-%d--%H-%M-%S",
    # Format-distribution subfolder names that mark the later development/processing phase
    # (RUL-development_after_merge). Their presence anywhere under 6-photos-by-dest hard-stops
    # geotag (development must not start before time/GPS are fixed). Consumed by geotag.
    "destination_distribution_subfolders": ["jpg", "tif"],
    # Library-merge settings (BLD-config_keys). Seeded by prep and
    # CONSUMED by the merge phase, which does the deep
    # validation — library_root must be an existing directory that is neither the workspace nor
    # inside it (BLD-library_root_validated). Prep only type-validates.
    "merge": {
        "library_root": "/srv/pictures/5-finished",           # permanent library dir
        # Room asked of a library on another filesystem beyond the photos' own size, in percent of it
        # (BLD-library_space): a filesystem near full slows and fragments, and digiKam writes beside them.
        "library_space_margin_percent": 5
    }
}

# The built-in defaults — a frozen snapshot of the CONFIG template above, immune to the runtime
# mutation of `CONFIG` (load_or_seed_config replaces CONFIG with the workspace's authoritative file;
# tests mutate it too). This is the in-built fallback `default_config()` seeds a NEW workspace from when
# no external defaults file is present. The rich inline comments above stay the documentation of every
# tunable; `tools/build-pyz` emits an editable JSON copy of these defaults beside the shipped executable.
DEFAULT_CONFIG = copy.deepcopy(CONFIG)


def _default_config_paths():
    """Candidate external default-config files, highest precedence first: an explicit
    $PHOTOS_CARTOGRAPHER_CONFIG path, then a `photos-config-defaults.json` sibling of the running
    executable (so a detached deploy retunes new-workspace defaults by editing that file, never the
    zip). Yields paths to try; missing ones are skipped by the caller."""
    env = os.environ.get("PHOTOS_CARTOGRAPHER_CONFIG")
    if env:
        yield env
    argv0 = sys.argv[0] if sys.argv else ""
    if argv0:
        yield os.path.join(os.path.dirname(os.path.abspath(argv0)), "photos-config-defaults.json")


def default_config() -> dict:
    """The seed defaults for a NEW workspace's photos-00-config.json: the first present external file
    from `_default_config_paths()` (validated before use — a bad one is a hard error, never silently
    ignored), else the built-in DEFAULT_CONFIG. The external file fully replaces the built-in (it is a
    complete config, as emitted by `tools/build-pyz`)."""
    for src in _default_config_paths():
        if src and os.path.isfile(src):
            with open(src) as f:
                data = json.load(f)
            missing = missing_config_settings(data)
            if missing:      # it would seed a configuration every phase then refuses
                raise ValueError(f"Seed defaults {src} are missing setting(s): "
                                 + ", ".join(k for k, _ in missing))
            unknown = unknown_config_settings(data)
            if unknown:
                raise ValueError(f"Seed defaults {src} hold setting(s) cartographer does not know: "
                                 + ", ".join(unknown))
            validate_config(data)
            return data
    return copy.deepcopy(DEFAULT_CONFIG)


# Names a zone database keeps that are no place's zone: `localtime` is the machine's own, the others its
# defaults — a decision resting on one would change with the host the run happens on.
_HOST_ZONE_NAMES = ("localtime", "posixrules", "Factory")


def valid_iana_timezone(tz) -> bool:
    """True iff `tz` names a real IANA timezone — one that resolves, and is a place's, not the host's."""
    import zoneinfo
    if not isinstance(tz, str) or not tz or tz in _HOST_ZONE_NAMES:
        return False
    try:
        zoneinfo.ZoneInfo(tz)
        return True
    except (zoneinfo.ZoneInfoNotFoundError, ValueError, OSError):
        return False


def _zone_database_file(name):
    """The text of one of the zone database's tables (`zone.tab`, `iso3166.tab`), from where this Python
    reads its zones — the system's database, else the `tzdata` package — or None where neither has it."""
    import zoneinfo
    for root in zoneinfo.TZPATH:
        try:
            with open(os.path.join(root, name), encoding="utf-8") as f:
                return f.read()
        except OSError:
            continue
    try:
        from importlib import resources
        return (resources.files("tzdata") / "zoneinfo" / name).read_text(encoding="utf-8")
    except Exception:
        return None


# The table of countries (BLD-country_table): the host's zone database's own, else the copy the user let prep
# download for the workspace (BLD-zone_table_download), else the copy carried inside the package.
ZONE_TABLE_ARTIFACT = "photos-02-zone-table.json"
ZONE_TABLE_URL = "https://data.iana.org/time-zones/tzdata-latest.tar.gz"
ZONE_TABLE_TIMEOUT_S = 20
ZONE_TABLE_MAX_BYTES = 8 * 1024 * 1024
# The request names the tool and nothing else: no workspace, host or user (RUL-zone_table_request_bare).
ZONE_TABLE_USER_AGENT = "photos-cartographer"
_ZONE_TAB_ROW = re.compile(r"[A-Z]{2}\t[+-]\d{4}(?:\d{2})?[+-]\d{5}(?:\d{2})?\t[A-Za-z0-9_+-]+(?:/[A-Za-z0-9_+-]+)*"
                           r"(?:\t[^\t]*)?")
_ISO3166_ROW = re.compile(r"[A-Z]{2}\t[^\t]*\S[^\t]*")
_ZONE_TABLES = {}                       # sha256 of the texts -> the table parsed from them


def zone_table_path(ws: str) -> str:
    """The workspace's record of the question of the table of countries, and of a copy downloaded (BLD-zone_table_question)."""
    return os.path.join(ws, CONTROL_DIR, ZONE_TABLE_ARTIFACT)


def host_has_zone_table() -> bool:
    """Whether the host's zone database, as this Python reads it, has its table of countries (`zone.tab`)."""
    return _zone_database_file("zone.tab") is not None


def bundled_zone_table() -> dict:
    """The copy of `zone.tab` and `iso3166.tab` carried inside the package, with the tzdata release it is from."""
    from importlib import resources
    root = resources.files("cartographer").joinpath("zone_table")
    return {"zone_tab": root.joinpath("zone.tab").read_text(encoding="utf-8"),
            "iso3166_tab": root.joinpath("iso3166.tab").read_text(encoding="utf-8"),
            "tzdata_version": root.joinpath("version").read_text(encoding="utf-8").strip()}


def check_zone_table_text(zone_tab, iso3166_tab) -> None:
    """Raise ValueError unless both texts are well-formed tables of the zone database: every line a comment or a row
    of its form, and at least one row each (RUL-zone_table_checked)."""
    for name, text, row in (("zone.tab", zone_tab, _ZONE_TAB_ROW), ("iso3166.tab", iso3166_tab, _ISO3166_ROW)):
        if not isinstance(text, str):
            raise ValueError(f"{name} is missing")
        rows = 0
        for n, line in enumerate(text.splitlines(), 1):
            if not line.strip() or line.startswith("#"):
                continue
            if not row.fullmatch(line):
                raise ValueError(f"{name} line {n} is not a row of the table: {line[:60]!r}")
            rows += 1
        if not rows:
            raise ValueError(f"{name} holds no row")


def _https_only_opener():
    """An opener of the standard library that follows a redirect only to another `https` address, refusing any other
    (BLD-zone_table_download): the download stays over HTTPS wherever the server sends it."""
    import urllib.error
    import urllib.parse
    import urllib.request

    class HttpsOnlyRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            if urllib.parse.urlsplit(newurl).scheme.lower() != "https":
                raise urllib.error.HTTPError(newurl, code, f"redirected to {newurl}, which is not HTTPS; refused",
                                             headers, fp)
            return super().redirect_request(req, fp, code, msg, headers, newurl)
    return urllib.request.build_opener(HttpsOnlyRedirect)


def _download_zone_archive(url, timeout) -> bytes:
    """The bytes at `url`, at most ZONE_TABLE_MAX_BYTES of them — the one network access of the tool, over HTTPS
    only, a redirect elsewhere refused. The seam the tests replace: no test reaches the network."""
    import urllib.parse
    import urllib.request
    if urllib.parse.urlsplit(url).scheme.lower() != "https":
        raise ValueError(f"{url} is not an HTTPS address; refused")
    req = urllib.request.Request(url, headers={"User-Agent": ZONE_TABLE_USER_AGENT})
    with _https_only_opener().open(req, timeout=timeout) as r:
        data = r.read(ZONE_TABLE_MAX_BYTES + 1)
    if len(data) > ZONE_TABLE_MAX_BYTES:
        raise ValueError(f"the archive is larger than {ZONE_TABLE_MAX_BYTES} bytes")
    return data


def fetch_zone_table(url=ZONE_TABLE_URL) -> dict:
    """Download the zone database's latest release and take `zone.tab`, `iso3166.tab` and `version` out of it in
    memory — nothing of the archive is written to disk — checked strictly (BLD-zone_table_download). Raises on any
    failure: unreachable, too slow, not an archive, a table missing or malformed."""
    import io
    import tarfile
    data = _download_zone_archive(url, ZONE_TABLE_TIMEOUT_S)
    try:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
            def member(name, required=True):
                try:
                    m = tf.getmember(name)
                except KeyError:
                    if required:
                        raise ValueError(f"the archive holds no {name}")
                    return None
                if not m.isfile():
                    raise ValueError(f"{name} in the archive is not a file")
                return tf.extractfile(m).read().decode("utf-8")
            zone_tab, iso3166_tab, version = member("zone.tab"), member("iso3166.tab"), member("version", False)
    except (tarfile.TarError, EOFError, OSError, UnicodeDecodeError) as e:
        raise ValueError(f"not a readable archive of the zone database ({e})")
    check_zone_table_text(zone_tab, iso3166_tab)
    version = (version or "").strip()
    return {"source_url": url, "tzdata_version": version if re.fullmatch(r"\d{4}[a-z]+", version) else None,
            "zone_tab": zone_tab, "iso3166_tab": iso3166_tab}


def read_zone_table_record(ws) -> dict:
    """The workspace's answer to the question of the table and the copy it downloaded, or None where none is
    recorded. One that is there and cannot be read as one raises ValueError naming it: it is never taken for no answer
    (RUL-unreadable_zone_table_record_stops)."""
    if not ws:
        return None
    p = zone_table_path(ws)
    if not os.path.lexists(p):
        return None
    try:
        with open(p, encoding="utf-8") as f:
            rec = json.load(f)
        if not isinstance(rec, dict) or rec.get("download") not in ("accepted", "declined"):
            raise ValueError("it holds no answer, accepted or declined")
        if "copy" in rec:
            # a copy downloaded and no longer a well-formed table is not passed over for the carried one in silence
            if not isinstance(rec["copy"], dict):
                raise ValueError("the copy it holds is no table")
            check_zone_table_text(rec["copy"].get("zone_tab"), rec["copy"].get("iso3166_tab"))
    except (OSError, ValueError) as e:
        raise ValueError(f"{ZONE_TABLE_ARTIFACT} cannot be read ({e}); the answer to whether to download the table "
                         "of countries, and the copy downloaded, would be taken for none. Restore it, or move it out "
                         f"of {CONTROL_DIR}/ to be asked again.")
    return rec


def zone_table_record_error(ws):
    """Why the workspace's record of the table of countries cannot be read, naming it — None where it can, where there
    is none, or where the host has its own table and so it is not read (RUL-unreadable_zone_table_record_stops,
    BLD-zone_table_question)."""
    if host_has_zone_table():
        return None
    try:
        read_zone_table_record(ws)
    except ValueError as e:
        return str(e)
    return None


def _workspace_zone_copy(ws):
    """The copy downloaded for the workspace, or None — well-formed, or its record cannot be read
    (read_zone_table_record)."""
    return (read_zone_table_record(ws) or {}).get("copy")


def _parse_country_table(zone_tab, iso3166_tab) -> dict:
    """{ISO 3166 code: {"name", "zones"}} from the two texts; a zone the host's zone database does not know is no
    country's (RUL-zone_table_zone_known)."""
    zones, names = {}, {}
    for line in (zone_tab or "").splitlines():
        cols = line.split("\t")
        if line.startswith("#") or len(cols) < 3:
            continue
        if valid_iana_timezone(cols[2]):
            zones.setdefault(cols[0], set()).add(cols[2])
    for line in (iso3166_tab or "").splitlines():
        cols = line.split("\t")
        if not line.startswith("#") and len(cols) >= 2:
            names[cols[0]] = cols[1].strip()
    return {c: {"name": names.get(c, c), "zones": sorted(z)} for c, z in sorted(zones.items())}


def zone_table(ws=None) -> dict:
    """The table of countries a run reads (BLD-country_table): {"source": "host" | "web" | "bundled", "sha256": of the
    table as read, "countries": {ISO 3166 code: {"name": English name, "zones": [its timezones, sorted]}}} — every
    country a timezone belongs to, and so every country of more than one. The host's own table where its zone
    database has one; else the copy downloaded for the workspace `ws`; else the copy carried in the package."""
    zone_tab = _zone_database_file("zone.tab")
    if zone_tab is not None:
        source, iso3166_tab = "host", _zone_database_file("iso3166.tab")
    else:
        copy = _workspace_zone_copy(ws)
        source, copy = ("web", copy) if copy else ("bundled", bundled_zone_table())
        zone_tab, iso3166_tab = copy["zone_tab"], copy["iso3166_tab"]
    key = sha256_text(json.dumps([zone_tab, iso3166_tab]))
    if key not in _ZONE_TABLES:
        countries = _parse_country_table(zone_tab, iso3166_tab)
        _ZONE_TABLES[key] = (countries, sha256_text(json.dumps(countries, sort_keys=True)))
    countries, sha = _ZONE_TABLES[key]
    return {"source": source, "sha256": sha, "countries": countries}


def country_table(ws=None) -> dict:
    """{ISO 3166 code: {"name", "zones"}}: the countries of `zone_table(ws)`."""
    return zone_table(ws)["countries"]


def zone_table_question_pending(ws) -> bool:
    """Whether the question of downloading the table of countries is still to be asked of this workspace: the host has
    no table of its own and no answer is recorded (RUL-zone_table_asked_once). A record there that cannot be read is
    not none: the run that reads it stops on it (RUL-unreadable_zone_table_record_stops), nothing asked."""
    if host_has_zone_table():
        return False
    try:
        return read_zone_table_record(ws) is None
    except ValueError:
        return False


def add_zone_table_argument(parser) -> None:
    """`--download-zone-table yes|no` on `prep plan` (BLD-zone_table_question): the answer to the question of
    downloading the table of countries, where the host's zone database has none."""
    parser.add_argument("--download-zone-table", dest="download_zone_table", choices=("yes", "no"),
                        help="where this host's zone database has no table of countries (zone.tab): yes downloads "
                             "the current one from IANA once, into the workspace; no uses the copy carried inside "
                             "photos-cartographer, which may be stale")


def zone_table_question(bundled_version) -> str:
    """The question put to the user before any download (RUL-zone_table_refusal_told)."""
    return ("This host's zone database has no table of countries (zone.tab), which geotag needs to offer a "
            f"country's timezones. Download the current one from IANA ({ZONE_TABLE_URL}) once, now, and keep it in "
            "this workspace? If you refuse, the copy carried inside photos-cartographer (tzdata "
            f"{bundled_version}) is used — it may be stale.")


def settle_zone_table(ws, answer, reporter) -> None:
    """Act on the answer to the question of the table of countries, on a `prep plan` (BLD-zone_table_question):
    `answer` is "yes", "no" or None — not answered. Where the host has its own table nothing is asked or recorded.
    "no" records the refusal; "yes" downloads the table once, now, and records it — or, where the download fails,
    records the answer and warns, the carried copy (or a copy downloaded earlier) staying in use. Unanswered with
    nothing recorded says how to answer: prep is never stopped by the question (RUL-zone_table_never_stops_prep). A
    record holding `"download": "accepted"` alone — written by hand — is acted on as "yes". The decision editor calls
    this with its answer as `prep plan` does (BLD-editor_answers_zone_table)."""
    version = bundled_zone_table()["tzdata_version"]
    if host_has_zone_table():
        if answer is not None:
            reporter.log("This host's zone database has its own table of countries: nothing to download.")
        return
    prior = read_zone_table_record(ws)
    if answer is None and prior is not None and prior.get("download") == "accepted" \
            and "copy" not in prior and "failure" not in prior:
        # a permission written into the record by hand (BLD-zone_table_answered_by_hand): the table is downloaded now,
        # as for one given to this run
        answer = "yes"
    if answer is None:
        if prior is None:
            reporter.warn(f"Note: this host's zone database has no table of countries (zone.tab); geotag uses the "
                          f"copy carried inside photos-cartographer (tzdata {version}), which may be stale. To "
                          f"download the current one from IANA once, into this workspace, run `prep plan "
                          f"--download-zone-table yes` — or `--download-zone-table no` to keep the carried copy.")
        return
    record = {"artifact_name": ZONE_TABLE_ARTIFACT, "schema_version": 1,
              "download": "accepted" if answer == "yes" else "declined"}
    if answer == "no":
        write_versioned_json(zone_table_path(ws), record)
        reporter.log(f"The table of countries will be the copy carried inside photos-cartographer (tzdata {version}), "
                     f"which may be stale; the answer is kept in {ZONE_TABLE_ARTIFACT}.")
        return
    try:
        record["copy"] = dict(fetch_zone_table(), fetched_at=datetime.now(timezone.utc).isoformat())
    except Exception as e:
        kept = _workspace_zone_copy(ws)
        reporter.warn(f"Warning: the table of countries could not be downloaded ({e}); "
                      + ("the copy downloaded earlier stays in use." if kept else
                         f"the copy carried inside photos-cartographer (tzdata {version}), which may be stale, is "
                         "used instead."))
        if kept:
            return                                  # nothing else changes: the earlier copy and its record stand
        record["failure"] = str(e)
        write_versioned_json(zone_table_path(ws), record)
        return
    write_versioned_json(zone_table_path(ws), record)
    reporter.log(f"Downloaded the table of countries from IANA (tzdata {record['copy']['tzdata_version'] or '?'}); "
                 f"kept in {ZONE_TABLE_ARTIFACT}.")


def selected_gpx_root() -> str:
    root = CONFIG.get("gpx_root") or ""
    return os.path.realpath(os.path.abspath(root)) if root else ""

# Track formats (BLD-track_file): a file in one of these is a track, never media. Geotag reads only GPX.
TRACK_EXTENSIONS = (".gpx", ".kml", ".kmz", ".fit", ".tcx", ".nmea", ".igc")

def is_track_file(name: str) -> bool:
    """A track file in any format, by name (RUL-track_files_block_prep): anywhere prep inventories, one is a
    blocker, never media."""
    return name.lower().endswith(TRACK_EXTENSIONS)

def is_gpx_file(name: str) -> bool:
    """A GPX track file, by name — the one track format geotag reads under gpx_root."""
    return name.lower().endswith(".gpx")

# Media classification by extension (RUL-config_lists_extensions). The ext->class map is DERIVED from the active
# CONFIG's `media_extensions` lists, rebuilt by _refresh_media_class_map() at import and whenever
# load_or_seed_config swaps in a workspace's authoritative config. `other` is the residual.
def _media_extensions(cfg=None):
    return (cfg or CONFIG).get("media_extensions") or DEFAULT_MEDIA_EXTENSIONS

def _build_media_class_map(cfg=None) -> dict:
    m = {}
    ext_cfg = _media_extensions(cfg)
    for cls in MEDIA_CLASSES:
        for ext in ext_cfg.get(cls, ()):
            m[str(ext).lower().lstrip('.')] = cls
    return m

_MEDIA_CLASS_BY_EXT = _build_media_class_map(CONFIG)

def _refresh_media_class_map():
    """Rebuild the ext->class cache from the active CONFIG. Call after CONFIG is replaced/edited."""
    global _MEDIA_CLASS_BY_EXT
    _MEDIA_CLASS_BY_EXT = _build_media_class_map(CONFIG)

def media_class_for_ext(ext: str, cfg=None) -> str:
    """Classify a file by extension into image/raw/video/other (case-insensitive, leading dot
    optional). The extension lists are config (RUL-config_lists_extensions); `other` is the residual. Pass `cfg`
    to classify against a specific config rather than the active global CONFIG."""
    m = _build_media_class_map(cfg) if cfg is not None else _MEDIA_CLASS_BY_EXT
    return m.get((ext or "").lower().lstrip('.'), "other")

def exiftool_mime_type(path: str):
    """exiftool's reported MIMEType for one file (e.g. 'image/x-fujifilm-raf', 'video/mp4'), or None if
    exiftool is absent/fails or reports nothing. Used by prep's stray-media detection (BLD-stray_media_probe) to
    flag a dump extension that exiftool sees as image/video but the workspace's media_extensions config
    doesn't list. This is the single mockable seam for that probe."""
    import subprocess
    try:
        r = subprocess.run(["exiftool", "-s3", "-MIMEType", path],
                           capture_output=True, text=True, stdin=subprocess.DEVNULL)
    except Exception:
        return None
    if r.returncode != 0:
        return None
    return (r.stdout or "").strip() or None


# The intermediate of a write to a media file: `<media>_exiftool_tmp`, the new file geotag has exiftool write
# beside the photo and then renames over it (BLD-metadata_safe_write). A hard kill (SIGKILL/OOM/power loss) can
# orphan one in a managed folder; prep recognizes and quarantines these (the live original is always intact —
# the rename is atomic). Geotag's writer clears one beside a photo only where its own journal shows its write to that
# photo begun and never confirmed (BLD-own_leftover_cleared); any other stops geotag, left where it is. `<media>_original` is NOT one: no write of the pipeline leaves it, so that name is the backup
# exiftool keeps of a USER's own edit — the camera's original — and is treated as any file of no media class
# (RUL-user_backup_is_a_stray).
_EXIFTOOL_ARTIFACT_SUFFIXES = ("_exiftool_tmp",)

def exiftool_artifact_base(name: str) -> str:
    """If `name` is an exiftool write's intermediate OF A MEDIA FILE, return the underlying media
    filename; otherwise None. The media-extension check on the stripped name keeps unrelated files
    from matching — only `<media-ext>_exiftool_tmp` qualifies."""
    for suffix in _EXIFTOOL_ARTIFACT_SUFFIXES:
        if name.endswith(suffix):
            base = name[: -len(suffix)]
            if base and media_class_for_ext(os.path.splitext(base)[1]) != "other":
                return base
    return None


def _folders(cfg=None):
    return ((cfg or CONFIG).get("folders") or DEFAULT_FOLDERS)

def folder_name(role, cfg=None) -> str:
    """The configured folder name for a role (e.g. 'photos_by_dest' -> '6-photos-by-dest')."""
    return _folders(cfg)[role]

def folder_role(name, cfg=None):
    """Reverse lookup: a folder name (or a path's top component) -> its role, or None."""
    for r, n in _folders(cfg).items():
        if n == name:
            return r
    return None

def managed_folder_names(cfg=None) -> list:
    """The managed folders prep scans/organizes (every role except `strays`), in order."""
    return [folder_name(r, cfg) for r in _MANAGED_ROLES]

def missing_managed_folders(ws: str, cfg=None) -> list:
    """The managed 0-6 folders (all of FOLDER_ROLES, including `1-strays`) that are absent or not a
    directory — replaced by a file, a broken symlink, etc. — in an ACTIVATED workspace, i.e. the
    workspace root is non-conforming. Returns their names, in canonical 0-6 order.

    A non-empty result is a hard stop for every phase: the structure was almost certainly damaged
    inadvertently (a deleted folder may have taken irreplaceable media with it), so a script must
    refuse rather than silently recreate the folders and mask the loss. The caller gates this on the
    workspace being activated (the guard sentinel present) — prep's first-run init, which legitimately
    creates the 0-6, is exempt."""
    return [folder_name(r, cfg) for r in FOLDER_ROLES
            if not os.path.isdir(os.path.join(ws, folder_name(r, cfg)))]

def top_level_links(ws: str) -> list:
    """Every symbolic link at the workspace's top level, hidden or not, dangling or not
    (RUL-top_level_only_managed, RUL-link_never_followed): each blocks, and none is followed. Sorted names."""
    return sorted(n for n in os.listdir(ws) if os.path.islink(os.path.join(ws, n)))

def misplaced_top_level_entries(ws: str, cfg=None) -> list:
    """The entries at an initialized workspace's top level that do not belong there (RUL-top_level_only_managed):
    anything but a managed folder or a hidden entry — a file, a folder, a named pipe or any other
    kind. Links are reported by `top_level_links`, and a managed folder's name held by something that
    is not a folder by `missing_managed_folders`, so neither is listed here. Every phase blocks on
    the same list. Sorted names."""
    managed = {folder_name(r, cfg) for r in FOLDER_ROLES}
    return sorted(n for n in os.listdir(ws)
                  if not n.startswith('.') and n not in managed and not os.path.islink(os.path.join(ws, n)))

def dedup_priority(path, cfg=None) -> int:
    """Dedup retention priority of `path` by its top folder component (lower = retained)."""
    role = folder_role(path.split('/', 1)[0], cfg)
    return FOLDER_DEDUP_PRIORITY.index(role) if role in FOLDER_DEDUP_PRIORITY else len(FOLDER_DEDUP_PRIORITY)

# Camera-identity fields that compose the camera_group_key (order matters: it defines
# the key string). The handoff surfaces the same fields as a group's contributing identity.
CAMERA_IDENTITY_FIELDS = [
    "BodySerialNumber", "CameraSerialNumber", "InternalSerialNumber",
    "SerialNumber", "Make", "Model", "OwnerName",
]

# --- Workspace control directory layout (BLD-control_directory_contents) ----
# Every pipeline control/artifact file lives under CONTROL_DIR; the media scan
# skips it wholesale. These helpers are the single source of truth for the names
# and locations so the writers and the scanner can never disagree.
CONTROL_DIR = ".photos-ingest"
QUARANTINE_DIR = ".photos-ingest-quarantine"

def control_dir(ws: str) -> str:
    return os.path.join(ws, CONTROL_DIR)

def guard_path(ws: str) -> str:
    return os.path.join(ws, CONTROL_DIR, "photos-00-workspace-guard")

def sealed_marker_path(ws: str) -> str:
    """The terminal/seal marker a successful merge writes (BLD-seal_marker).
    Its presence seals the workspace: every phase hard-stops and mutates nothing. Prep only
    READS it; the merge phase (photos-3-merge) writes it on a successful merge."""
    return os.path.join(ws, CONTROL_DIR, "photos-00-sealed.json")

def is_sealed(ws: str) -> bool:
    return os.path.exists(sealed_marker_path(ws))

def likely_new_dump(ws: str) -> bool:
    """Whether anything sits where a dump would land (RUL-sealed_new_dump_warned): an entry at the
    workspace's top level, file or folder, other than its managed folders and hidden entries, or
    anything at all in the inbox. Every command refusing a sealed workspace asks this, so each points
    out a dump dropped there the same way, and none moves it. It asks before the workspace's
    configuration is loaded (the editor never loads it), so the folders are named by that file, read
    here (`workspace_folders`), not by CONFIG."""
    folders = workspace_folders(ws)
    managed = {folders[r] for r in FOLDER_ROLES}
    if any(not n.startswith('.') and n not in managed for n in os.listdir(ws)):
        return True
    inbox = os.path.join(ws, folders['sources'])
    return os.path.isdir(inbox) and bool(os.listdir(inbox))

def config_path(ws: str) -> str:
    # Path only; load_or_seed_config (below) seeds it on first prep run, then reads it as authoritative.
    return os.path.join(ws, CONTROL_DIR, "photos-00-config.json")

def read_workspace_config(ws: str):
    """The workspace's configuration as its file holds it, or None where the file cannot be read or is
    not a JSON object. Only reads: CONFIG is left as it is, so a caller that has not loaded the
    workspace's configuration (a seal check, the console) can still go by it, as a fresh run would."""
    try:
        with open(config_path(ws), encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        return None
    return cfg if isinstance(cfg, dict) else None

def workspace_folders(ws: str) -> dict:
    """The folder names (role -> name) the workspace's configuration file gives, read without touching
    CONFIG; the built-in names where that file cannot be read or does not name every folder."""
    folders = (read_workspace_config(ws) or {}).get("folders")
    if isinstance(folders, dict) and all(isinstance(folders.get(r), str) for r in FOLDER_ROLES):
        return folders
    return dict(DEFAULT_FOLDERS)

def db_path(ws: str) -> str:
    return os.path.join(ws, CONTROL_DIR, "photos-00-ingest.db")

def plan_memo_db_path(ws: str) -> str:
    """The plan-time decode memo (BLD-plan_memo) — a SEPARATE database from the workspace cache.

    Separate on purpose: `plan` opens `db_path` READ-ONLY, which is what makes "planning never mutates
    the cache" true by construction rather than by discipline, and that must stay true. The memo is not
    the cache: it records nothing about what prep has *done*, only the fingerprint prep *observed* for a
    file sitting at a given path, so it can be deleted at any moment with no loss beyond the decode cost
    it was saving."""
    return os.path.join(ws, CONTROL_DIR, "photos-00-plan-memo.db")

PREP_PLAN_ARTIFACT = "photos-10-prep-plan.json"

def prep_plan_path(ws: str) -> str:
    """The prep-phase plan artifact (BLD-canonical_plan_paths), written by `plan` and consumed by `dry-run`/`execute`
    from this canonical control-dir path — no flag tells the phase where to look. `photos-10-` precedes
    the `photos-11-handoff.json` it leads to. Re-planning backs up any prior plan via
    backup_existing_artifact (the shared `-NNN` suffix), so a superseded plan stays recoverable."""
    return os.path.join(ws, CONTROL_DIR, PREP_PLAN_ARTIFACT)

def handoff_path(ws: str) -> str:
    return os.path.join(ws, CONTROL_DIR, "photos-11-handoff.json")


def hidden_folder_holds_files(path: str) -> bool:
    """Whether the folder at `path` holds a file anywhere beneath it — any entry but a folder, hidden or not; a
    link counts. Prep does not read into a hidden folder, so one holding files inside a managed folder other than
    the inbox stops it (RUL-hidden_folder_among_photos_blocks); one holding only empty folders does not."""
    for root, dirs, files in os.walk(path):
        if files or any(os.path.islink(os.path.join(root, d)) for d in dirs):
            return True
    return False


def by_dest_reprep_pending(ws: str, handoff: dict):
    """An example photo whose record in the handoff no longer holds, else None: a by-dest photo/raw the
    handoff has NOT recorded, a by-date photo the handoff still lists but that is gone from disk, or a
    by-dest photo the handoff records that is gone or differs in size or modification time from its
    record (BLD-reprep_pending) — or a hidden folder in by-dest holding files, which prep blocks on. Non-None
    means the user moved, removed or changed files since the last prep, so
    the handoff is stale and a re-prep (`prep plan` then `prep execute`) is needed before geotag.
    `stat`-level only, no file read. The cheap, exact signal shared by geotag's re-prep gate and prep's
    nothing-to-do guard, so the two never disagree about whether prep still has work to do."""
    recorded = {f.get("relative_path") for f in (handoff.get("files") or [])}
    by_dest = folder_name('photos_by_dest')
    base = os.path.join(ws, by_dest)
    if os.path.isdir(base):
        for root, _dirs, files in os.walk(base):
            # A hidden folder is walked no further than prep walks it (RUL-hidden_folder_among_photos_blocks): a
            # photo inside one is never asked to be recorded, for no re-prep could. A hidden folder holding files
            # is itself the example — prep blocks on it, naming it, so re-running prep is still the way on.
            hidden = sorted(d for d in _dirs if d.startswith('.'))
            _dirs[:] = [d for d in _dirs if not d.startswith('.')]
            for d in hidden:
                p = os.path.join(root, d)
                if not os.path.islink(p) and hidden_folder_holds_files(p):
                    return os.path.relpath(p, ws)
            for f in sorted(files):
                if f.startswith('.'):
                    continue
                rel = os.path.relpath(os.path.join(root, f), ws)
                if rel not in recorded and media_class_for_ext(os.path.splitext(f)[1]) in ("image", "raw"):
                    return rel
    by_date = folder_name('photos_by_date')
    for f in (handoff.get("files") or []):
        rel = f.get("relative_path") or ""
        if f.get("media_class") not in ("image", "raw"):
            continue
        if rel.startswith(by_date + "/") and not os.path.exists(os.path.join(ws, rel)):
            return rel
        if rel.startswith(by_dest + "/"):
            try:
                st = os.stat(os.path.join(ws, rel))
            except OSError:
                return rel                  # recorded, now gone
            if (f.get("size"), f.get("mtime_ns")) != (st.st_size, st.st_mtime_ns):
                return rel                  # recorded, since changed
    return None

def prep_log_path(ws: str) -> str:
    """End-of-prep transformation log (BLD-phase_logs)."""
    return os.path.join(ws, CONTROL_DIR, "photos-15-prep-log.json")

def prune_record_path(ws: str) -> str:
    """The record of the latest quarantine prune that deleted (BLD-prune_record); an earlier one is kept under `-NNN`."""
    return os.path.join(ws, CONTROL_DIR, "photos-16-prune-record.json")

def prep_log_blocker(ws: str, handoff: dict):
    """None when prep's log is the one the handoff vouches for — its bytes hash to the sha256 the handoff's
    `depends_on.prep_log` records — else why not. A log missing, unreadable or changed, or a handoff
    recording no hash, cannot be checked, and so counts as changed: a crash between prep writing its log
    and its handoff leaves exactly that, and prep's next run rewrites both."""
    name = os.path.basename(prep_log_path(ws))
    recorded = ((handoff or {}).get("depends_on") or {}).get("prep_log") or {}
    if not recorded.get("sha256"):
        return f"the handoff records no hash of prep's log ({name}) — run `prep plan` and `prep execute` again"
    try:
        current = sha256_file(prep_log_path(ws))
    except OSError:
        return f"prep's log ({name}) is missing or unreadable — run `prep plan` and `prep execute` again"
    if current != recorded["sha256"]:
        return (f"prep's log ({name}) is not the one the handoff records — run `prep plan` and "
                "`prep execute` again")
    return None

def retaken_fingerprints(prep_log: dict):
    """`(earlier, problem)` from prep's log: for each photo whose fingerprint was taken again with a new
    value, the value before it — `{new: old}`, one step back per `fingerprint_retaken` step — or, where one
    value is said to follow from two, or two from one, the old-to-new mapping not being one to one, `({}, why)`
    (BACKLOG 11; BLD-original_values_follow_fingerprint)."""
    earlier, later = {}, {}
    for entry in ((prep_log or {}).get("photos") or {}).values():
        for st in (entry or {}).get("journey") or []:
            if not isinstance(st, dict) or st.get("action") != "fingerprint_retaken":
                continue
            old, new = st.get("from"), st.get("to")
            if not old or not new:
                continue
            if earlier.get(new, old) != old or later.get(old, new) != new:
                return {}, (f"prep's log maps fingerprint {old[:12]}… or {new[:12]}… to more than one value; "
                            "a photo's own values cannot follow it")
            earlier[new], later[old] = old, new
    return earlier, None


def entries_not_carried(earlier: dict, later: dict) -> list:
    """Fingerprints whose entry in an earlier phase's log is not carried whole into a later phase's
    copy (BLD-log_copy_checked): a later phase only adds, so the later entry keeps every field the earlier one has,
    unchanged, and its journey begins with the earlier journey, step for step."""
    out = []
    for fp, entry in sorted((earlier or {}).items()):
        copy = (later or {}).get(fp)
        journey = entry.get("journey") or []
        if not isinstance(copy, dict) or (copy.get("journey") or [])[:len(journey)] != journey \
                or any(copy.get(k) != v for k, v in entry.items() if k != "journey"):
            out.append(fp)
    return out

def prep_db_snapshot_path(ws: str) -> str:
    """End-of-prep DB backup snapshot (BLD-database_images)."""
    return os.path.join(ws, CONTROL_DIR, "photos-15-prep-ingest.db")

def workspace_id(ws: str):
    """The workspace's own identity: the id of the prep run that initialized it, which prep records in
    the guard (BLD-archive_manifest) and nothing changes after — unlike the folder's name. None if unreadable."""
    try:
        with open(guard_path(ws)) as f:
            return (json.load(f) or {}).get("initialized_by_run")
    except (OSError, ValueError, AttributeError):
        return None


def _not_archived(name: str) -> bool:
    """A control-directory file the archival package does not carry: transient (a lock, a temp file,
    SQLite's rollback journal), the plan memo (scratch), or an archive itself."""
    return (name.endswith(".lock") or name.startswith(".tmp-") or name.endswith(".tmp") or name.endswith("-journal")
            or name == os.path.basename(plan_memo_db_path(""))
            or _ARCHIVE_NAME_RE.search(name) is not None)


# An archive, an earlier one set aside under its -NNN (BLD-geotag_records_versioned), or merge's, named for the minute
# it was made (BLD-merge_archive_name): never archived again.
_ARCHIVE_NAME_RE = re.compile(r"-archive(-\d{3,}|-\d{4}-\d{2}-\d{2}-\d{2}-\d{2})?\.tar\.gz$")


def control_archive_members(ws: str, exclude=()) -> list:
    """The control directory's files the archival package carries (BLD-archive_manifest), as workspace-relative
    paths in sorted order: every file but the transient ones and those in `exclude` — and none of the tracks'
    folder where `gpx_root` lies inside the control directory: the package keeps the track points the decisions
    rest on, in the database, never every point of every track (RUL-unused_points_not_kept). With `gpx_root` the
    control directory itself, its track files alone are left out."""
    root = os.path.join(ws, CONTROL_DIR)
    real_root = os.path.realpath(root)
    tracks = os.path.realpath(os.path.join(ws, CONFIG["gpx_root"])) if CONFIG.get("gpx_root") else None
    if tracks and tracks != real_root and not tracks.startswith(real_root + os.sep):
        tracks = None
    out = []
    for dp, dns, fns in os.walk(root):
        if tracks and tracks != real_root:
            dns[:] = [d for d in dns if os.path.realpath(os.path.join(dp, d)) != tracks]
        dns.sort()
        for fn in fns:
            if _not_archived(fn) or fn in exclude:
                continue
            if tracks == real_root and os.path.realpath(dp) == real_root and is_track_file(fn):
                continue
            out.append(os.path.relpath(os.path.join(dp, fn), ws))
    return sorted(out)


def write_control_archive(ws: str, archive_path: str, members) -> None:
    """Write the archival package (BLD-archive_manifest): a gzipped tar of `members` (workspace-relative paths), in
    the given order, to a temp name in the control directory, then an atomic rename."""
    import tarfile
    import uuid
    tmp = os.path.join(os.path.dirname(archive_path), f".tmp-archive-{uuid.uuid4().hex[:8]}.tar.gz")
    try:
        with tarfile.open(tmp, "w:gz") as tar:
            for rel in members:
                tar.add(os.path.join(ws, rel), arcname=rel, recursive=False)
        replace_durably(tmp, archive_path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def write_db_snapshot(conn, dest_path: str) -> None:
    """Capture a transactionally-consistent point-in-time image of `conn`'s database to `dest_path`
    (BLD-database_images): VACUUM INTO a temp name, VERIFY it, then atomic rename — so an
    interrupted capture leaves either the prior snapshot or the complete new one, never a corrupt/torn
    file. Shared by prep (photos-15-prep-ingest.db) and geotag finalize (photos-26-geotag-ingest.db)."""
    import uuid
    tmp = os.path.join(os.path.dirname(dest_path) or ".", f".tmp-snapshot-{uuid.uuid4().hex[:8]}.db")
    try:
        if os.path.exists(tmp):
            os.remove(tmp)
        conn.execute("VACUUM INTO ?", (tmp,))
        # Verify the temp is a sound SQLite image before exposing it under the final name (BLD-database_images).
        chk = sqlite3.connect(tmp)
        try:
            if (chk.execute("PRAGMA quick_check").fetchone() or [None])[0] != "ok":
                raise RuntimeError("snapshot failed its integrity check")
        finally:
            chk.close()
        replace_durably(tmp, dest_path)
    except Exception as e:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
        raise RuntimeError(f"Failed to write DB backup snapshot {dest_path}: {e}")

def journal_path(ws: str, run_id: str) -> str:
    return os.path.join(ws, CONTROL_DIR, f"journal-{run_id}.json")

# executed/<plan id>/ in the control directory: the decision records each plan geotag executed ran against, kept by its
# execution before it changes a photo — so the plans geotag executed, whose journals say what it left.
GEOTAG_EXECUTED_DIR = "executed"


def geotag_journals_left(ws: str):
    """`(entries, unreadable)` (BLD-geotag_journal_carried): every `media_after` entry of the journal of each plan geotag
    executed (`executed/<plan id>/`), as {path geotag left the photo at: [entry, ...]}, and the journals there that
    cannot be read as a JSON object — read by none, each recording nothing (RUL-unreadable_geotag_journal_vouches_nothing).
    A journal not there, or an entry of another shape, records nothing."""
    entries, unreadable = {}, []
    try:
        plan_ids = sorted(os.listdir(os.path.join(ws, CONTROL_DIR, GEOTAG_EXECUTED_DIR)))
    except OSError:
        return entries, unreadable
    for plan_id in plan_ids:
        path = journal_path(ws, plan_id)
        if not os.path.exists(path):
            continue
        try:
            with open(path) as f:
                journal = json.load(f)
            if not isinstance(journal, dict):
                raise ValueError("not a JSON object")
        except (OSError, ValueError):
            unreadable.append(path)
            continue
        after = journal.get("media_after")
        for rel, entry in (after.items() if isinstance(after, dict) else ()):
            if isinstance(entry, dict):
                entries.setdefault(rel, []).append(entry)
    return entries, unreadable

def journal_kept_changes(path: str) -> list:
    """The changes by hand a plan's journal keeps — those named or accepted by the checks of its executions that were
    cut short, which wrote no summary (BLD-workspace_changes_logged) — [] where it keeps none or does not exist. Each
    writer of the journal carries them over."""
    try:
        with open(path) as f:
            kept = json.load(f).get("workspace_changes")
    except (OSError, ValueError, AttributeError):
        return []
    return kept if isinstance(kept, list) else []

def journal_add_changes(ws: str, plan_id: str, changes) -> None:
    """Add the changes by hand an execution cut short had its check name or accept to its plan's journal, in the step
    that records the state it leaves (BLD-workspace_changes_logged): its summary is never written
    (RUL-geotag_summary_only_for_execution, RUL-merge_summary_only_for_execution), and they are then in no other
    record. A journal it cannot read is left as it is."""
    changes = list(changes or [])
    if not changes:
        return
    path = journal_path(ws, plan_id)
    journal = {"journal_version": 1, "plan_id": plan_id, "operations": {}}
    if os.path.exists(path):
        try:
            with open(path) as f:
                journal = json.load(f)
        except (OSError, ValueError):
            return
        if not isinstance(journal, dict):
            return
    journal["workspace_changes"] = journal_kept_changes(path) + changes
    write_json_artifact(path, journal)

def sha256_file(path: str) -> str:
    """SHA-256 over a file's exact bytes — the byte-hash used to verify JSON-artifact
    dependencies (the prep handoff and the numbered geotag artifacts are re-hashed from
    their exact bytes before use, RUL-hash_is_the_dependency_check)."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def sha256_text(text: str) -> str:
    """SHA-256 over a UTF-8 string — used for field-scoped config fingerprints (a SHA-256 over a
    canonical serialization of a config sub-block, BLD-config_fingerprints)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def folders_fingerprint(cfg=None) -> str:
    """Field-scoped fingerprint of the folder-name set (BLD-config_fingerprints). A change restales prep's
    plan (organization/routing keyed on the names) and the geotag/merge plans (which locate by-dest by
    name); it does not touch caches that don't depend on folder names."""
    return sha256_text(json.dumps(_folders(cfg), sort_keys=True))

def media_extensions_fingerprint(cfg=None) -> str:
    """Field-scoped fingerprint of the media-extension classification lists (BLD-config_fingerprints). A
    change restales prep's plan: it flips files between media and stray and between image/raw/video, so
    the organization itself changes."""
    return sha256_text(json.dumps(_media_extensions(cfg), sort_keys=True))

def json_dependency(name: str, ws: str, abs_path: str) -> dict:
    """The JSON-artifact dependency entry (RUL-dependencies_recorded_in_record) for a numbered artifact / the
    prep handoff: its name, workspace-relative path, and the SHA-256 of its exact bytes. Recorded in a downstream
    artifact's `depends_on` so the dependency can be re-read and re-hashed before use
    (RUL-hash_is_the_dependency_check)."""
    return {"dependency_type": "json_artifact", "artifact_name": name,
            "artifact_path": os.path.relpath(abs_path, ws), "sha256": sha256_file(abs_path)}

# Per-run audit keys that describe THIS run, not the organized workspace state, and so must NOT enter
# the handoff content fingerprint — they change run to run even when the result does not
# (BLD-handoff_content_fingerprint): the top-level run_metadata/diagnostics/content_fingerprint + the
# execution-journal and prep-log pointers, and —
# nested inside camera_groups / destination_folders — the cache-freshness counts (extracted-vs-reused
# flips on a no-op re-run) and the conflicts/duplicates (only populated on the run that quarantined).
_HANDOFF_VOLATILE_KEYS = frozenset({
    "run_metadata", "content_fingerprint", "diagnostics", "execution_journal", "prep_log",
    "cache_freshness", "conflicts_or_duplicates",
})

def _strip_handoff_volatile(obj):
    if isinstance(obj, dict):
        return {k: _strip_handoff_volatile(v) for k, v in obj.items() if k not in _HANDOFF_VOLATILE_KEYS}
    if isinstance(obj, list):
        return [_strip_handoff_volatile(x) for x in obj]
    return obj

def handoff_content_fingerprint(handoff: dict) -> str:
    """SHA-256 over the DETERMINISTIC content of the prep handoff (BLD-handoff_content_fingerprint) — the
    file inventory, camera-group identity, folder mutability, and the cache/config/extractor fingerprints —
    with every per-run AUDIT field recursively removed (`run_metadata`, `diagnostics`, the execution-journal
    pointer, the `content_fingerprint` field itself, and the nested `cache_freshness` / `conflicts_or_duplicates`).
    Byte-stable for a given workspace state, so a no-op prep re-run (which only refreshes run metadata
    and freshness counts) leaves it unchanged and never restales geotag's downstream artifacts.
    The whole-file SHA-256 stays the archival-integrity hash, not the staleness trigger (BLD-handoff_hashes)."""
    return hashlib.sha256(
        json.dumps(_strip_handoff_volatile(handoff), sort_keys=True).encode("utf-8")).hexdigest()

def verify_json_dependency(dep: dict, ws: str) -> bool:
    """Re-read the named JSON dependency from disk and re-hash its exact bytes, returning True iff
    it still matches the recorded SHA-256 (RUL-hash_is_the_dependency_check: no mtime/size/cached shortcuts).
    A missing file or any mismatch is stale → False."""
    p = os.path.join(ws, dep.get("artifact_path", ""))
    try:
        return os.path.isfile(p) and sha256_file(p) == dep.get("sha256")
    except OSError:
        return False


def plan_dependencies_fresh(ws: str, depends_on: dict, current_fingerprints: dict = None) -> list:
    """Cheap, read-only freshness check of a saved plan's recorded `depends_on` against current state.
    Returns a list of stale reasons — empty means fresh *by these checks*.

    This is the shared **artifact-dependency** subset of the per-phase staleness checks (the part that
    is cheap and identical across phases), so a read-only consumer (e.g. the console) and a phase's
    deep revalidation can agree without duplicating it — and without the consumer triggering the
    phase's expensive/unique work (e.g. geotag's GPX rebuild). For each entry in `depends_on`:

    - a **json_artifact** dep is re-read and re-hashed via :func:`verify_json_dependency` (always
      checked — small files, cheap; RUL-hash_is_the_dependency_check, no mtime shortcut);
    - a **handoff_content** dep is checked iff the caller supplied the current fingerprint under that
      key in `current_fingerprints` (comparing to the recorded `content_fingerprint`);
    - any **scalar fingerprint** (config/folders/media-extensions/…) is checked iff the caller
      supplied its current value under that key in `current_fingerprints`.

    Scalar/handoff deps the caller does NOT supply a current value for are deliberately **not**
    checked — the caller chooses scope (the console omits the costly ones; a phase's deep check
    supplies all). Thus this is the QUICK subset: a non-empty result is authoritatively stale; an
    empty result means "no cheap staleness" — the phase's deep revalidation (status, GPX, planned-op
    and schema fingerprints, plus this) still runs at execute and may find more. It never reports
    fresh where these checks would report stale (quick ⊆ deep). Pure: no writes, no mutation.
    """
    cur = current_fingerprints or {}
    stale = []
    for key, val in (depends_on or {}).items():
        if isinstance(val, dict) and val.get("dependency_type") == "json_artifact":
            if not verify_json_dependency(val, ws):
                stale.append(f"{key} changed or missing")
        elif isinstance(val, dict) and val.get("dependency_type") == "handoff_content":
            if key in cur and cur[key] != val.get("content_fingerprint"):
                stale.append(f"{key} content fingerprint changed")
        elif not isinstance(val, dict):                      # scalar fingerprint
            if key in cur and cur[key] != val:
                stale.append(f"{key} changed")
    return stale


FINALIZED_MEDIA_ARTIFACT = "photos-26-finalized-media.json"


def finalized_media_path(ws: str) -> str:
    """Where finalize records each by-dest photo as geotag left it (size, mtime): merge refuses a photo
    that has changed since (BLD-finalized_media)."""
    return os.path.join(ws, CONTROL_DIR, FINALIZED_MEDIA_ARTIFACT)


def write_json_artifact(path: str, obj: dict) -> str:
    """Atomically write a numbered artifact as deterministic, pretty-printed, sorted JSON
    (temp → atomic rename). Returns its SHA-256. Artifacts must be byte-deterministic for a given
    workspace state so downstream re-hashing is stable."""
    _atomic_write_text(path, json.dumps(obj, indent=2, sort_keys=True))
    return sha256_file(path)

def backup_existing_artifact(path: str):
    """If an artifact already exists at `path`, copy it aside to the next free `<stem>-NNN<ext>`
    sibling — the shared `-{idx:03d}` no-clobber suffix (see allocate_suffix) — and return the backup
    path; if nothing is there, return None. Used before re-writing a canonical plan/decision artifact
    so the prior version is preserved rather than clobbered (BLD-plan_backups). Copied, never moved:
    the artifact stays at its path at every instant, so a run killed between the backup and the write
    leaves the decisions where the next run reads them — never an empty slot it would take for "nothing
    decided yet". The copy lands under its final name only whole (temp + atomic rename)."""
    if not os.path.lexists(path):
        return None
    d = os.path.dirname(path) or "."
    base = os.path.basename(path)
    # an archive keeps its whole `.tar.gz` after the suffix: photos-26-archive-001.tar.gz
    stem, ext = (base[:-len(".tar.gz")], "tar.gz") if base.endswith(".tar.gz") else \
        (os.path.splitext(base)[0], os.path.splitext(base)[1].lstrip("."))
    existing = {n.lower() for n in os.listdir(d)}
    name = allocate_suffix(stem, ext, existing, start_idx=1, bare_first=False)
    backup = os.path.join(d, name)
    tmp = os.path.join(d, ".tmp-" + name)
    shutil.copy2(path, tmp)
    replace_durably(tmp, backup)
    return backup

def write_versioned_json(path: str, obj: dict):
    """Atomically write `obj` as deterministic JSON to `path`, backing up any existing artifact first
    (incremental `-NNN`). Returns (sha256, backup_path_or_None) so the caller can tell the operator
    where the plan landed and where the prior one was kept. The control dir is assumed to exist.

    A no-op guard: if the existing file is already byte-identical to what we'd write, nothing is backed
    up or rewritten (sha, None) — so an unchanged re-run (e.g. geotag regenerating identical
    decisions) never accumulates redundant backups. Prep's plan, which names the run that made it,
    is never byte-identical to an earlier one: prep compares what the plan says before calling this
    (BLD-prep_replan_unchanged)."""
    new_text = json.dumps(obj, indent=2, sort_keys=True)
    if os.path.exists(path):
        try:
            with open(path, "r") as f:
                if f.read() == new_text:
                    return sha256_file(path), None
        except OSError:
            pass
    backup = backup_existing_artifact(path)
    _atomic_write_text(path, new_text)
    return sha256_file(path), backup

def lock_path(ws: str) -> str:
    return os.path.join(ws, CONTROL_DIR, "photos-00-workspace.lock")

def ensure_control_dir(ws: str) -> str:
    d = control_dir(ws)
    os.makedirs(d, exist_ok=True)
    return d

# --- Library (merge phase) -----------------------------------------------------
# The permanent library at library_root is final and owned: it carries NONE of the workspace
# scaffolding (no 0-6 folders, no guard, no lifecycle). Its sole identity is a single dotfile
# marker in its root; its lock is another dotfile (BLD-library_marker, BLD-library_lock).
# These names + helpers are consumed by the merge phase (photos-3-merge); prep/geotag
# neither read nor write them.
LIBRARY_MARKER = ".photos-library"
LIBRARY_LOCK = ".photos-merge.lock"

def library_marker_path(library_root: str) -> str:
    return os.path.join(library_root, LIBRARY_MARKER)

def is_library(library_root: str) -> bool:
    """True iff library_root carries the .photos-library marker — the ONLY check that a directory is
    a library (RUL-library_known_by_mark). No structural inspection of the library beyond this marker."""
    return os.path.isfile(library_marker_path(library_root))

def write_library_marker(library_root: str) -> str:
    """Bless library_root as a library by creating the .photos-library marker. No-clobber and
    idempotent: a no-op success if the marker already exists. Written only by `merge init-library`;
    plan/dry-run/execute only ever read it. Returns the marker path. An entry of the mark's name that is not a file —
    a folder, a link — is no mark and is never taken for one: ValueError, nothing made (RUL-library_mark_made_by_setup).
    """
    p = library_marker_path(library_root)
    try:
        os.close(os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644))
    except FileExistsError:
        if os.path.islink(p) or not os.path.isfile(p):
            raise ValueError(f"{p} exists and is not a file, so it cannot be the library's mark; remove it, then "
                             "run init-library again. Nothing was blessed.")
    return p

def library_lock_path(library_root: str) -> str:
    """The library-side lock dotfile (BLD-library_lock): <library_root>/.photos-merge.lock."""
    return os.path.join(library_root, LIBRARY_LOCK)

def write_sealed_marker(ws: str, run_id: str, library_root: str) -> str:
    """Write the terminal/sealed marker photos-00-sealed.json on a fully successful merge
    (BLD-seal_marker). Atomic (write_json_artifact); returns its SHA-256.
    Afterwards is_sealed(ws) is True and every media-mutating phase hard-stops on this workspace."""
    ensure_control_dir(ws)
    return write_json_artifact(sealed_marker_path(ws),
                               {"sealed": True, "merged_run_id": run_id, "library_root": library_root})

# Shared no-clobber suffix convention (BLD-name_suffix): `<base>[.ext]` for the first free name,
# then `<base>-NNN[.ext]`, allocated against a case-insensitive occupied-name set. Prep's by-date naming
# takes the bare name first and suffixes only on a collision (`bare_first=True`, BLD-name_suffix); merge renames a
# colliding incoming file (`bare_first=False` — the bare root belongs to the resident library file, so
# the incoming is ALWAYS suffixed, appended from max+1; see suffix_root/max_suffix). Single source of
# truth so the phases can never drift in how a differentiating suffix is formed.
_DEDUP_SUFFIX_RE = re.compile(r"-(\d{3,})$")

UNTIMED_PREFIX = "UNKN_"   # what a media file with no recorded time is named by: its dump name behind this


def untimed_stem(base: str) -> str:
    """The untimed name's stem for a file that came in as `base` (no extension): `base` behind the
    untimed mark, which a name already carrying it does not take twice."""
    return base if base.startswith(UNTIMED_PREFIX) else UNTIMED_PREFIX + base


def filename_format_changed(recorded, current) -> str:
    """The blocker for a filename format changed after prep named a workspace's files in another
    (RUL-format_fixed_once_named): the format is fixed for the workspace, so the way on is to set it back."""
    return (f"The filename format has changed since prep named this workspace's files ({recorded!r}, now "
            f"{current!r}). Set filename_timestamp_format back to {recorded!r}; the new format can be used "
            "in the next workspace.")


def handoff_filename_format_blocker(handoff: dict):
    """Geotag's and merge's check that the configured filename format is the one prep named the files
    in, as its handoff records; None when it is."""
    recorded, current = handoff.get("filename_timestamp_format"), CONFIG["filename_timestamp_format"]
    if recorded is None:
        return ("The prep handoff records no filename format — re-run prep: `photos-cartographer prep plan` "
                "then `photos-cartographer prep execute`.")
    return None if recorded == current else filename_format_changed(recorded, current)


def carries_stem(name: str, stem: str) -> bool:
    """Whether `name`, without its extension, is `stem` or `stem-NNN` (compared without regard to case):
    the file is named for that timestamp, its differentiating suffix aside."""
    own = os.path.splitext(name)[0].lower()
    stem = stem.lower()
    rest = own[len(stem) + 1:]
    return own == stem or (own.startswith(stem + "-") and len(rest) >= 3 and rest.isdigit())


def allocate_suffix(base: str, ext: str, index: set, start_idx: int = 1, bare_first: bool = False) -> str:
    """Allocate the next free name not already in `index` (compared case-insensitively), adding the
    chosen lower-cased name to `index` so sequential allocations in the same batch never collide.

    With `bare_first` (prep's by-date naming, BLD-name_suffix), the un-suffixed `<base>[.ext]` is tried first and
    used when free — a lone file gets a bare timestamp name, the `-NNN` suffix appears only on a genuine
    collision. Without it (the default; merge collision renames and prep's init-move/extension-normalize
    paths, which are only ever reached once the bare name is already taken), the bare name is skipped and
    allocation goes straight to `<base>-NNN`. `-{idx:03d}` is the shared form; `start_idx` lets merge
    begin past the highest existing suffix (append-only library) rather than gap-fill from 1."""
    stem = allocate_stem(base, [ext], index, start_idx, bare_first)
    return f"{stem}.{ext}" if ext else stem


def allocate_stem(base: str, exts, index: set, start_idx: int = 1, bare_first: bool = False) -> str:
    """`allocate_suffix`'s rule over the names of several extensions at once: the first stem, `<base>` or
    `<base>-NNN`, under which the name of every one of `exts` (no leading dot; `""` for the stem alone) is free in
    `index` (case folded), those names added to it. Geotag gives it the stems a destination's photos hold, so that
    photos sharing a name, extension aside, take one stem free under every extension (RUL-pair_named_as_one)."""
    def names(stem):
        return [(f"{stem}.{e}" if e else stem).lower() for e in exts]
    idx = None if bare_first else start_idx
    while True:
        stem = base if idx is None else f"{base}-{idx:03d}"
        if not any(n in index for n in names(stem)):
            index.update(names(stem))
            return stem
        idx = start_idx if idx is None else idx + 1

def suffix_root(stem: str) -> str:
    """The root name of an extension-less stem: strip a trailing dedup suffix `-NNN` (3+ digits — the
    `-{idx:03d}` convention) if present, else return the stem unchanged. The 3+-digit dedup suffix is
    distinguishable from the 2-digit fields of the `%Y-%m-%d--%H-%M-%S` filename-timestamp format, so a
    bare timestamp name is never mistaken for a suffixed one."""
    return _DEDUP_SUFFIX_RE.sub("", stem)

def max_suffix(root: str, names) -> int:
    """The highest dedup index N among `names` (any iterable of basenames) of the form
    `<root>-NNN[.ext]` (case-insensitive), or 0 if only the bare `root[.ext]` / none are present.
    Merge uses max(library_dir, incoming_batch) + 1 as the next suffix for an append-only library."""
    root_l = root.lower()
    hi = 0
    for n in names:
        stem = n.rsplit(".", 1)[0] if "." in n else n
        if stem.lower() == root_l:
            continue
        m = _DEDUP_SUFFIX_RE.search(stem)
        if m and stem[:m.start()].lower() == root_l:
            hi = max(hi, int(m.group(1)))
    return hi

# Library-merge archival re-seal (RUL-merge_repackages). On a successful
# merge, the package gains merge's own artifacts; merge re-bundles by recomputing every present
# artifact's SHA-256 into its OWN photos-35-archive-manifest.json, which supersedes geotag's
# photos-26 manifest (parallel to the photos-15→25→35 log chain). It reads each artifact and never
# rewrites another phase's file (RUL-phase_writes_own_records). Consumed by photos-3-merge.
MERGE_ARCHIVE_MANIFEST = "photos-35-archive-manifest.json"
GEOTAG_ARCHIVE_MANIFEST = "photos-26-archive-manifest.json"

def merge_archive_name(made_at) -> str:
    """Merge's package's file name: the minute it was made, in the host's local time, after `photos-35-archive-`, so
    the packages of many sealed workspaces can be kept side by side in one folder (BLD-merge_archive_name)."""
    return f"photos-35-archive-{made_at.astimezone():%Y-%m-%d-%H-%M}.tar.gz"

def merge_archive_manifest_path(ws: str) -> str:
    return os.path.join(ws, CONTROL_DIR, MERGE_ARCHIVE_MANIFEST)

def reseal_archival_package(ws: str, *, workspace_name: str, plan_id: str, execution_id: str,
                            merge_run_id: str, generated_at: str) -> tuple:
    """Re-seal the archival package after a successful merge: list every file of the control directory
    the package carries (merge's photos-31/35 records and the live DB among them) with its SHA-256 in
    merge's own photos-35-archive-manifest.json, which supersedes geotag's photos-26 manifest, and
    archive them with it into photos-35-archive-YYYY-MM-DD-HH-MM.tar.gz, named for the minute it is made
    (BLD-merge_archive_name), never an archive among them (BLD-archive_manifest). Reads each file; never mutates
    another phase's (RUL-phase_writes_own_records). Returns (the manifest's SHA-256, the package's file name)."""
    members = control_archive_members(ws, exclude=(MERGE_ARCHIVE_MANIFEST,))
    contents = {os.path.relpath(rel, CONTROL_DIR): {"path": rel, "sha256": sha256_file(os.path.join(ws, rel))}
                for rel in members}
    manifest = {
        "artifact_type": "archive_manifest",
        "artifact_name": MERGE_ARCHIVE_MANIFEST,
        "schema_version": 1,
        "workspace": workspace_name,
        "workspace_id": workspace_id(ws),
        "plan_id": plan_id,
        "execution_id": execution_id,
        "merge_run_id": merge_run_id,
        "supersedes": GEOTAG_ARCHIVE_MANIFEST,
        "contents": contents,
        "run_metadata": {"generated_at": generated_at},
    }
    digest = write_json_artifact(merge_archive_manifest_path(ws), manifest)
    name = merge_archive_name(datetime.now(timezone.utc))
    write_control_archive(ws, os.path.join(control_dir(ws), name),
                          members + [os.path.relpath(merge_archive_manifest_path(ws), ws)])
    return digest, name

def quarantine_dir(ws: str) -> str:
    return os.path.join(ws, QUARANTINE_DIR)

def quarantine_footprint(ws: str) -> dict:
    """Summarize the recoverable quarantine tree. Quarantine is never auto-deleted,
    so every run surfaces how much has accumulated (files, bytes, distinct <plan_id>
    directories, and the oldest/newest plan id present). Plan-id directory names sort
    chronologically (the %Y%m%dT%H%M%SZ-<hex> prefix), so oldest/newest = min/max name.
    """
    base = quarantine_dir(ws)
    total_files = 0
    total_bytes = 0
    plan_ids = []
    if os.path.isdir(base):
        for entry in os.scandir(base):
            if not entry.is_dir():
                continue
            plan_ids.append(entry.name)
            for root, _dirs, fnames in os.walk(entry.path):
                for fn in fnames:
                    if fn == "manifest.json" or (root == entry.path and fn.startswith(".tmp-manifest-")):
                        continue        # the manifest, or what an interrupted rewrite of it left: not a quarantined file
                    try:
                        total_bytes += os.path.getsize(os.path.join(root, fn))
                        total_files += 1
                    except OSError:
                        pass
    plan_ids.sort()
    return {
        "total_files": total_files,
        "total_bytes": total_bytes,
        "plan_id_dirs": len(plan_ids),
        "oldest_plan_id": plan_ids[0] if plan_ids else None,
        "newest_plan_id": plan_ids[-1] if plan_ids else None,
    }


# --- The workspace as the last execution left it (RUL-workspace_checked_first, BLD-workspace_record) ------------
# Every phase command but the maintenance ones compares the workspace's files with the state the last execution
# recorded, by their file system entries alone — path, size, modification time and inode, no file read — and stops on
# a change no command made and none a person is expected to make, naming each (RUL-unexpected_change_stops).

# Every managed folder but the inbox, which is the user's to fill (RUL-check_covers_media_folders); the quarantine is
# walked besides.
WORKSPACE_RECORD_ROLES = ("strays", "missing_metadata", "redundant_jpgs", "videos_by_date", "photos_by_date",
                          "photos_by_dest")
ACCEPTED_CHANGES_ARTIFACT = "photos-01-accepted-changes.json"
CHANGE_CODE_LENGTH = 12
# The commands that check (RUL-workspace_checked_first) — the maintenance ones do not (RUL-maintenance_unchecked).
CHECKING_COMMANDS = {"prep": ("plan", "dry-run", "execute"), "geotag": ("plan", "execute", "finalize"),
                     "merge": ("plan", "dry-run", "execute")}
# What a person may delete by hand — culling (RUL-culling_passes); anywhere else a file gone stops.
_CULLED_ROLES = ("photos_by_date", "photos_by_dest", "videos_by_date", "redundant_jpgs")
# The moves a person makes while sorting (RUL-sorting_passes); a photo moved back is RUL-moved_back_passes.
_SORTING_MOVES = {("photos_by_date", "photos_by_dest"), ("photos_by_dest", "photos_by_dest")}
# Kinds of change: allowed and named in the run's log, allowed silently, and those that stop the command.
_LOGGED_KINDS = ("deleted", "moved_back", "time_given", "copied")
_UNEXPECTED_KINDS = ("changed", "appeared", "removed", "moved")
_CHANGE_TITLES = {"changed": "changed in place", "appeared": "appeared", "removed": "removed", "moved": "moved",
                  "deleted": "deleted", "moved_back": "moved back", "time_given": "changed by hand",
                  "copied": "the same size and time under a new inode (a copy)",
                  "interrupted_run": "left by the interrupted execution"}


# An error the build did not foresee ends a command with an exit status of its own (BLD-exit_statuses): never 1,
# which says the workspace or the library is locked, so a crash is never read as a run to try again.
UNFORESEEN_ERROR_EXIT = 4


def ends_unforeseen_error_apart(run):
    """Wrap a command's `run(args)` so that an error it did not foresee ends it with `UNFORESEEN_ERROR_EXIT`, named
    with where it arose (RUL-exit_status_says_how_it_ended). An exit the command chose, and an interrupt, pass as
    they are; its own `finally` clauses have released its locks by the time this reports."""
    import functools
    import traceback

    @functools.wraps(run)
    def wrapped(args):
        try:
            return run(args)
        except Exception as err:
            from .reporting import get_reporter
            reporter = get_reporter()
            reporter.error(f"Error: {err}")
            reporter.log(traceback.format_exc().rstrip())
            sys.exit(UNFORESEEN_ERROR_EXIT)
    return wrapped


def add_accept_changes_argument(parser) -> None:
    """`--accept-changes <code>` on every checking command (BLD-accept_changes): accept once the unexpected changes
    the check listed, the code printed with them."""
    parser.add_argument("--accept-changes", dest="accept_changes", metavar="CODE",
                        help="accept once the changes to the workspace a stop listed, by the code it printed")


def accepted_changes_path(ws: str) -> str:
    """The kept record of the changes the user accepted (BLD-accept_changes); an earlier one is kept under `-NNN`."""
    return os.path.join(ws, CONTROL_DIR, ACCEPTED_CHANGES_ARTIFACT)


def workspace_entries(ws: str, cfg=None) -> dict:
    """{relative path: (size, mtime_ns, inode)} of every file the check covers (BLD-workspace_record): each managed
    folder but the inbox, hidden entries left out as prep leaves them, and the whole quarantine but the temporary
    files of its manifest's rewrite. A link is an entry of its own, never followed. Entries only — no file is read."""
    out = {}

    def add(path):
        try:
            st = os.lstat(path)
        except OSError:
            return
        out[os.path.relpath(path, ws).replace(os.sep, "/")] = (st.st_size, st.st_mtime_ns, st.st_ino)

    def walk(base, hidden_too):
        for root, dirs, files in os.walk(base):
            keep = []
            for d in sorted(dirs):
                p = os.path.join(root, d)
                if d.startswith('.') and not hidden_too:
                    continue
                if os.path.islink(p):
                    add(p)
                else:
                    keep.append(d)
            dirs[:] = keep
            for f in files:
                if f.startswith('.tmp-') or (f.startswith('.') and not hidden_too):
                    continue
                add(os.path.join(root, f))

    for role in WORKSPACE_RECORD_ROLES:
        base = os.path.join(ws, folder_name(role, cfg))
        if os.path.isdir(base) and not os.path.islink(base):
            walk(base, False)
    q = os.path.join(ws, QUARANTINE_DIR)
    if os.path.isdir(q) and not os.path.islink(q):
        walk(q, True)
    return out


class WorkspaceRecordUnreadable(ValueError):
    """The record of the state the last execution left is there and cannot be read: never taken for none, which would
    let a check compare nothing (RUL-workspace_checked_first)."""


def read_workspace_record(ws: str):
    """`(record_id, {path: {size, mtime_ns, inode, fingerprint}})` — the state the last execution left
    (BLD-workspace_record) — or `(None, {})` where none was written. Read only. A database that cannot be opened or
    read raises WorkspaceRecordUnreadable naming it: a record that cannot be read is not the absence of one."""
    p = db_path(ws)
    if not os.path.exists(p):
        return None, {}
    try:
        conn = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
        try:
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'meta'").fetchone():
                return None, {}                     # a database no execution has recorded in
            row = conn.execute("SELECT value FROM meta WHERE key = 'workspace_record_id'").fetchone()
            if not row:
                return None, {}
            rows = conn.execute("SELECT relative_path, size, mtime_ns, inode, fingerprint FROM workspace_record").fetchall()
        finally:
            conn.close()
    except sqlite3.Error as e:
        raise WorkspaceRecordUnreadable(
            f"The record of the state the last execution left cannot be read from {os.path.join(CONTROL_DIR, os.path.basename(p))} "
            f"({e}), so what has changed since cannot be told.")
    return row[0], {r[0]: {"size": r[1], "mtime_ns": r[2], "inode": r[3], "fingerprint": r[4]} for r in rows}


def write_workspace_record(ws: str, cache_rows=None, carried=None) -> str:
    """Rewrite the record with the state the workspace's files are in now (BLD-workspace_record) — every execution's
    last step, prep's, geotag's and merge's alike, whether or not each of its operations succeeded: it is the state
    the run leaves (RUL-execution_records_state). Each file's fingerprint is prep's database row for it where that row
    still describes it (`cache_rows`), else the earlier record's for the same file: at the path it was recorded at
    (`carried` maps a path to the one a run of the tool's own moved or rewrote it from), at the one an interrupted
    execution's work took it to (BLD-interrupted_run_recognised), or anywhere under the same size, time and inode.
    One transaction, which also clears the executions noted as begun. Returns the new record's id."""
    import uuid
    prior_id, prior = read_workspace_record(ws)
    entries = workspace_entries(ws)
    prior = {**prior, **recognise_interrupted_work(ws, prior_id, prior, entries)[0]}
    by_stat = {(r["size"], r["mtime_ns"], r["inode"]): r for r in prior.values()}
    carried = carried or {}
    rows = []
    for rel, (size, mtime, ino) in sorted(entries.items()):
        fp = None
        crow = (cache_rows or {}).get(rel)
        if crow is not None and (crow.get("size"), crow.get("mtime_ns")) == (size, mtime):
            fp = crow.get("content_hash")
        if fp is None:
            src = prior.get(carried.get(rel, rel))
            if src is not None and (rel in carried or (src["size"], src["mtime_ns"], src["inode"]) == (size, mtime, ino)):
                fp = src["fingerprint"]
            elif (size, mtime, ino) in by_stat:
                fp = by_stat[(size, mtime, ino)]["fingerprint"]
        rows.append((rel, size, mtime, ino, fp))
    record_id = uuid.uuid4().hex
    WorkspaceCache(ws).close()          # the workspace database, its tables made where it has none yet
    conn = sqlite3.connect(db_path(ws))
    try:
        with conn:
            conn.execute("DELETE FROM workspace_record")
            conn.executemany("INSERT INTO workspace_record (relative_path, size, mtime_ns, inode, fingerprint) "
                             "VALUES (?, ?, ?, ?, ?)", rows)
            conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('workspace_record_id', ?)", (record_id,))
            conn.execute("DELETE FROM meta WHERE key = ?", (_BEGUN_KEY,))
    finally:
        conn.close()
    return record_id


# --- An execution interrupted before it recorded its state (RUL-interrupted_work_passes, BLD-interrupted_run_recognised)
# An execution notes itself as begun before its first change; the record its end writes clears the note. A hard kill
# (power loss, a killed process) leaves the note behind, newer than the record by construction — the one way the check
# knows whose work the changes since may be, then recognised from what that run left in writing: its plan and journal.
_BEGUN_KEY = "executions_unrecorded"
_PHASE_PLAN_ARTIFACTS = {"prep": PREP_PLAN_ARTIFACT, "geotag": "photos-24-executable-plan.json",
                         "merge": "photos-30-merge-plan.json"}
_PREP_MOVES = ("move_no_clobber", "rename_no_clobber", "quarantine_move")


def note_execution_begun(ws: str, phase: str, plan_id: str) -> None:
    """Note, before an execution's first change, that it began on the current record (BLD-interrupted_run_recognised):
    `{phase, plan_id, record_id}` added to the list `meta.executions_unrecorded`, which the record its end writes
    clears. Where no record was written yet — prep's first run — there is nothing for a later check to compare with,
    so nothing is noted."""
    record_id, _ = read_workspace_record(ws)
    if record_id is None:
        return
    conn = sqlite3.connect(db_path(ws))
    try:
        with conn:
            begun = _begun_list(conn)
            begun.append({"phase": phase, "plan_id": plan_id, "record_id": record_id})
            conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (_BEGUN_KEY, json.dumps(begun)))
    finally:
        conn.close()


def _begun_list(conn) -> list:
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (_BEGUN_KEY,)).fetchone()
    try:
        begun = json.loads(row[0]) if row else []
    except ValueError:
        return []
    return [b for b in begun if isinstance(b, dict)] if isinstance(begun, list) else []


def executions_begun(ws: str, record_id) -> list:
    """The executions noted as begun on the record `record_id` and never recorded — interrupted — each
    `{phase, plan_id, record_id}`, in the order they began; [] where there is none. Read only."""
    p = db_path(ws)
    if record_id is None or not os.path.exists(p):
        return []
    try:
        conn = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    except sqlite3.Error:
        return []
    try:
        return [b for b in _begun_list(conn) if b.get("record_id") == record_id]
    except sqlite3.Error:
        return []
    finally:
        conn.close()


def _read_json_quietly(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _plan_of_run(ws: str, phase: str, plan_id: str):
    """The plan `plan_id` of `phase`: its canonical file, or the version of it a re-plan kept under `-NNN`; None where
    none is it."""
    import glob as _glob
    path = os.path.join(ws, CONTROL_DIR, _PHASE_PLAN_ARTIFACTS[phase])
    stem, ext = os.path.splitext(path)
    for p in [path] + sorted(_glob.glob(_glob.escape(stem) + "-[0-9][0-9][0-9]*" + ext), reverse=True):
        plan = _read_json_quietly(p)
        if isinstance(plan, dict) and plan.get("plan_id") == plan_id:
            return plan
    return None


def _settle(candidates, apply):
    """Apply each candidate `apply` accepts, again over those left while any is accepted — a place one frees may be
    the one another goes to — and return the accepted ones in the order they were."""
    done, left = [], list(candidates)
    while left:
        kept = []
        for c in left:
            (done if apply(c) else kept).append(c)
        if len(kept) == len(left):
            break
        left = kept
    return done


def _prep_own_work(ws, plan, journal, work, cur):
    """Prep's work an interrupted run left (BLD-interrupted_run_recognised): each file its plan moves, followed through
    the plan's moves in order, found at exactly one place they take it with its entry — the recorded file's size, time
    and inode, or, from the inbox, the size and time the plan found it with — and gone from where it was; and the
    quarantine manifest of the plan's run, holding entries of its own quarantine moves only."""
    chains, at = [], {}
    for o in plan.get("operations") or []:
        if o.get("type") not in _PREP_MOVES or not o.get("source") or not o.get("destination"):
            continue
        src, dst = o["source"], o["destination"]
        ch = at.pop(src, None)
        if ch is None:
            r, pre = work.get(src), o.get("preconditions") or {}
            if r is not None:
                exp = (r["size"], r["mtime_ns"], r["inode"])
            elif _change_role(src) == "sources" and pre.get("size") is not None and pre.get("mtime_ns") is not None:
                exp = (pre["size"], pre["mtime_ns"], None)
            else:
                continue
            ch = {"from": src, "exp": exp, "places": []}
            chains.append(ch)
        fp = next((fx["data"].get("content_hash") for fx in o.get("database_effects_after_verification") or []
                   if fx.get("action") == "upsert" and (fx.get("data") or {}).get("relative_path") == dst), None)
        ch["places"].append((dst, fp))
        at[dst] = ch

    def apply(ch):
        src, exp = ch["from"], ch["exp"]
        if src in cur or (exp[2] is None and os.path.lexists(os.path.join(ws, src))):
            return False                                  # still where it was, or another file there now — in the
                                                          # inbox, which the entries leave out, seen on disk
        hits = [(p, fp) for p, fp in ch["places"] if p in cur and p not in work and cur[p][:2] == exp[:2]
                and (exp[2] is None or cur[p][2] == exp[2])]
        if len(hits) != 1 or (exp[2] is not None and src not in work):
            return False
        p, fp = hits[0]
        was = work.pop(src, None)
        work[p] = {"size": cur[p][0], "mtime_ns": cur[p][1], "inode": cur[p][2],
                   "fingerprint": was["fingerprint"] if was else (fp if isinstance(fp, str) else None)}
        ch["moved"] = {"path": p, "from": src}
        return True
    out = [ch["moved"] for ch in _settle(chains, apply)]

    manifests = {}
    for o in plan.get("operations") or []:
        if o.get("type") == "quarantine_move" and (o.get("verification") or {}).get("plan_id"):
            m = f"{QUARANTINE_DIR}/{o['verification']['plan_id']}/manifest.json"
            manifests.setdefault(m, set()).add(o.get("operation_id"))
    for m, ids in sorted(manifests.items()):
        r = work.get(m)
        if m not in cur or (r is not None and (r["size"], r["mtime_ns"], r["inode"]) == cur[m]):
            continue
        held = _read_json_quietly(os.path.join(ws, m))
        if isinstance(held, list) and held and all(isinstance(e, dict) and e.get("operation_id") in ids for e in held):
            work[m] = {"size": cur[m][0], "mtime_ns": cur[m][1], "inode": cur[m][2], "fingerprint": None}
            out.append({"path": m})
    return out


def _geotag_own_work(ws, plan, journal, work, cur):
    """Geotag's work an interrupted run left (BLD-interrupted_run_recognised): each photo of its plan whose journal notes
    the state the run left it in (`media_after`, by the path it left it at — the plan's rename target, or its own) and
    found there with exactly that size and time, gone from the path it was recorded at where it was renamed."""
    after = journal.get("media_after") or {}
    final = {}
    for dd in (plan.get("destinations") or {}).values():
        for o in dd.get("operations") or []:
            rel = o["relative_path"]
            final.setdefault(rel, rel)
            if o["type"] == "rename_no_clobber":
                final[rel] = rel.rsplit("/", 1)[0] + "/" + o["to"] if "/" in rel else o["to"]

    def apply(item):
        rel, to = item
        a = after.get(to)
        if not isinstance(a, dict) or rel not in work or to not in cur:
            return False
        if cur[to][:2] != (a.get("size"), a.get("mtime_ns")):
            return False
        if to != rel and (rel in cur or to in work):
            return False
        r = work[rel]
        if to == rel and (r["size"], r["mtime_ns"], r["inode"]) == cur[to]:
            return False                                  # as recorded: nothing to recognise
        work.pop(rel)
        work[to] = {"size": cur[to][0], "mtime_ns": cur[to][1], "inode": cur[to][2], "fingerprint": r["fingerprint"]}
        return True
    return [{"path": to, **({"from": rel} if to != rel else {})}
            for rel, to in _settle(sorted(final.items()), apply)]


def _merge_own_work(ws, plan, journal, work, cur):
    """Merge's work an interrupted run left (BLD-interrupted_run_recognised): each photo of its plan gone from photos by
    destination that its journal confirms moved, or whose library place holds a file of its recorded size and time."""
    done = journal.get("operations") or {}
    out = []
    for d in (plan.get("destinations") or {}).values():
        for f in d.get("files") or []:
            src, target = f.get("by_dest_source"), f.get("library_target")
            if src not in work or src in cur:
                continue
            ok = done.get(src) == "confirmed"
            if not ok and target:
                try:
                    st = os.lstat(target)
                    ok = (st.st_size, st.st_mtime_ns) == (work[src]["size"], work[src]["mtime_ns"])
                except OSError:
                    ok = False
            if ok:
                work.pop(src)
                out.append({"path": src})
    return out


_OWN_WORK = {"prep": _prep_own_work, "geotag": _geotag_own_work, "merge": _merge_own_work}


def recognise_interrupted_work(ws: str, record_id, record: dict, current: dict):
    """`(record, recognised)`: the record as the executions begun on it and interrupted before recording left the
    workspace's files (BLD-interrupted_run_recognised) — each change that is exactly what an operation of such a run's
    plan, by its journal, would leave taken into it — and those changes, each `{path, from?, phase, plan_id}`. A run
    whose plan cannot be found or read is recognised in nothing; anything not recognised stays a change."""
    work = {p: dict(r) for p, r in record.items()}
    found, seen = [], set()
    for run in executions_begun(ws, record_id):
        key = (run.get("phase"), run.get("plan_id"))
        if key in seen or key[0] not in _OWN_WORK or not key[1]:
            continue
        seen.add(key)
        plan = _plan_of_run(ws, *key)
        if plan is None:
            continue
        journal = _read_json_quietly(journal_path(ws, key[1]))
        trial = {p: dict(r) for p, r in work.items()}
        try:
            own = _OWN_WORK[key[0]](ws, plan, journal if isinstance(journal, dict) else {}, trial, current)
        except (KeyError, TypeError, AttributeError, ValueError):
            continue                                       # a plan or journal of another shape tells nothing
        work = trial
        found.extend(dict(c, phase=key[0], plan_id=key[1]) for c in own)
    return work, found


def forget_in_workspace_record(ws: str, prefixes) -> None:
    """Take out of the record every file under each folder in `prefixes` (workspace-relative) that is no longer on disk
    — what a quarantine prune removed, all of the folder or, cut short, part of it — so the next check does not take it
    for a change (RUL-prune_removals_no_difference). No record, no-op."""
    if read_workspace_record(ws)[0] is None:
        return
    conn = sqlite3.connect(db_path(ws))
    try:
        with conn:
            for pre in prefixes:
                pre = pre.rstrip("/") + "/"
                rels = [r for (r,) in conn.execute("SELECT relative_path FROM workspace_record "
                                                   "WHERE substr(relative_path, 1, ?) = ?", (len(pre), pre))]
                conn.executemany("DELETE FROM workspace_record WHERE relative_path = ?",
                                 [(r,) for r in rels if not os.path.lexists(os.path.join(ws, r))])
    finally:
        conn.close()


def _change_role(rel: str, cfg=None):
    top = rel.split('/', 1)[0]
    return "quarantine" if top == QUARANTINE_DIR else folder_role(top, cfg)


def compare_workspace(record: dict, current: dict, cfg=None) -> list:
    """The changes between `record` (the state the last execution left) and `current` (`workspace_entries`), by their
    entries alone (BLD-workspace_check), each `{kind, path, from?, now}` — `now` the entry as it is ([size, mtime_ns,
    inode]), None for a file gone. A file where it was, as it was, is no change; one of the same size, time and inode at
    a new path moved there; at its own path with its size or time changed, changed in place; one of the same size and
    time under a new inode the same file (a copy, a restore), at its path or moved with its name; anything left over
    is gone, or appeared. The kind says which of them a person is expected to make (`_LOGGED_KINDS`, `sorted`) and
    which stop the command (`_UNEXPECTED_KINDS`)."""
    import collections
    rec = {p: (r["size"], r["mtime_ns"], r["inode"]) for p, r in record.items()}
    cur = dict(current)
    changes = []
    for p in [p for p in cur if rec.get(p) == cur[p]]:
        del rec[p], cur[p]

    def moved(old, new, new_inode):
        pair = (_change_role(old, cfg), _change_role(new, cfg))
        if pair in _SORTING_MOVES:
            kind = "copied" if new_inode else "sorted"
        elif pair == ("photos_by_dest", "photos_by_date"):
            kind = "moved_back"
        else:
            kind = "moved"
        changes.append({"kind": kind, "path": new, "from": old, "now": list(cur.pop(new))})
        del rec[old]

    by_stat = collections.defaultdict(list)
    for p in sorted(rec):
        by_stat[rec[p]].append(p)
    for p in sorted(cur):
        olds = [o for o in by_stat.get(cur[p], []) if o in rec]
        if olds:
            moved(olds[0], p, False)
    for p in sorted(set(rec) & set(cur)):
        r, c = rec.pop(p), cur.pop(p)
        if r[:2] == c[:2]:
            kind = "copied"
        elif _change_role(p, cfg) == "missing_metadata":
            kind = "time_given"
        else:
            kind = "changed"
        changes.append({"kind": kind, "path": p, "now": list(c)})
    olds_by, news_by = collections.defaultdict(list), collections.defaultdict(list)
    for p, s in rec.items():
        olds_by[(s[0], s[1], p.rsplit('/', 1)[-1])].append(p)
    for p, s in cur.items():
        news_by[(s[0], s[1], p.rsplit('/', 1)[-1])].append(p)
    for key, news in sorted(news_by.items()):
        olds = olds_by.get(key, [])
        if len(news) == 1 and len(olds) == 1:
            moved(olds[0], news[0], True)
    for p in sorted(rec):
        changes.append({"kind": "deleted" if _change_role(p, cfg) in _CULLED_ROLES else "removed", "path": p,
                        "now": None})
    for p in sorted(cur):
        changes.append({"kind": "appeared", "path": p, "now": list(cur[p])})
    return sorted(changes, key=lambda c: (c["path"], c["kind"]))


def format_changes(changes) -> list:
    """The changes as printed: grouped by kind and by the folder they are in (or went from and to), each file named —
    the lines a stop lists, and the code is made from (BLD-accept_changes)."""
    def top(rel):
        return rel.split('/', 1)[0]
    groups = {}
    for c in changes:
        if c.get("from"):
            where = (f"within {top(c['path'])}" if top(c["from"]) == top(c["path"])
                     else f"from {top(c['from'])} to {top(c['path'])}")
            entry = f"{c['from']} -> {c['path']}"
        else:
            where, entry = f"in {top(c['path'])}", c["path"]
        groups.setdefault((_CHANGE_TITLES.get(c["kind"], c["kind"]), where), []).append(entry)
    lines = []
    for (title, where) in sorted(groups):
        lines.append(f"  {title}, {where}:")
        lines.extend(f"    {e}" for e in sorted(groups[(title, where)]))
    return lines


def change_code(lines) -> str:
    """The code that accepts a list of changes: a short hash of the list exactly as printed (BLD-accept_changes)."""
    return sha256_text("\n".join(lines))[:CHANGE_CODE_LENGTH]


def _change_key(c) -> str:
    return json.dumps({k: c.get(k) for k in ("kind", "path", "from", "now")}, sort_keys=True)


def read_accepted_changes(ws: str) -> list:
    """The acceptances `photos-01-accepted-changes.json` keeps, [] where there is none yet. One that exists and cannot
    be read raises ValueError naming it: it is never taken for none, nor written over (BLD-accept_changes)."""
    p = accepted_changes_path(ws)
    if not os.path.exists(p):
        return []
    try:
        with open(p) as f:
            acc = json.load(f).get("acceptances")
        if not isinstance(acc, list):
            raise ValueError("it holds no list of acceptances")
    except (OSError, ValueError, AttributeError) as e:
        raise ValueError(f"{ACCEPTED_CHANGES_ARTIFACT} cannot be read ({e}); the changes accepted earlier would be "
                         "asked again and the record of them written over. Restore it, or move it out of "
                         f"{CONTROL_DIR}/ to start it afresh.")
    return [a for a in acc if isinstance(a, dict)]


def check_workspace(ws: str, phase: str, command: str, accept_code=None, record_required=True):
    """The check every checking command makes first (RUL-workspace_checked_first, BLD-workspace_check), the workspace's
    configuration already loaded. Compares the files with the record the last execution left, takes out what was
    accepted against that record before, and, where changes remain that no person is expected to make, stops — unless
    `accept_code` is the code of exactly the list it prints, which accepts them once, recorded (BLD-accept_changes).
    Returns `(entries for the run's log, None)` to go on — the allowed changes the run names and the accepted ones
    (BLD-workspace_changes_logged) — or `(None, 2)` once it has said why it stops. With no record, prep compares
    nothing; geotag and merge stop."""
    from .reporting import get_reporter, emit_next_step, ChangesEvent
    reporter = get_reporter()
    try:
        record_id, record = read_workspace_record(ws)
    except WorkspaceRecordUnreadable as e:
        # never taken for no record, where prep would compare nothing (RUL-workspace_checked_first)
        reporter.error(f"\n{e} Nothing was planned or changed. Restore the database from a snapshot or a backup.")
        return None, 2
    if record_id is None:
        if not record_required:
            return [], None             # prep's first run, which writes the first record (RUL-first_prep_compares_nothing)
        reporter.error("\nThe workspace holds no record of the state its last execution left it in, so what has "
                       "changed since cannot be told. Nothing was planned or changed.")
        emit_next_step(reporter, "`prep plan` and `prep execute` — each execution records the state it leaves — "
                                 f"then re-run `{phase} {command}`.")
        return None, 2
    current = workspace_entries(ws)
    # The work of an execution interrupted before it recorded the state it left is that run's, not a change by hand:
    # taken into the record compared with, and named (RUL-interrupted_work_passes, BLD-interrupted_run_recognised).
    as_left, own = recognise_interrupted_work(ws, record_id, record, current)
    changes = compare_workspace(as_left, current)
    try:
        acceptances = read_accepted_changes(ws)
    except ValueError as e:
        reporter.error(f"\n{e} Nothing was planned or changed.")
        return None, 2
    accepted_before = {}
    for a in acceptances:
        if a.get("record_id") == record_id:
            for c in a.get("changes") or []:
                accepted_before[_change_key(c)] = a.get("code")
    unexpected = [c for c in changes if c["kind"] in _UNEXPECTED_KINDS and _change_key(c) not in accepted_before]
    earlier = [dict(c, accepted=accepted_before[_change_key(c)]) for c in changes if _change_key(c) in accepted_before]
    logged = [c for c in changes if c["kind"] in _LOGGED_KINDS and _change_key(c) not in accepted_before]
    accepted_now = []
    if unexpected:
        lines = format_changes(unexpected)
        code = change_code(lines)
        if accept_code != code:
            reporter.error(f"\nThe workspace is not as the last execution left it: {len(unexpected)} change(s) that "
                           "no command made, and none a person is expected to make:")
            for line in lines:
                reporter.error(line)
            if accept_code:
                reporter.log(f"The code {accept_code} accepts another list: the changes are not those it was given "
                             "for. They are listed anew above.")
            reporter.log("Nothing was planned or changed. Undo them; or, if they are wanted, accept them once — the "
                         f"acceptance is kept in {ACCEPTED_CHANGES_ARTIFACT}:")
            reporter.log(f"  photos-cartographer {phase} {command} --accept-changes {code}")
            reporter.emit(ChangesEvent(phase=phase, command=command, code=code, lines=lines))
            emit_next_step(reporter, f"undo the change(s) above, or re-run `{phase} {command} --accept-changes "
                                     f"{code}` to accept them.")
            return None, 2
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        entry = {"code": code, "phase": phase, "command": command, "accepted_at": now, "record_id": record_id,
                 "changes": [{k: c[k] for k in ("kind", "path", "from", "now") if k in c} for c in unexpected]}
        ensure_control_dir(ws)
        _sha, _bak = write_versioned_json(accepted_changes_path(ws), {
            "artifact_name": ACCEPTED_CHANGES_ARTIFACT, "schema_version": 1,
            "acceptances": acceptances + [entry]})
        reporter.warn(f"Accepted {len(unexpected)} change(s) (code {code}), recorded in {ACCEPTED_CHANGES_ARTIFACT}:")
        for line in lines:
            reporter.warn(line)
        accepted_now = [dict(c, accepted=code) for c in unexpected]
    elif accept_code:
        reporter.log(f"Nothing to accept with the code {accept_code}: no change awaits acceptance.")
    if earlier:
        # Named, not only counted, by every checking command — a plan, a dry run and finalize included, whose record
        # names none (the owner's preference, docs/design/decisions.md).
        reporter.log(f"{len(earlier)} change(s) accepted earlier since the last execution "
                     f"({ACCEPTED_CHANGES_ARTIFACT}):")
        for line in format_changes(earlier):
            reporter.log(line)
    if logged:
        reporter.log("Changed by hand since the last execution, as a workspace allows:")
        for line in format_changes(logged):
            reporter.log(line)
    runs = sorted({(c["phase"], c["plan_id"]) for c in own})
    for phase_of, plan_id in runs:
        mine = [dict(c, kind="interrupted_run") for c in own if (c["phase"], c["plan_id"]) == (phase_of, plan_id)]
        reporter.log(f"Left by {phase_of}'s execution of plan {plan_id}, interrupted before it recorded the state it "
                     f"left, and recognised as its own work ({len(mine)} file(s)):")
        for line in format_changes(mine):
            reporter.log(line)
    out = []
    for c in logged + earlier + accepted_now + [dict(c, kind="interrupted_run") for c in own]:
        e = {k: c[k] for k in ("kind", "path", "from", "accepted", "phase", "plan_id") if c.get(k) is not None}
        fp = (record.get(c.get("from") or c["path"]) or as_left.get(c["path"]) or {}).get("fingerprint")
        try:
            fpv = json.loads(fp).get("value") if fp else None
        except (ValueError, AttributeError):
            fpv = None
        if fpv:
            e["content_fingerprint"] = fpv
        out.append(e)
    return sorted(out, key=lambda e: (e["path"], e["kind"])), None


def code_fingerprint() -> str:
    """SHA-256 of the cartographer package as loaded — from a zipapp or a checkout: every file the zipapp
    ships, its path and bytes, in path order. Every phase's plan records it, and dry run and execute
    refuse a plan made by other code (shared contract, RUL-plan_carried_out_by_its_code), so a saved plan is never carried out by a build that would
    not have made it."""
    global _CODE_FINGERPRINT
    if _CODE_FINGERPRINT is None:
        import importlib.resources
        h = hashlib.sha256()

        def walk(node, prefix):
            for child in sorted(node.iterdir(), key=lambda c: c.name):
                # the files the zipapp ships (tools/build-pyz `_included`): no caches, tests, design
                # notes or the dev-only example generator — so a checkout and its build agree
                if (child.name in ("__pycache__", "tests", "generate_examples.py")
                        or child.name.endswith((".pyc", ".md"))):
                    continue
                rel = prefix + child.name
                if child.is_dir():
                    walk(child, rel + "/")
                else:
                    h.update(rel.encode("utf-8") + b"\0" + child.read_bytes() + b"\0")
        walk(importlib.resources.files(__package__), "")
        _CODE_FINGERPRINT = h.hexdigest()
    return _CODE_FINGERPRINT


_CODE_FINGERPRINT = None


def _atomic_write_text(path: str, text: str) -> None:
    import tempfile
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(text)
        replace_durably(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise

def missing_config_settings(cfg: dict, template: dict = None, prefix: str = "") -> list:
    """The settings of the built-in template that `cfg` lacks, as dotted paths, each with the template's
    value: [(path, value)]. A workspace's configuration names every setting itself (RUL-config_complete):
    a missing one is never filled from the program's defaults, which may change between releases."""
    template = DEFAULT_CONFIG if template is None else template
    out = []
    for key, value in template.items():
        path = f"{prefix}{key}"
        if key not in cfg:
            out.append((path, value))
        elif isinstance(value, dict) and isinstance(cfg[key], dict):
            out.extend(missing_config_settings(cfg[key], value, path + "."))
    return out


def unknown_config_settings(cfg: dict, template: dict = None, prefix: str = "") -> list:
    """The settings in `cfg` the built-in template does not know, as dotted paths. A workspace's
    configuration holds exactly the template's settings (RUL-config_no_unknown_settings): an unknown one — a
    misspelling, a class or folder role of the user's own, a setting a release removed — would
    otherwise be ignored while the user believes it took effect. `jobs` is a runtime override, never
    a setting: the template does not hold it, so a file holding it is refused like any unknown one."""
    template = DEFAULT_CONFIG if template is None else template
    out = []
    for key, value in cfg.items():
        path = f"{prefix}{key}"
        if key not in template:
            out.append(path)
        elif isinstance(template[key], dict) and isinstance(value, dict):
            out.extend(unknown_config_settings(value, template[key], path + "."))
    return out


def check_config(loaded, workspace_root: str = None, path: str = None):
    """Refuse, raising ValueError naming the file and what is wrong, a configuration that `load_config` would refuse:
    one that is not an object, lacks a setting of the built-in template or holds one it lacks, or does not validate
    (BLD-config_loader). Shared by `load_config` and by the decision editor's write of a camera group's class
    (BLD-editor_writes_device_groups), which checks the file it would write without making it this run's."""
    path = path or (config_path(workspace_root) if workspace_root else "photos-00-config.json")
    if not isinstance(loaded, dict):
        raise ValueError(f"Workspace config {path} must be a JSON object.")
    missing = missing_config_settings(loaded)
    if missing:
        listed = "; ".join(f"{k} (the default is {json.dumps(v)})" for k, v in missing)
        raise ValueError(f"Workspace config {path} is missing setting(s): {listed}. Add each to the file — "
                         "a workspace's configuration names every setting itself.")
    unknown = unknown_config_settings(loaded)
    if unknown:
        raise ValueError(f"Workspace config {path} holds setting(s) cartographer does not know: "
                         f"{', '.join(unknown)}. Correct or remove each — an unknown setting would be ignored.")
    validate_config(loaded, workspace_root)  # human-authored input is validated before it is accepted


def load_config(workspace_root: str) -> str:
    """Read the workspace's `photos-00-config.json` as the one configuration of this run — every phase
    reads it through here (BLD-config_loader). It must exist (only prep seeds it, `load_or_seed_config`),
    parse, be complete — every setting of the built-in template present — and validate; anything else
    raises ValueError naming the file and what is wrong. The file then REPLACES the active CONFIG
    wholesale, the runtime `jobs` override aside, and the extension-to-class map is rebuilt from it.
    Returns the whole-file SHA-256 (the config fingerprint)."""
    path = config_path(workspace_root)
    with open(path, "rb") as f:
        raw = f.read()
    sha = hashlib.sha256(raw).hexdigest()
    try:
        loaded = json.loads(raw.decode("utf-8"))
    except Exception as e:
        raise ValueError(f"Workspace config {path} is not valid JSON: {e}")
    check_config(loaded, workspace_root, path)
    jobs = CONFIG.get("jobs")
    CONFIG.clear()
    CONFIG.update(loaded)
    if jobs is not None:
        CONFIG["jobs"] = jobs
    _refresh_media_class_map()   # the workspace config's extension lists are now authoritative
    return sha


def load_or_seed_config(workspace_root: str) -> str:
    """Seed `photos-00-config.json` from `default_config()` on first run (an external
    `photos-config-defaults.json` beside the executable if present, else the built-in
    DEFAULT_CONFIG), then read it through `load_config` as the authoritative config for this
    workspace. Prep alone calls this: it is the configuration's only seeder (RUL-config_writers).
    `jobs` is a runtime override and is never persisted to the file: no seed holds it, `default_config`
    refusing one that does."""
    ensure_control_dir(workspace_root)
    path = config_path(workspace_root)
    if not os.path.exists(path):
        _atomic_write_text(path, json.dumps(default_config(), indent=2, sort_keys=True))
    return load_config(workspace_root)


# ZFS naming charsets. A snapshot is <dataset>@<snapshot_prefix><plan_id>; the suffix
# (prefix + plan id) and the dataset name use these conservative legal charsets.
ZFS_SNAPSHOT_NAME_RE = re.compile(r"^[A-Za-z0-9_.:-]*$")
ZFS_DATASET_RE = re.compile(r"^[A-Za-z0-9_.:/-]+$")


def _check_bool(path, v):
    if not isinstance(v, bool):
        raise ValueError(f"config: {path} must be a boolean.")

def _check_string(path, v):
    if not isinstance(v, str):
        raise ValueError(f"config: {path} must be a string.")

def _check_path(path, v):
    _check_string(path, v)
    if "\x00" in v:
        raise ValueError(f"config: {path} must not contain a NUL byte.")
    if v and not v.strip():
        raise ValueError(f"config: {path} must not be blank (leave it empty, or name a path).")

def _check_number(path, v, minimum=None):
    if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v):
        raise ValueError(f"config: {path} must be a number.")   # JSON's NaN/Infinity load as floats
    if minimum is not None and v < minimum:
        raise ValueError(f"config: {path} must be >= {minimum}.")

def _validate_zfs(z):
    if z is None:
        return
    if not isinstance(z, dict):
        raise ValueError("config: 'zfs' must be an object.")
    for k in ("enabled", "snapshots_required"):
        if k in z:
            _check_bool(f"zfs.{k}", z[k])
    prefix = z.get("snapshot_prefix", "")
    if not isinstance(prefix, str) or not ZFS_SNAPSHOT_NAME_RE.match(prefix):
        raise ValueError(f"config: zfs.snapshot_prefix {prefix!r} is not a legal ZFS snapshot "
                         f"name (allowed characters: letters, digits, and _ . : -).")
    datasets = z.get("datasets", {})
    if not isinstance(datasets, dict):
        raise ValueError("config: zfs.datasets must be an object.")
    for tgt, val in datasets.items():
        if val == "auto":
            continue
        if not isinstance(val, str) or not ZFS_DATASET_RE.match(val):
            raise ValueError(f"config: zfs.datasets.{tgt} {val!r} must be 'auto' or a legal dataset name.")

_GPX_NUMERIC_KEYS = (
    "gpx_direct_match_max_seconds", "gpx_interpolation_max_gap_seconds",
    "gpx_interpolation_max_distance_meters", "gpx_interpolation_max_speed_kmh",
    "gpx_anchor_max_point_distance_meters", "gpx_anchor_max_segment_distance_meters",
    "gpx_anchor_offset_spread_max_seconds", "gpx_anchor_max_clock_error_seconds",
    "gpx_extrapolation_max_seconds", "gpx_extrapolation_heading_seconds",
    "gpx_extrapolation_max_distance_meters", "gpx_extrapolation_max_speed_kmh",
    "gpx_tracks_agree_max_distance_meters", "gpx_anchor_max_segment_gap_seconds",
    "gpx_anchor_same_pass_max_seconds", "gpx_anchor_stay_max_seconds", "gpx_anchor_stay_distance_meters",
    "gpx_anchor_decision_tolerance_seconds", "drift_check_track_window_seconds",
    "clock_offset_same_day_max_difference_seconds", "gpx_own_position_contradicted_distance_meters",
)

def validate_config(cfg: dict, workspace_root: str = None):
    """Validate human-authored config before it is accepted — input a human writes is
    sanity-validated (types, ranges, paths, formats), not merely parsed as JSON. Raises
    ValueError with a clear 'config: <path> ...' message on any violation. A missing or unknown setting
    is `load_config`'s refusal (`missing_config_settings`, `unknown_config_settings`), not this check's. The same validate-on-load discipline applies
    to the geotag decision JSON ([[validate-human-input]]). Given the workspace, it also
    refuses a gpx_root that overlaps the managed folders (BLD-gpx_root_checked)."""
    if not isinstance(cfg, dict):
        raise ValueError("config: top level must be a JSON object.")

    _validate_zfs(cfg.get("zfs"))

    fol = cfg.get("folders")
    if fol is not None:
        if not isinstance(fol, dict):
            raise ValueError("config: folders must be an object.")
        missing = [r for r in FOLDER_ROLES if r not in fol]
        if missing:
            raise ValueError(f"config: folders is missing role(s): {', '.join(missing)}.")
        seen = {}
        for role in FOLDER_ROLES:
            name = fol[role]
            if not isinstance(name, str) or not name:
                raise ValueError(f"config: folders.{role} must be a non-empty string.")
            if "/" in name or "\x00" in name or name.startswith("."):
                raise ValueError(f"config: folders.{role} {name!r} must be a single path "
                                 f"component (no '/', no NUL, no leading '.').")
            if name in (CONTROL_DIR, QUARANTINE_DIR):
                raise ValueError(f"config: folders.{role} {name!r} collides with a control directory.")
            if name in seen:
                raise ValueError(f"config: folders.{role} and folders.{seen[name]} both name "
                                 f"{name!r} (folder names must be unique).")
            seen[name] = role

    tp = cfg.get("gpx_track_precedence")
    if tp is not None:
        if not isinstance(tp, list):
            raise ValueError("config: gpx_track_precedence must be a list of folder names.")
        for name in tp:
            if not isinstance(name, str) or not name or "/" in name or "\x00" in name or name.startswith("."):
                raise ValueError(f"config: gpx_track_precedence entry {name!r} must be a folder directly under "
                                 f"gpx_root (a single path component: no '/', no NUL, no leading '.').")
        if len(set(tp)) != len(tp):
            raise ValueError("config: gpx_track_precedence names a folder twice.")

    mx = cfg.get("media_extensions")
    if mx is not None:
        if not isinstance(mx, dict):
            raise ValueError("config: media_extensions must be an object.")
        missing = [c for c in MEDIA_CLASSES if c not in mx]
        if missing:
            raise ValueError(f"config: media_extensions is missing class(es): {', '.join(missing)}.")
        ext_seen = {}
        for cls in MEDIA_CLASSES:
            lst = mx[cls]
            if not isinstance(lst, list) or not lst:
                raise ValueError(f"config: media_extensions.{cls} must be a non-empty list.")
            for i, ext in enumerate(lst):
                if not isinstance(ext, str) or not ext:
                    raise ValueError(f"config: media_extensions.{cls}[{i}] must be a non-empty string.")
                # a bare extension holds no dot at all, leading or inner (BLD-config_values_checked): a file's
                # extension is what follows its last dot, so `tar.gz` would match nothing
                if (ext != ext.lower() or "." in ext or "/" in ext or "\x00" in ext
                        or any(c.isspace() for c in ext)):
                    raise ValueError(f"config: media_extensions.{cls}[{i}] {ext!r} must be a canonical "
                                     f"bare extension (lowercase, no dot, no '/'/NUL/whitespace).")
                if ext in ext_seen:
                    raise ValueError(f"config: media_extensions.{cls} and media_extensions.{ext_seen[ext]} "
                                     f"both list {ext!r} (an extension maps to exactly one class).")
                ext_seen[ext] = cls

    if "filename_timestamp_format" in cfg:
        fmt = cfg["filename_timestamp_format"]
        _check_string("filename_timestamp_format", fmt)
        if not fmt:
            raise ValueError("config: filename_timestamp_format must be a non-empty strftime format.")
        try:
            out1 = datetime(2001, 2, 3, 4, 5, 6).strftime(fmt)
            out2 = datetime(2002, 3, 4, 5, 6, 7).strftime(fmt)
        except Exception as e:
            raise ValueError(f"config: filename_timestamp_format {fmt!r} is not a valid strftime format: {e}")
        if not out1:
            raise ValueError(f"config: filename_timestamp_format {fmt!r} produced an empty name.")
        if out1 == out2:
            # An unrecognized format (e.g. "%Q", a literal) does not encode the timestamp, so
            # every file would collide. strftime passes unknown directives through, so check it varies.
            raise ValueError(f"config: filename_timestamp_format {fmt!r} does not vary with the timestamp.")
        if "/" in out1 or "\x00" in out1:
            raise ValueError(f"config: filename_timestamp_format {fmt!r} produces an illegal path character.")
        # Prep names a file from the time its camera recorded, which carries no zone; geotag from the corrected time,
        # which does. A field that reads the two differently — `%z`, `%Z` — names one moment two ways
        # (RUL-filename_format_zone_free).
        zoned = datetime(2001, 2, 3, 4, 5, 6, tzinfo=timezone(timedelta(hours=5, minutes=30)))
        # `%s`, the seconds since the epoch, renders a time without a zone through the host's zone, and renders the
        # same with one or without: the comparison below cannot see it, so it is refused by name.
        if zoned.strftime(fmt) != out1 or "s" in re.findall(r"%[-_0^#]*\d*(.)", fmt):
            raise ValueError(f"config: filename_timestamp_format {fmt!r} holds a field that reads a timezone, such as "
                             "%z, %Z or %s: prep names files from a time without one and geotag from a time with one, "
                             "so the two would name one moment differently. Use only fields of the date and time.")
        # A name ending in `-` and three or more digits reads as a name carrying a differentiating suffix
        # (`_DEDUP_SUFFIX_RE`): merge would take the time's last digits for a suffix and number its names from them
        # (RUL-merge_suffix_above_highest). Rendered at times whose every field is wide, so an unpadded field is seen.
        if any(_DEDUP_SUFFIX_RE.search(t.strftime(fmt))
               for t in (datetime(2001, 2, 3, 4, 5, 6), datetime(2012, 11, 22, 13, 44, 55))):
            raise ValueError(f"config: filename_timestamp_format {fmt!r} makes names ending in '-' and three or more "
                             "digits, which is how a name's differentiating suffix looks, so the time would be read as "
                             "a suffix. End the format otherwise.")

    if "gpx_root" in cfg:
        _check_path("gpx_root", cfg["gpx_root"])
        if workspace_root and cfg["gpx_root"]:
            _check_gpx_root_outside(cfg, workspace_root)

    dds = cfg.get("destination_distribution_subfolders")
    if dds is not None:
        if not isinstance(dds, list) or not dds:
            raise ValueError("config: destination_distribution_subfolders must be a non-empty list.")
        for i, name in enumerate(dds):
            if not isinstance(name, str) or not name or "/" in name or "\x00" in name:
                raise ValueError(f"config: destination_distribution_subfolders[{i}] must be a "
                                 f"non-empty single path component.")

    mg = cfg.get("merge")
    if mg is not None:
        # Prep seeds and type-validates the library-merge block; the merge phase does the deep
        # validation (library_root is an existing directory, neither the workspace nor inside it)
        # before it consumes it (BLD-authored_checks_by_phase).
        if not isinstance(mg, dict):
            raise ValueError("config: merge must be an object.")
        if "library_space_margin_percent" in mg:
            _check_number("merge.library_space_margin_percent", mg["library_space_margin_percent"], minimum=0)
        if "library_root" in mg:
            _check_path("merge.library_root", mg["library_root"])

    for k in _GPX_NUMERIC_KEYS:
        if k in cfg:
            _check_number(k, cfg[k], minimum=0)
    # At zero the drift check would find track only at the very second of a photo: switched off in effect,
    # with nothing saying so.
    if "drift_check_track_window_seconds" in cfg and cfg["drift_check_track_window_seconds"] <= 0:
        raise ValueError("config: drift_check_track_window_seconds must be greater than 0.")

    pol = cfg.get("camera_time_and_timezone_policy")
    if pol is not None:
        if not isinstance(pol, dict):
            raise ValueError("config: camera_time_and_timezone_policy must be an object.")
        for bk in ("single_anchor_auto_apply", "multi_anchor_auto_apply"):
            if bk in pol:
                _check_bool(f"camera_time_and_timezone_policy.{bk}", pol[bk])
        if "default_folder_timezone" in pol:
            tz = pol["default_folder_timezone"]
            _check_string("camera_time_and_timezone_policy.default_folder_timezone", tz)
            if tz:
                if not valid_iana_timezone(tz):
                    raise ValueError(f"config: camera_time_and_timezone_policy.default_folder_timezone "
                                     f"{tz!r} is not a valid IANA timezone.")
        dg = pol.get("device_groups")
        if dg is not None:
            if not isinstance(dg, dict):
                raise ValueError("config: camera_time_and_timezone_policy.device_groups must be an object.")
            unknown = sorted(set(dg) - {"phones", "fixed_clock_cameras"})
            if unknown:   # a misspelt class would silently leave its cameras in the default class
                raise ValueError(f"config: camera_time_and_timezone_policy.device_groups.{unknown[0]} is not a "
                                 f"device class (allowed: fixed_clock_cameras, phones).")
            for gk in ("phones", "fixed_clock_cameras"):
                if gk in dg:
                    lst = dg[gk]
                    if not isinstance(lst, list) or not all(isinstance(x, str) for x in lst):
                        raise ValueError(f"config: camera_time_and_timezone_policy.device_groups.{gk} "
                                         f"must be a list of strings.")
        if "several_bodies_groups" in pol:
            # the camera groups that are several bodies (BLD-several_bodies_groups): each a fixed-clock camera
            # group, named once — a phone is solved photo by photo, and has no day's offset for bodies to share
            sb = pol["several_bodies_groups"]
            where = "config: camera_time_and_timezone_policy.several_bodies_groups"
            if not isinstance(sb, list) or not all(isinstance(x, str) and x for x in sb):
                raise ValueError(f"{where} must be a list of camera group keys.")
            if len(set(sb)) < len(sb):
                raise ValueError(f"{where} names a camera group twice.")
            fixed = set((dg or {}).get("fixed_clock_cameras") or []) if isinstance(dg, dict) else set()
            stray = [k for k in sb if k not in fixed]
            if stray:
                raise ValueError(f"{where} names {stray[0]!r}, which device_groups.fixed_clock_cameras does not "
                                 "list: only a camera with a clock set by hand can be several bodies.")


def _check_gpx_root_outside(cfg, workspace_root):
    """gpx_root must lie outside the managed 0-6 folders (RUL-tracks_outside_managed_folders): neither inside one nor
    containing one, so the tracks never sit where prep inventories. Relative paths resolve against the
    workspace, links are resolved."""
    root = cfg["gpx_root"]
    gpx = os.path.realpath(os.path.join(workspace_root, root))
    for r in FOLDER_ROLES:
        name = folder_name(r, cfg)
        folder = os.path.realpath(os.path.join(workspace_root, name))
        if os.path.commonpath([gpx, folder]) in (gpx, folder):
            raise ValueError(f"config: gpx_root {root!r} must lie outside the managed folders; "
                             f"it overlaps {name}/.")
    # Nor at or under any other entry of the workspace's top level that is not hidden: such an entry is a misplaced
    # dump (RUL-top_level_only_managed), whose place is the inbox, where tracks block prep. The control directory
    # and the other hidden entries stay open to it.
    ws = os.path.realpath(workspace_root)
    rel = os.path.relpath(gpx, ws)
    first = rel.split(os.sep, 1)[0]
    if rel != "." and first != os.pardir and not first.startswith("."):
        raise ValueError(f"config: gpx_root {root!r} must lie outside the workspace's folders; it lies in "
                         f"{first}/, an entry of the workspace's top level, where only the managed folders and "
                         "hidden entries belong. Put the tracks outside the workspace, or under .photos-ingest/.")


def validate_merge_config(cfg: dict, ws: str):
    """Deep-validate the library-merge config before the merge phase consumes it (BLD-library_root_validated).
    Prep only type-validates merge (validate_config); merge calls THIS, which
    additionally requires `library_root` to be a non-empty, existing directory neither inside the
    workspace nor holding it (`library_place_error`). Raises ValueError
    located to the offending field. Library *identity* (the .photos-library marker) is a separate
    preflight check (is_library), not a config concern."""
    mg = cfg.get("merge")
    if not isinstance(mg, dict):
        raise ValueError("config: merge must be an object.")
    lib = mg.get("library_root")
    if not isinstance(lib, str) or not lib:
        raise ValueError("config: merge.library_root must be a non-empty path to the permanent library.")
    if "\x00" in lib:
        raise ValueError("config: merge.library_root must not contain a NUL byte.")
    lib_real = os.path.realpath(os.path.abspath(lib))
    if not os.path.isdir(lib_real):
        raise ValueError(f"config: merge.library_root {lib!r} is not an existing directory.")
    err = library_place_error(lib, ws)
    if err:
        raise ValueError(f"config: merge.library_root {err}")


def library_place_error(lib: str, ws: str):
    """Why `lib` cannot be the library of the workspace `ws`, or None: the two must not nest either way —
    a library inside the workspace would be merged into itself, and a workspace inside the library would
    have its working copies taken for library photos by the library's own tools."""
    lib_real = os.path.realpath(os.path.abspath(lib))
    ws_real = os.path.realpath(os.path.abspath(ws))
    if lib_real == ws_real or lib_real.startswith(ws_real + os.sep):
        return f"{lib!r} must resolve outside the workspace (it must not be the workspace or any path inside it)."
    if ws_real.startswith(lib_real.rstrip(os.sep) + os.sep):
        return f"{lib!r} must not hold the workspace (the workspace lies inside it)."
    return None


def library_workspace_error(lib: str):
    """Why `lib` cannot be a library because of ANY workspace it is, lies inside, or holds, or None — a library
    lies outside every workspace, not only the one at hand (RUL-library_outside_every_workspace, DEF-library). A
    folder holding a `.photos-ingest` control directory is a workspace here, initialized or not. Upwards the whole
    way to the filesystem root is checked; downwards ONLY `lib` itself and its immediate children — a full walk of a
    library is too costly, so a workspace nested two or more levels down inside it is not found here."""
    lib_real = os.path.realpath(os.path.abspath(lib))
    d = lib_real
    while True:
        if os.path.isdir(os.path.join(d, CONTROL_DIR)):
            where = "is the workspace" if d == lib_real else "lies inside the workspace"
            return (f"{lib!r} {where} {d} — a library lies outside every workspace; choose a folder that is "
                    "not, does not lie in, and does not hold a workspace.")
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    try:
        children = sorted(os.path.join(lib_real, n) for n in os.listdir(lib_real))   # the top folder alone
    except OSError:
        children = []
    for child in children:
        if os.path.isdir(os.path.join(child, CONTROL_DIR)):
            return (f"{lib!r} holds the workspace {child} — a library lies outside every workspace; choose a "
                    "folder that is not, does not lie in, and does not hold a workspace.")
    return None


def detect_zfs_dataset(path: str):
    """Return the name of the ZFS dataset backing `path`, or None. Resolves to a real
    absolute path first, so a bare '.' (which `zfs list` rejects) becomes a valid argument."""
    import subprocess
    abspath = os.path.realpath(os.path.abspath(path))
    try:
        res = subprocess.run(["zfs", "list", "-H", "-o", "name", abspath],
                             capture_output=True, text=True, check=True, stdin=subprocess.DEVNULL)
        name = res.stdout.strip()
        return name or None
    except Exception:
        return None

def zfs_dataset(ws: str, *, target_path=None, dataset_key: str = "workspace"):
    """The ZFS dataset a snapshot of `target_path` (default: the workspace) would be taken of — pinned by
    `zfs.datasets.<dataset_key>`, or detected from the path when that is "auto" — or None if there is
    none. Takes nothing."""
    zfs = CONFIG.get("zfs") or {}
    ds_cfg = (zfs.get("datasets") or {}).get(dataset_key, "auto")
    return detect_zfs_dataset(target_path or ws) if ds_cfg == "auto" else ds_cfg


def take_zfs_snapshot(ws: str, snapshot_id: str, label: str, *, target_path=None,
                      dataset_key: str = "workspace"):
    """Take an optional pre-mutation ZFS snapshot — shared (BLD-one_snapshot_mechanism) by prep (workspace),
    geotag execute (workspace), and merge execute (BLD-merge_snapshots, the LIBRARY volume).
    `label` is the phase ("prep" / "geotag" / "merge") so the phases' snapshots never resolve to the
    same name even on a shared dataset: `<dataset>@<zfs.snapshot_prefix><label>-<snapshot_id>`.

    By default the snapshot targets the workspace dataset (auto-detected from `ws` or pinned via
    `zfs.datasets.workspace`). Merge passes `target_path=library_root, dataset_key="library"` so the
    dataset is detected from the library path (or pinned via `zfs.datasets.library`) — its placements
    land there, not in the workspace tree.

    Returns None when ZFS is disabled; otherwise a record
    `{required, snapshot_name (None if no dataset was found), command, exit_code, stdout, stderr, ok}`,
    plus `already_existed: True` when the snapshot was there before this call.
    It NEVER raises — geotag and merge record the result in their summaries — and the caller, if `required`
    and not `ok`, aborts before mutating (keeping the abort decision in the phase).

    A snapshot names its plan (RUL-snapshot_per_plan), so executing the same plan again (a geotag
    resume, a merge re-run) asks for a name that exists: that snapshot already precedes this plan's
    changes, so it counts as taken, never as a failure."""
    import subprocess
    zfs = CONFIG.get("zfs") or {}
    if not zfs.get("enabled", False):
        return None
    required = bool(zfs.get("snapshots_required", False))
    detect_path = target_path or ws
    dataset = zfs_dataset(ws, target_path=target_path, dataset_key=dataset_key)
    if not dataset:
        return {"required": required, "snapshot_name": None, "command": None, "exit_code": None,
                "stdout": "", "stderr": f"ZFS enabled but no dataset found for {detect_path}", "ok": False}
    snap = f"{dataset}@{zfs.get('snapshot_prefix', '')}{label}-{snapshot_id}"
    cmd = ["zfs", "snapshot", snap]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=True, stdin=subprocess.DEVNULL)
        rec = {"required": required, "snapshot_name": snap, "command": " ".join(cmd),
               "exit_code": res.returncode, "stdout": res.stdout, "stderr": res.stderr,
               "ok": res.returncode == 0}
    except Exception as e:
        rec = {"required": required, "snapshot_name": snap, "command": " ".join(cmd),
               "exit_code": getattr(e, "returncode", -1), "stdout": getattr(e, "stdout", "") or "",
               "stderr": getattr(e, "stderr", "") or str(e), "ok": False}
        # The plan's snapshot is already there (RUL-snapshot_per_plan): this plan was executed before.
        if _zfs_snapshot_exists(snap):
            rec["ok"] = True
            rec["already_existed"] = True
    # Surface a log line whenever a snapshot is actually taken, naming it — one place so EVERY phase
    # (prep/geotag/merge) that snapshots before mutating reports it. Failures are left to the caller
    # (it warns or aborts per `required`); geotag's and merge's durable record goes to their summaries.
    if rec["ok"]:
        try:
            from .reporting import get_reporter
            get_reporter().log(f"ZFS snapshot already taken: {snap}" if rec.get("already_existed")
                               else f"ZFS snapshot taken: {snap}")
        except Exception:
            pass
    return rec


def _zfs_snapshot_exists(snap: str) -> bool:
    """Whether the ZFS snapshot named exactly `snap` exists. Never raises: no answer counts as no."""
    import subprocess
    try:
        res = subprocess.run(["zfs", "list", "-H", "-t", "snapshot", "-o", "name", snap],
                             capture_output=True, text=True, check=True, stdin=subprocess.DEVNULL)
        return res.stdout.strip() == snap
    except Exception:
        return False

# 2: every field taken from an explicit group order (METADATA_GROUP_ORDER), the group-qualified
#    XMP:/QuickTime: date fields gone (they were never filled), no raw payload kept.
# 3: the other time fields geotag rewrites kept as well, each from its own group (OTHER_TIME_FIELDS).
# 4: the sub-second fields beside CreateDate and ModifyDate read from EXIF (SubSecTimeDigitized, SubSecTime), not
#    the Composite ones, which no group of the order holds.
# 5: the Composite position taken first only where EXIF holds the position, else after XMP's (POSITION_FIELDS).
FIELD_SET_VERSION = 5
# 2: a file's recorded time is the first field holding a valid time, not the first present.
METADATA_SCHEMA_VERSION = 2
# 2: a key of empty parts alone (every identity field held blank) is NO_IDENTITY_KEY, a file naming no camera.
CAMERA_GROUP_KEY_VERSION = 2

# -G0 names each value's group, so prep — not exiftool's own priority — chooses which group a field is
# taken from; -a keeps a tag present in several groups once per group.
EXIFTOOL_METADATA_OPTIONS = ["-json", "-n", "-a", "-G0"]
EXTRACTION_OPTIONS_FINGERPRINT = hashlib.sha256(json.dumps(EXIFTOOL_METADATA_OPTIONS).encode('utf-8')).hexdigest()

def get_exiftool_version() -> str:
    import subprocess
    try:
        return subprocess.check_output(["exiftool", "-ver"], text=True, stdin=subprocess.DEVNULL).strip()
    except Exception:
        return "unknown"

_IMAGEMAGICK_VERSION = None
def known_engine_version(version) -> bool:
    """Whether `version` names an ImageMagick version — not None, nor the `"unknown"` `get_imagemagick_version` gives
    where it cannot read one. A fingerprint taken under no known version is never reused, nor is such a version ever
    the same as another (RUL-unchecked_counts_as_changed)."""
    return version not in (None, "unknown")

def get_imagemagick_version() -> str:
    """Resolve the ImageMagick version string once per process.

    The content (pixel) hash is bound to this value: a magick upgrade restales
    image/raw content hashes so they are recomputed rather than silently mixing
    signatures from different engine versions.
    """
    global _IMAGEMAGICK_VERSION
    if _IMAGEMAGICK_VERSION is not None:
        return _IMAGEMAGICK_VERSION
    import subprocess, shutil
    tool = "magick" if shutil.which("magick") else ("identify" if shutil.which("identify") else None)
    if tool:
        try:
            out = subprocess.check_output([tool, "--version"], text=True, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
            first = out.splitlines()[0].strip() if out else ""
            if first:
                _IMAGEMAGICK_VERSION = first
                return _IMAGEMAGICK_VERSION
        except Exception:
            pass
    _IMAGEMAGICK_VERSION = "unknown"
    return _IMAGEMAGICK_VERSION

_IDENTIFY_COMMAND = None
def get_identify_command() -> list:
    """Return the argv prefix for ImageMagick's identify (cached), or [] if unavailable."""
    global _IDENTIFY_COMMAND
    if _IDENTIFY_COMMAND is not None:
        return _IDENTIFY_COMMAND
    import shutil
    if shutil.which("magick"):
        _IDENTIFY_COMMAND = ["magick", "identify"]
    elif shutil.which("identify"):
        _IDENTIFY_COMMAND = ["identify"]
    else:
        _IDENTIFY_COMMAND = []
    return _IDENTIFY_COMMAND

import concurrent.futures
import select
import subprocess
import threading
import atexit
from typing import Dict, List, Any, Optional


class MissingToolError(Exception):
    """Raised when a required external CLI binary is not on PATH. Carries the missing names so a
    caller can format its own message; str() is already a clear, install-me sentence."""
    def __init__(self, missing, context=""):
        self.missing = list(missing)
        msg = "Required external tool(s) not found on PATH: " + ", ".join(self.missing)
        if context:
            msg += f" ({context})"
        msg += ". Install them and re-run."
        super().__init__(msg)


def missing_tools(tools) -> list:
    """Return the subset of `tools` whose binary is not resolvable on PATH (shutil.which). The single
    place phase preflights ask 'is this external dependency installed?' so a phase can decline cleanly
    up front instead of crashing mid-run when exiftool/ffmpeg/etc. is absent."""
    return [t for t in tools if shutil.which(t) is None]


def require_tools(tools, context="") -> None:
    """Raise MissingToolError if any of `tools` is absent from PATH. Use at a phase entry point that
    cannot do its job without the binary (e.g. exiftool for metadata extraction / tag writes)."""
    miss = missing_tools(tools)
    if miss:
        raise MissingToolError(miss, context=context)


_LOOPBACK_HOSTS = ("127.0.0.1", "localhost", "::1")   # "" / 0.0.0.0 are bind-all, not loopback


def ssh_tunnel_hint(port: int, host: str) -> "str | None":
    """A copy-paste ``ssh -L`` command to reach a LOOPBACK-bound web server from a local machine, or
    None when the server is not loopback-bound (it's directly reachable — no tunnel needed).

    The remote ``user@host`` is taken from the SSH connection that opened this session when available
    (``SSH_CONNECTION`` — its 3rd field is the address the client connected to, i.e. the host AS THE
    CLIENT SEES US, so the client's own ssh config / keys for that host apply), else from the
    environment user + the machine's hostname. Best-effort: a hint, never authoritative."""
    if host not in _LOOPBACK_HOSTS:
        return None
    import getpass
    try:
        user = os.environ.get("USER") or os.environ.get("LOGNAME") or getpass.getuser()
    except Exception:
        user = "user"
    server_addr = None
    conn = os.environ.get("SSH_CONNECTION") or ""
    parts = conn.split()
    if len(parts) >= 3:
        server_addr = parts[2]                       # the address the client used to reach this host
    if not server_addr:
        try:
            server_addr = socket.gethostname() or "HOST"
        except Exception:
            server_addr = "HOST"
    return f"ssh -L {port}:127.0.0.1:{port} {user}@{server_addr}"


_MAGICK_COMMAND = None
def get_magick_command() -> list:
    """Return ['magick'] if ImageMagick v7's `magick` (which supports the persistent `-script -` mode)
    is available (cached), else []. The legacy v6 `identify` has no script mode, so a magick-less
    system falls back to per-file `identify` in fingerprint_image."""
    global _MAGICK_COMMAND
    if _MAGICK_COMMAND is None:
        _MAGICK_COMMAND = ["magick"] if shutil.which("magick") else []
    return _MAGICK_COMMAND


class ProcessCrashedError(Exception):
    pass


_HEX_SIGNATURE = re.compile(r"[0-9a-fA-F]+")   # ImageMagick's `%#`: a hex digest


def frames_fingerprint(signatures):
    """An image's fingerprint from its frames' signatures, in order (RUL-fingerprint_covers_every_frame): a
    single frame's is its signature, as ImageMagick gives it; a file of several frames takes the SHA-256 of
    their signatures joined one per line, so every frame and their order count. None when there are none.
    Both image paths — the persistent worker and the per-file `identify` — fold their output through this,
    so they give one value for one file."""
    sigs = [s for s in (signatures or []) if s]
    if not sigs:
        return None
    if len(sigs) == 1:
        return sigs[0]
    return hashlib.sha256("\n".join(sigs).encode("ascii")).hexdigest()


class PersistentMagickWorker:
    """A persistent `magick -script -` process — the ImageMagick analog of exiftool's `-stay_open` —
    reused across files for the content signature instead of spawning `identify` once per file
    (BLD-tool_workers). One worker per scanning thread (thread-local); restarted on crash; closed at exit. The
    `magick -script` signature is byte-identical to `identify -format %#` (verified)."""
    _instances = []
    _lock = threading.Lock()

    def __init__(self):
        self.closed = False
        self._start()
        with PersistentMagickWorker._lock:
            PersistentMagickWorker._instances.append(self)

    def _start(self):
        self.process = subprocess.Popen(
            get_magick_command() + ["-limit", "thread", "1", "-script", "-"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, bufsize=1)

    def restart(self):
        self.close(remove=False)
        self._start()
        self.closed = False

    def signature(self, filepath: str):
        """The decoded-content fingerprint of `filepath` over sRGB/8-bit-normalized pixels: every frame's
        signature (`%#`), one line each, folded by `frames_fingerprint` (RUL-fingerprint_covers_every_frame).
        `-print` would evaluate `%#` once, for the first frame only; `-write info:-` writes it per frame.
        Returns the value, or None on empty output. Raises ProcessCrashedError if the worker process dies
        (e.g. on an unreadable image — `magick -script` aborts) so the caller can restart + retry."""
        if self.closed:
            raise ProcessCrashedError("Magick worker closed")
        esc = str(filepath).replace("\\", "\\\\").replace('"', '\\"')
        cmd = (f'-read "{esc}" -colorspace sRGB -depth 8 -format "%#\\n" -write info:- '
               f'-delete 0--1 -print "{{ready}}\\n"\n')
        try:
            self.process.stdin.write(cmd)
            self.process.stdin.flush()
        except OSError as e:
            raise ProcessCrashedError(f"Failed to write to magick: {e}")
        out = []
        # One signature line per frame, then {ready}: no cap on the count, so a file of many frames never fails.
        # A process that dies ends the read at EOF; one that answers anything but a signature is taken as
        # broken, so the read can never run on without end.
        while True:
            try:
                line = self.process.stdout.readline()
            except OSError as e:
                raise ProcessCrashedError(f"Failed to read from magick: {e}")
            if not line:
                raise ProcessCrashedError("Unexpected EOF from magick process.")
            if not isinstance(line, str):
                raise ProcessCrashedError("magick answered something other than text")
            line = line.strip()
            if line == "{ready}":
                return frames_fingerprint(out)
            if not line:
                continue
            if not _HEX_SIGNATURE.fullmatch(line):
                raise ProcessCrashedError(f"magick answered something other than a signature: {line[:80]!r}")
            out.append(line)

    def close(self, remove=True):
        if not self.closed:
            try:
                self.process.stdin.close()
            except Exception:
                pass
            try:
                self.process.wait(timeout=2)
            except Exception:
                self.process.kill()
            self.closed = True
        if remove:
            with PersistentMagickWorker._lock:
                if self in PersistentMagickWorker._instances:
                    PersistentMagickWorker._instances.remove(self)

    @classmethod
    def cleanup_all(cls):
        with cls._lock:
            instances = list(cls._instances)
        for w in instances:
            w.close()


_magick_tls = threading.local()

def _thread_magick_worker():
    """The calling thread's persistent magick worker, created lazily and reused across files."""
    w = getattr(_magick_tls, "worker", None)
    if w is None or w.closed:
        w = PersistentMagickWorker()
        _magick_tls.worker = w
    return w

atexit.register(PersistentMagickWorker.cleanup_all)


class ContentHasher:
    """Content fingerprints — the cross-phase identity spine, shared by prep and geotag.

    `fingerprint_image` is an EXIF-invariant pixel-content hash via ImageMagick's signature
    (`identify %#`): it survives the EXIF writes geotag later makes, so geotag recomputes
    it after each metadata write to confirm only metadata (not decoded content) changed."""

    @staticmethod
    def fingerprint_image(filepath: str) -> Dict[str, Any]:
        """EXIF-invariant pixel-content hash via ImageMagick's signature (`identify %#`).

        Used for both `image` and `raw`: it hashes normalized pixels, so it survives the EXIF writes
        geotag later makes (the content hash is the cross-phase identity spine). The result is
        bound to the ImageMagick version so a magick upgrade restales the cache rather than silently
        mixing signatures.
        """
        engine_version = get_imagemagick_version()
        if get_magick_command():
            # Persistent `magick -script -` worker, one per thread, reused across files (BLD-tool_workers) —
            # restarted on crash (an unreadable image aborts the script process).
            last_error = "ImageMagick failed"
            for _attempt in range(2):
                worker = _thread_magick_worker()
                try:
                    sig = worker.signature(filepath)
                    if sig:
                        return {"status": "valid", "strategy": IMAGE_FINGERPRINT_STRATEGY,
                                "value": sig, "engine_version": engine_version}
                    last_error = "ImageMagick produced no signature"
                    worker.restart()
                except ProcessCrashedError as e:
                    last_error = str(e)
                    try:
                        worker.restart()
                    except Exception:
                        _magick_tls.worker = None      # drop the dead worker; a fresh one next attempt
            return {"status": "failed", "strategy": IMAGE_FINGERPRINT_STRATEGY, "value": None,
                    "error": last_error, "engine_version": engine_version}

        # Fallback: legacy per-file `identify` (no `magick` script mode on this system).
        identify_cmd = get_identify_command()
        if not identify_cmd:
            return {"status": "failed", "strategy": IMAGE_FINGERPRINT_STRATEGY, "value": None,
                    "error": "ImageMagick not found", "engine_version": engine_version}
        # One signature per frame, one per line, folded as the worker folds its own (RUL-fingerprint_covers_every_frame).
        cmd = identify_cmd + ["-format", "%#\\n", "-colorspace", "sRGB", "-depth", "8", filepath]
        last_error = "ImageMagick failed"
        for _attempt in range(2):
            try:
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                        stdin=subprocess.DEVNULL, text=True)
                stdout_data = ""
                while True:
                    reads, _, _ = select.select([proc.stdout], [], [], 10.0)
                    if not reads:
                        proc.kill()
                        raise subprocess.TimeoutExpired(cmd, 10.0)
                    chunk = proc.stdout.read(1024)
                    if not chunk:
                        break
                    stdout_data += chunk
                proc.wait()
                value = frames_fingerprint([ln.strip() for ln in stdout_data.splitlines()])
                if proc.returncode == 0 and value:
                    return {"status": "valid", "strategy": IMAGE_FINGERPRINT_STRATEGY,
                            "value": value, "engine_version": engine_version}
                last_error = f"ImageMagick exited {proc.returncode}"
            except subprocess.TimeoutExpired:
                last_error = "ImageMagick timed out"
            except Exception as e:
                last_error = str(e)
        return {"status": "failed", "strategy": IMAGE_FINGERPRINT_STRATEGY, "value": None,
                "error": last_error, "engine_version": engine_version}

    @staticmethod
    def fingerprint_video(filepath: str) -> Dict[str, Any]:
        # `-nostdin` is essential: without it ffmpeg grabs the controlling TTY to read interactive
        # keypresses (e.g. 'q'), switching it to no-echo and often leaving it that way — the terminal
        # is then left where typed characters are invisible. We also detach stdin entirely
        # (stdin=DEVNULL) so no subprocess can ever touch the terminal via stdin.
        # `-map 0` takes every stream of the file — without it ffmpeg picks one video and one audio stream,
        # and two clips differing only in another stream would share a fingerprint
        # (RUL-fingerprint_covers_every_stream). `-copy_unknown` copies a stream of a type ffmpeg does not know
        # rather than failing the file on it.
        cmd = ["ffmpeg", "-nostdin", "-i", filepath, "-map", "0", "-c", "copy", "-copy_unknown",
               "-f", "md5", "-"]
        last_error = None
        for attempt in range(2):                       # safe restart on a transient ffmpeg failure
            try:
                res = subprocess.run(cmd, capture_output=True, text=True, check=True,
                                     stdin=subprocess.DEVNULL)
                for line in res.stdout.splitlines():
                    if line.startswith("MD5="):
                        return {"status": "valid", "strategy": VIDEO_FINGERPRINT_STRATEGY, "value": line.split("=")[1].strip()}
                last_error = "No MD5 output"
            except FileNotFoundError:
                # ffmpeg not installed — decline this fingerprint gracefully (matches the magick-less
                # image path) instead of letting FileNotFoundError crash the whole scan. A phase
                # preflight warns up front; here we just mark the file fingerprint-failed and move on.
                return {"status": "failed", "strategy": VIDEO_FINGERPRINT_STRATEGY, "value": None,
                        "error": "ffmpeg not found"}
            except subprocess.CalledProcessError as e:
                last_error = str(e)
                if attempt == 1:
                    print(f"Warning: ffmpeg failed on {filepath}: {e.stderr}")
            except OSError as e:
                # ffmpeg could not be run (out of processes, not executable, …): a failed attempt, and after two the
                # file's failed fingerprint (RUL-tool_failure_never_valid) — never an error escaping the scan
                last_error = str(e)
        return {"status": "failed", "strategy": VIDEO_FINGERPRINT_STRATEGY, "value": None, "error": last_error}


class PersistentExifToolWorker:
    _instances = []
    _lock = threading.Lock()

    def __init__(self):
        self.closed = False
        self._start_process()
        with PersistentExifToolWorker._lock:
            PersistentExifToolWorker._instances.append(self)

    def _start_process(self):
        # Defense-in-depth: phase preflights already hard-require exiftool, but a raw Popen of a
        # missing binary raises a bare FileNotFoundError deep in a worker thread. Fail with a clear,
        # actionable message instead if exiftool somehow isn't on PATH here.
        require_tools(['exiftool'], context="persistent metadata worker")
        self.process = subprocess.Popen(
            ['exiftool', '-stay_open', 'True', '-@', '-'],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            bufsize=1
        )

    def restart(self):
        self.close(remove=False)        # keep our slot in _instances across the restart
        self._start_process()
        self.closed = False

    def close(self, remove=True):
        if not self.closed:
            # Graceful stop, but the child may already be dead (an interrupted run). Keep the write/flush
            # ISOLATED from the close: if a shared try caught the broken-pipe flush it would SKIP the
            # close, leaving the TextIOWrapper to flush again at GC during interpreter shutdown and print
            # "Exception ignored ... BrokenPipeError". So always close BOTH pipes (stdin and stdout) in
            # their own try, regardless of the flush outcome.
            try:
                self.process.stdin.write("-stay_open\nFalse\n")
                self.process.stdin.flush()
            except Exception:
                pass
            for stream in (self.process.stdin, self.process.stdout):
                try:
                    stream.close()
                except Exception:
                    pass
            try:
                self.process.wait(timeout=2)
            except Exception:
                self.process.kill()
            self.closed = True
        if remove:
            with PersistentExifToolWorker._lock:
                if self in PersistentExifToolWorker._instances:
                    PersistentExifToolWorker._instances.remove(self)

    @classmethod
    def cleanup_all(cls):
        """Close every live worker at interpreter exit (registered via atexit, like the magick pool).
        Without this, a run interrupted mid-scan (Ctrl-C) leaves exiftool `-stay_open` children whose
        stdin pipes flush on GC during shutdown, printing 'Exception ignored ... BrokenPipeError'."""
        with cls._lock:
            instances = list(cls._instances)
        for w in instances:
            try:
                w.close()
            except Exception:
                pass

    def read_metadata(self, folder_path: str) -> Dict[str, Any]:
        if self.closed:
            raise ProcessCrashedError("Worker closed")
        try:
            # We send them via stdin to the stay_open process
            for opt in EXIFTOOL_METADATA_OPTIONS:
                self.process.stdin.write(f"{opt}\n")
            self.process.stdin.write(f"{folder_path}\n-execute\n")
            self.process.stdin.flush()
        except OSError as e:
            raise ProcessCrashedError(f"Failed to write to exiftool: {e}")

        output = []
        while True:
            try:
                line = self.process.stdout.readline()
            except OSError as e:
                raise ProcessCrashedError(f"Failed to read from exiftool: {e}")

            if not line:
                raise ProcessCrashedError("Unexpected EOF from exiftool process.")
            if line.strip() == "{ready}":
                break
            output.append(line)

        full_out = "".join(output).strip()
        if not full_out:
            return {}

        try:
            data = json.loads(full_out)
            results = {}
            if isinstance(data, list):
                for item in data:
                    src = item.get("SourceFile")
                    if src:
                        results[src] = MetadataReader._parse_exiftool_item(item)
            elif isinstance(data, dict):
                 src = data.get("SourceFile")
                 if src:
                     results[src] = MetadataReader._parse_exiftool_item(data)
            return results
        except json.JSONDecodeError as e:
            # A reply that does not parse is a failed attempt, retried on a restarted worker (RUL-tool_failure_retried,
            # BLD-tool_workers) — never an empty folder, whose every file would count failed on one bad answer.
            raise ProcessCrashedError(f"exiftool's reply could not be read: {e}")


atexit.register(PersistentExifToolWorker.cleanup_all)


def kill_active_children():
    """Force-kill every live persistent worker subprocess (exiftool + magick). Used to INTERRUPT a
    running job from the console: a phase thread blocked on a worker read returns at once, so a pending
    async KeyboardInterrupt can fire and the phase unwinds exactly like a terminal Ctrl-C. Best-effort
    and idempotent; each worker's own close()/atexit cleanup still runs afterwards."""
    for cls in (PersistentExifToolWorker, PersistentMagickWorker):
        try:
            with cls._lock:
                insts = list(cls._instances)
        except Exception:
            insts = []
        for w in insts:
            try:
                w.process.kill()
            except Exception:
                pass


import threading
import queue

class ExifToolWorkerPool:
    def __init__(self, size=4):
        self.size = size
        self.workers = queue.Queue()
        self._all_workers = []
        self._lock = threading.Lock()

    def __enter__(self):
        with self._lock:
            for _ in range(self.size):
                worker = PersistentExifToolWorker()
                self._all_workers.append(worker)
                self.workers.put(worker)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.shutdown()

    def shutdown(self):
        with self._lock:
            for worker in self._all_workers:
                worker.close()
            # Empty the queue so we don't hold references
            while not self.workers.empty():
                try:
                    self.workers.get_nowait()
                except queue.Empty:
                    break

    def acquire(self, timeout=30.0) -> PersistentExifToolWorker:
        return self.workers.get(timeout=timeout)

    def release(self, worker: PersistentExifToolWorker):
        if not worker.closed:
            self.workers.put(worker)

    def replace_or_restart(self, worker: PersistentExifToolWorker) -> PersistentExifToolWorker:
        try:
            worker.restart()
            return worker
        except Exception:
            # If we cannot restart it, force close/kill it
            try:
                worker.close()
            except Exception:
                try:
                    if hasattr(worker, 'process') and worker.process:
                        worker.process.kill()
                except Exception:
                    pass

            with self._lock:
                if worker in self._all_workers:
                    self._all_workers.remove(worker)

            # The replacement worker should only be added to _all_workers after it is successfully created.
            new_worker = PersistentExifToolWorker()
            with self._lock:
                self._all_workers.append(new_worker)
            return new_worker

    def execute(self, folder_path: str, progress_coordinator=None) -> Dict[str, Any]:
        try:
            worker = self.acquire()
        except queue.Empty:
            return {"error": "extraction_failed"} # Worker queue blocked forever

        # Two attempts at the folder, so every file in it gets two, a dead worker restarted between
        # them (BLD-tool_workers, RUL-tool_failure_retried); only then are its files counted failed.
        try:
            for _attempt in range(2):
                try:
                    return worker.read_metadata(folder_path)
                except ProcessCrashedError:
                    if progress_coordinator:
                        progress_coordinator.increment("worker_crashes")
                    worker = self.replace_or_restart(worker)
                except Exception:
                    worker = self.replace_or_restart(worker)
            return {"error": "extraction_failed"}
        finally:
            if worker:
                self.release(worker)

RECORDED_TIME_TAGS = ("DateTimeOriginal", "CreateDate", "ModifyDate")


def parse_naive_time(s):
    """A metadata time ('YYYY:MM:DD HH:MM:SS', anything after ignored) as a naive datetime, or None when
    the value holds no valid time — absent, not a string, or a placeholder such as `0000:00:00 00:00:00`."""
    if not isinstance(s, str):
        return None
    try:
        return datetime.strptime(s[:19], "%Y:%m:%d %H:%M:%S")
    except ValueError:
        return None


# The groups a metadata field is taken from, in order: the first group holding the field gives its value
# (for a time field, the first holding a valid time). EXIF is the camera's own record; XMP is where other
# tools mirror it, and where a file without EXIF keeps its times; the rest hold what neither does.
METADATA_GROUP_ORDER = ("EXIF", "XMP", "MakerNotes", "IPTC", "QuickTime", "File")
# The GPS position is taken first from exiftool's Composite group where EXIF holds it, the Composite value being EXIF's
# signed by its hemisphere reference (EXIF holds it unsigned beside a separate reference tag). Elsewhere exiftool also
# derives a Composite position from QuickTime's, so without EXIF's the Composite comes after XMP's, never before
# (RUL-metadata_group_order). Each position field names the EXIF tag its Composite value is made from.
POSITION_FIELDS = {"GPSLatitude": "GPSLatitude", "GPSLongitude": "GPSLongitude", "GPSAltitude": "GPSAltitude",
                   "GPSDateTime": "GPSDateStamp"}

METADATA_FIELDS = (
    # times, uncorrected
    "DateTimeOriginal", "CreateDate", "ModifyDate",
    "SubSecTimeOriginal", "SubSecTimeDigitized", "SubSecTime",
    "OffsetTime", "OffsetTimeOriginal", "OffsetTimeDigitized", "TimeZone",
    "DateCreated", "TrackCreateDate", "TrackModifyDate", "MediaCreateDate", "MediaModifyDate",
    # camera identity
    "Make", "Model", "UniqueCameraModel", "BodySerialNumber", "CameraSerialNumber",
    "InternalSerialNumber", "SerialNumber", "OwnerName", "LensModel", "LensSerialNumber",
    # native GPS, uncorrected
    "GPSLatitude", "GPSLatitudeRef", "GPSLongitude", "GPSLongitudeRef", "GPSAltitude", "GPSAltitudeRef",
    "GPSDateStamp", "GPSTimeStamp", "GPSDateTime", "GPSProcessingMethod",
    # media facts
    "ImageWidth", "ImageHeight", "Orientation", "Rotation", "Duration",
)

# The other fields a photo records its making in, each kept from its own group as exiftool -G0 names it — not by
# the group order — so geotag knows which of them a photo holds, and rewrites to the corrected time exactly those
# (BLD-other_time_fields_read, BLD-other_time_fields_written). `-n` gives each as written: EXIF `YYYY:MM:DD HH:MM:SS`,
# XMP `YYYY:MM:DD HH:MM:SS[.ff]+HH:MM` (ISO in the file), IPTC's date `YYYY:MM:DD` and time `HH:MM:SS+HH:MM`.
OTHER_TIME_FIELDS = ("EXIF:CreateDate", "EXIF:OffsetTimeDigitized", "XMP:DateCreated", "IPTC:DateCreated",
                     "IPTC:TimeCreated")


def metadata_field(item, field, valid=None):
    """`(group, value)` of `field` in a group-qualified exiftool record: from the first group of its order
    holding it — with `valid`, the first whose value passes it, else the first holding any — or
    `(None, None)`."""
    groups = METADATA_GROUP_ORDER
    if field in POSITION_FIELDS:
        groups = (("Composite",) + groups if item.get(f"EXIF:{POSITION_FIELDS[field]}") is not None
                  else groups[:2] + ("Composite",) + groups[2:])
    held = [(g, item[f"{g}:{field}"]) for g in groups if item.get(f"{g}:{field}") is not None]
    if valid is not None:
        for g, v in held:
            if valid(v):
                return g, v
    return held[0] if held else (None, None)


def has_own_position(lat, lon):
    """Whether a latitude and longitude, as `exiftool -n` reads them, are a position of the photo's own
    (BLD-own_position_test): both present, and not both exactly 0 — what a device writes with no fix
    (RUL-null_island_is_no_position). Only exact zero: a value merely near it may be a real place."""
    if lat is None or lon is None:
        return False
    try:
        return not (float(lat) == 0 and float(lon) == 0)
    except (TypeError, ValueError):
        return True             # not a number, yet held: only the zero point is no fix


def photos_without_position(handoff, plan):
    """The photos under photos by destination that hold no position once geotag's `plan` is executed
    (BLD-no_photo_unplaced): each photo's position is the one the plan writes it (`metadata_gps_write`), none where the
    plan clears it (a `gps_marker_write` emptying `GPSLatitude`), else the one its handoff record holds — prep's reading
    of the photo — judged by the one own-position test (BLD-own_position_test), so latitude 0 and longitude 0 is none.
    A record is joined to the plan's operations by its content fingerprint, which a metadata write and geotag's rename
    leave as it was — by the path the plan was built on where it holds none, or where another record holds the same one
    (a photo copied into two destinations, which prep keeps both of). Read from the records, never by a tool run on a
    photo: finalize runs none (RUL-finalize_needs_no_metadata_tool). Their paths as the handoff records them, sorted."""
    by_dest = folder_name('photos_by_dest')
    records = []
    for rec in (handoff or {}).get("files") or []:
        if rec.get("folder_class") != by_dest or rec.get("media_class") not in ("image", "raw"):
            continue
        try:
            fp = json.loads(rec.get("content_hash")).get("value")
        except Exception:
            fp = None
        records.append((rec, fp))
    held = {}
    for _rec, fp in records:
        held[fp] = held.get(fp, 0) + 1
    written = {}                                # ("fp", fingerprint) or ("path", path) -> (lat, lon) left, or None
    for dd in ((plan or {}).get("destinations") or {}).values():
        for op in dd.get("operations") or []:
            w = op.get("writes") or {}
            if op.get("type") == "metadata_gps_write":
                pos = (w.get("GPSLatitude"), w.get("GPSLongitude"))
            elif op.get("type") == "gps_marker_write" and w.get("GPSLatitude") == "":
                pos = None
            else:
                continue
            fp = (op.get("preconditions") or {}).get("content_fingerprint")
            for key in ((("fp", fp),) if fp else ()) + (("path", op.get("relative_path")),):
                if pos is not None or key not in written:     # a position written outranks a clear
                    written[key] = pos
    out = []
    for rec, fp in records:
        rel = rec.get("relative_path")
        key = ("fp", fp) if fp and held[fp] == 1 else ("path", rel)
        if key in written:
            pos = written[key]
        else:
            try:
                parsed = json.loads((rec.get("metadata_status") or {}).get("parsed_json") or "{}")
            except ValueError:
                parsed = {}
            pos = (parsed.get("GPSLatitude"), parsed.get("GPSLongitude")) if isinstance(parsed, dict) else None
        if pos is None or not has_own_position(*pos):
            out.append(rel)
    return sorted(out)


def recorded_time(parsed):
    """A file's recorded time: `(tag, value)` of the first of RECORDED_TIME_TAGS whose value holds a valid
    time, or `(None, None)`."""
    for tag in RECORDED_TIME_TAGS:
        if parse_naive_time(parsed.get(tag)) is not None:
            return tag, parsed[tag]
    return None, None


# The method a fingerprint was taken by, recorded with it, so a value of one method is never reused or compared
# as another's. v2 (RUL-fingerprint_covers_every_frame, RUL-fingerprint_covers_every_stream): an image's covers
# every frame, a video's every stream; v1 took an image's first frame and a video's default streams only, so a v1
# value is taken again rather than reused (fingerprint_reusable, get_cached_library_fingerprint).
IMAGE_FINGERPRINT_STRATEGY = "image-content-hash-v2"   # ImageMagick signatures of the decoded pixels, every frame
VIDEO_FINGERPRINT_STRATEGY = "video-md5-v2"            # ffmpeg MD5 of every stream as stored (-map 0 -c copy)


# The camera-group key of a file whose metadata names no camera — no serial, make, model or owner: a screenshot,
# a scan, a photo a messaging app stripped. It is no camera group; geotag solves each such file on its own
# (BLD-unidentified_files).
NO_IDENTITY_KEY = "unknown"


class MetadataReader:
    # Metadata is read by the persistent-worker pool (PersistentExifToolWorker.read_metadata
    # via ExifToolWorkerPool, used by read_metadata_concurrently below). An earlier one-shot
    # MetadataReader.read_metadata predated the concurrent pool and had no remaining caller;
    # it was removed. _parse_exiftool_item (shared with the live worker) stays.
    @staticmethod
    def _parse_exiftool_item(item: Dict[str, Any]) -> Dict[str, Any]:
        """The fields prep keeps of a file, from exiftool's group-qualified record: each from the first
        group of its order (`metadata_field`), a time field from the first holding a valid time — the same
        field in the next group before the next field (BLD-metadata_extraction)."""
        parsed, groups = {}, {}
        for field in METADATA_FIELDS:
            valid = (lambda v: parse_naive_time(v) is not None) if field in RECORDED_TIME_TAGS else None
            groups[field], parsed[field] = metadata_field(item, field, valid)
        for field in OTHER_TIME_FIELDS:
            parsed[field] = item.get(field)

        # Build group_key for camera identity grouping based on standard elements
        ident_parts = []
        for k in CAMERA_IDENTITY_FIELDS:
            v = parsed.get(k)
            if v is not None:
                ident_parts.append(str(v).strip())
        # A key of empty parts alone — every identity field the file holds blank — names no camera, as a file
        # holding none of them does (BLD-camera_identity_values).
        parsed["camera_group_key"] = "|".join(ident_parts) if any(ident_parts) else NO_IDENTITY_KEY

        # Passive boolean helper checks

        # Determine extraction_status for extracted_ok vs extracted_empty
        if parsed.get("DateTimeOriginal") or parsed.get("CreateDate") or parsed.get("ModifyDate") or parsed.get("Make") or parsed.get("Model"):
            parsed["extraction_status"] = "extracted_ok"
        else:
            parsed["extraction_status"] = "extracted_empty"

        parsed["has_native_gps"] = has_own_position(parsed.get("GPSLatitude"), parsed.get("GPSLongitude"))
        parsed["has_timestamp"] = recorded_time(parsed)[0] is not None

        # Timestamp provenance: the first field holding a valid time, not merely the first present, named
        # with the group it was taken from.
        tag, value = recorded_time(parsed)
        parsed["selected_source_naive_timestamp"] = value
        parsed["selected_source_timestamp_tag"] = f"{groups[tag]}:{tag}" if tag else None

        return parsed

    @classmethod
    def read_metadata_concurrently(cls, folders: List[str], max_workers: int = 4, progress_coordinator=None) -> tuple[Dict[str, Any], set[str]]:
        results = {}
        failed_folders = set()
        with ExifToolWorkerPool(size=max_workers) as pool:
            with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
                future_to_folder = {executor.submit(pool.execute, f, progress_coordinator): f for f in folders}
                try:
                    for future in concurrent.futures.as_completed(future_to_folder):
                        folder = future_to_folder[future]
                        try:
                            data = future.result()
                            if "error" in data:
                                failed_folders.add(folder)
                            else:
                                results.update(data)
                        except ProcessCrashedError:
                            if progress_coordinator:
                                progress_coordinator.increment("worker_crashes")
                            failed_folders.add(folder)
                        except Exception as exc:
                            failed_folders.add(folder)
                            print(f"Folder {folder} generated an exception: {exc}")
                        if progress_coordinator:
                            progress_coordinator.increment("metadata_extracted")
                            progress_coordinator.increment_completed()
                except KeyboardInterrupt:
                    # Ctrl-C: cancel pending extractions instead of letting the `with` exit drain
                    # them. The ExifToolWorkerPool's __exit__ then closes/kills the worker processes.
                    executor.shutdown(wait=False, cancel_futures=True)
                    raise

        # Sort results by key deterministically
        return {k: results[k] for k in sorted(results.keys())}, failed_folders


def is_metadata_cache_fresh(file_record: dict, metadata_record: dict, current_metadata_context: dict) -> bool:
    if not metadata_record:
        return False

    # Check if relative_path matches (if available in both)
    if metadata_record.get('relative_path') and file_record.get('relative_path'):
        if metadata_record['relative_path'] != file_record['relative_path']:
            return False

    if metadata_record.get('size') != file_record.get('size'):
        return False
    if metadata_record.get('mtime_ns') != file_record.get('mtime_ns'):
        return False

    # Check content_hash if available in file_record
    file_hash = file_record.get('content_hash')
    if file_hash:
        if metadata_record.get('content_hash') != file_hash:
            return False

    # Check context dependencies
    if metadata_record.get('extractor') != current_metadata_context.get('extractor'):
        return False
    if metadata_record.get('extractor_version') != current_metadata_context.get('extractor_version'):
        return False
    if metadata_record.get('field_set_version') != current_metadata_context.get('field_set_version'):
        return False
    if metadata_record.get('extraction_options_fingerprint') != current_metadata_context.get('extraction_options_fingerprint'):
        return False
    if metadata_record.get('metadata_schema_version') != current_metadata_context.get('metadata_schema_version'):
        return False
    if metadata_record.get('camera_group_key_version') != current_metadata_context.get('camera_group_key_version'):
        return False

    return True



import sys
import threading
import time

class ProgressCoordinator:
    """Back-compat adapter over the reporting seam (cartographer/reporting.py).

    Preserves the historical imperative API (start_phase / increment / increment_completed /
    set_detail / finish_phase / print_summary) used across the phase modules, but **emits structured
    events to the active Reporter** instead of printing directly. All rendering now lives in
    ``TtySink``, which reproduces this class's former output byte-for-byte. New code should prefer
    ``Reporter.progress()`` / ``track()`` (see docs/design/web-console.md); this adapter exists so the
    existing call sites keep working unchanged while output flows through the one seam.
    """

    def __init__(self, quiet=None):
        # Retained only for back-compat reads (e.g. the summary's progress_mode). Rendering quiet now
        # lives in the TtySink (which derives it from the same sys.stderr.isatty()).
        self.is_tty = sys.stderr.isatty()
        self.quiet = (not self.is_tty) if quiet is None else bool(quiet)
        self.counters = {}
        self._lock = threading.Lock()
        self._task_id = None
        self._label = ""
        self._total = 0
        self._completed = 0
        self._detail = ""

    @staticmethod
    def _reporter():
        from .reporting import get_reporter
        return get_reporter()

    def start_phase(self, phase_name: str, total_items: int = 0):
        from .reporting import ProgressEvent, START
        self._label = phase_name
        self._total = total_items
        self._completed = 0
        self._detail = ""
        self._task_id = self._reporter()._next_task_id()
        self._reporter().emit(ProgressEvent(self._task_id, phase_name, START, 0, total_items or None))

    def increment(self, counter_name: str, amount: int = 1):
        with self._lock:
            self.counters[counter_name] = self.counters.get(counter_name, 0) + amount

    def increment_completed(self, amount: int = 1):
        from .reporting import ProgressEvent, UPDATE
        self._completed += amount
        self._reporter().emit(ProgressEvent(self._task_id, self._label, UPDATE, self._completed,
                                            self._total or None, self._detail, force=False))

    def set_detail(self, detail: str = ""):
        """Set the per-item label shown on the progress line (e.g. the destination being worked on)
        and render it immediately, so a long single item announces itself before its work begins."""
        from .reporting import ProgressEvent, UPDATE
        self._detail = detail or ""
        self._reporter().emit(ProgressEvent(self._task_id, self._label, UPDATE, self._completed,
                                            self._total or None, self._detail, force=True))

    def finish_phase(self):
        from .reporting import ProgressEvent, FINISH
        self._reporter().emit(ProgressEvent(self._task_id or "t0", self._label, FINISH,
                                            self._completed, self._total or None, self._detail))

    def print_summary(self, plan_summary=None):
        # The run summary is a deliverable (RUL-prep_run_summarised), not transient progress, so it prints
        # even when live progress is quiet/redirected. The TtySink owns the rendering (report path,
        # quiet-suppressed flat fallback) — identical to the former in-class logic.
        from .reporting import SummaryEvent
        report = (plan_summary or {}).get("report")
        self._reporter().emit(SummaryEvent(report=report, plan_summary=plan_summary,
                                           counters=dict(self.counters)))


# ============================================================================
# Shared workspace infrastructure (extracted from photos-1-prep so geotag
# can import it too). The DB and lock are phase-neutral: prep and geotag
# share one photos-00-ingest.db and one whole-run lock (RUL-one_workspace_lock, BLD-workspace_database).
# ============================================================================

# SQLite cache schema version and content-hash scheme version, recorded in the cache `meta`
# table, the journal, and the handoff depends_on so a stale/foreign cache or journal is
# detectable downstream (BLD-cache_versions). The per-hash engine binding (e.g. ImageMagick
# version) is carried separately in each content hash's engine_version.
CACHE_SCHEMA_VERSION = 4   # 2: file_cache without the byte-hash column; 3: metadata_cache without the raw payload;
                           # 4: file_cache without absolute_path
FINGERPRINT_ALGORITHM_VERSION = "2"   # 2: every frame of an image, every stream of a video


def cache_schema_mismatch(cache) -> Optional[str]:
    """The stop for a workspace database whose recorded schema version is not this build's: prep never
    migrates one. None when it matches, or when the database records none (it is new)."""
    recorded = cache.get_meta("cache_schema_version")
    if recorded is None or recorded == str(CACHE_SCHEMA_VERSION):
        return None
    return (f"The workspace database records schema version {recorded}; this build uses "
            f"{CACHE_SCHEMA_VERSION}. Prep does not migrate a database: plan in a fresh workspace.")


def fingerprint_valid(content_hash_json) -> bool:
    """Whether a recorded fingerprint is a valid one — not a failure, and readable."""
    try:
        return json.loads(content_hash_json).get("status") == "valid"
    except (TypeError, ValueError, AttributeError):
        return False


def fingerprint_reusable(content_hash_json, media_class, current_magick_version) -> bool:
    """Whether a cached fingerprint can be reused: a valid one, taken by the method this build uses for
    its class — the same strategy, and for a photo the same, known ImageMagick version. A fingerprint that
    records no ImageMagick version, or one that could not be read, is not reusable, and a failed one never is: the failure may have
    been the machine's (a tool missing, a decode crashing), so every run takes it again
    (RUL-failed_fingerprint_retried)."""
    if not fingerprint_valid(content_hash_json):
        return False
    ch = json.loads(content_hash_json)
    if media_class in ("image", "raw"):
        return (ch.get("strategy") == IMAGE_FINGERPRINT_STRATEGY
                and known_engine_version(ch.get("engine_version")) and ch.get("engine_version") == current_magick_version)
    if media_class == "video":
        return ch.get("strategy") == VIDEO_FINGERPRINT_STRATEGY
    return True

# --- Atomic no-clobber move (BLD-no_clobber_rename) ---------------------------
# No-clobber is enforced at plan time (the clobber simulation) AND here at execution
# time, atomically, so a destination that appears between validation and the move (or a
# clobber planning somehow missed) can never overwrite an irreplaceable original.
_RENAMEAT2 = None            # cached libc.renameat2, or False if unavailable
_AT_FDCWD = -100
_RENAME_NOREPLACE = 1

def _get_renameat2():
    global _RENAMEAT2
    if _RENAMEAT2 is None:
        try:
            libc = ctypes.CDLL(None, use_errno=True)
            fn = libc.renameat2
            fn.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
            fn.restype = ctypes.c_int
            _RENAMEAT2 = fn
        except (OSError, AttributeError):
            _RENAMEAT2 = False
    return _RENAMEAT2

def _move_link_unlink(src: str, dest: str):
    """Portable same-filesystem no-clobber move: hardlink (fails if dest exists, never
    overwrites) then unlink the source. Fallback when renameat2 is unavailable."""
    os.link(src, dest)   # raises FileExistsError if dest exists; OSError(EXDEV) across filesystems
    os.unlink(src)

def _rename_no_clobber_same_fs(src: str, dest: str):
    """Atomic SAME-filesystem no-clobber rename: renameat2(RENAME_NOREPLACE) as a single race-free
    syscall, else a portable hardlink+unlink. Raises FileExistsError if dest exists and OSError(EXDEV)
    if src and dest are on different filesystems — the caller (_move_no_clobber) handles EXDEV. There
    is deliberately NO cross-fs fallback here, so the cross-fs path can reuse it without recursing."""
    fn = _get_renameat2()
    if fn:
        res = fn(_AT_FDCWD, os.fsencode(src), _AT_FDCWD, os.fsencode(dest), _RENAME_NOREPLACE)
        if res == 0:
            return
        eno = ctypes.get_errno()
        if eno == errno.EEXIST:
            raise FileExistsError(f"Destination exists: {dest}")
        if eno not in (errno.ENOSYS, errno.EINVAL, errno.ENOTSUP):
            raise OSError(eno, os.strerror(eno), dest)   # EXDEV lands here for the caller to handle
        # renameat2 not supported on this kernel/fs — fall through to the hardlink fallback.
    _move_link_unlink(src, dest)                         # raises FileExistsError / OSError(EXDEV)

# Recognizable, deterministic prefix/suffix for the cross-fs copy temp (BLD-cross_fs_temp). A
# crash mid-copy leaves a `<prefix>*<suffix>` orphan in the DESTINATION dir; because merge holds the
# library lock (only one merge per library at a time), merge can safely sweep these on the next run.
XDEV_TMP_PREFIX = ".tmp-xdev-"
XDEV_TMP_SUFFIX = ".part"


def _same_bytes(a: str, b: str, chunk: int = 1 << 20) -> bool:
    """True iff the two files hold the same bytes: the same size, then compared chunk by chunk."""
    if os.path.getsize(a) != os.path.getsize(b):
        return False
    with open(a, "rb") as fa, open(b, "rb") as fb:
        while True:
            x, y = fa.read(chunk), fb.read(chunk)
            if x != y:
                return False
            if not x:
                return True


def fingerprint_method_blocker(handoff: dict) -> list:
    """[] when the handoff's fingerprints were taken by this build's method, else one blocker
    (RUL-fingerprint_method_is_the_builds). Geotag and merge compare the handoff's fingerprints with ones they take
    themselves; a value of another method differs for the same file — or, worse, agrees for different ones — so a
    handoff of another method is never compared against: prep takes them again."""
    recorded = (((handoff or {}).get("depends_on") or {}).get("cache") or {}).get("fingerprint_algorithm_version")
    if str(recorded) == str(FINGERPRINT_ALGORITHM_VERSION):
        return []
    return [f"The prep handoff's fingerprints were taken by another method (version {recorded!r}) than this "
            f"build's ({FINGERPRINT_ALGORITHM_VERSION!r}), and the two cannot be compared. Run prep again — "
            "`photos-cartographer prep plan` then `photos-cartographer prep execute` — so every fingerprint is "
            "taken afresh, then geotag again."]


def links_under(ws: str, folder: str) -> list:
    """Every symbolic link, to a file or a folder, anywhere under the managed folder `folder` of workspace `ws`, as
    workspace-relative paths, sorted (RUL-geotag_merge_check_links). Nothing is followed and no file is read."""
    base = os.path.join(ws, folder)
    found = []
    if not os.path.isdir(base):
        return found
    for root, dirs, files in os.walk(base):
        for n in list(dirs) + files:
            p = os.path.join(root, n)
            if os.path.islink(p):
                found.append(os.path.relpath(p, ws))
    return sorted(found)


def replace_durably(tmp: str, path: str):
    """Put the fully written `tmp` in `path`'s place so that a power cut at any moment leaves the earlier file or
    the whole new one (RUL-rewrite_in_place_atomic): the new bytes are synced to disk BEFORE the rename — a rename
    on disk ahead of its data is how a file comes back empty — and the folder after it."""
    fd = os.open(tmp, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    os.replace(tmp, path)
    _fsync_dir(os.path.dirname(path) or ".")


def _fsync_dir(path: str):
    """Flush a directory's entries to disk, so a rename or creation in it survives a power cut."""
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _move_cross_fs_no_clobber(src: str, dest: str):
    """Cross-filesystem no-clobber move (BLD-cross_fs_temp, BLD-merge_move) — the fallback when a plain
    move cannot cross filesystems (EXDEV). Copy src to a temporary name on the DESTINATION filesystem,
    check it holds src's very bytes, fsync it, atomically rename it into the final target (failing if
    the target exists — no clobber), fsync the destination folder so the rename is on disk, then remove
    the source LAST. A crash or power cut leaves the source intact (plus at most a discardable temp),
    never a half-copied file under the final name, never an overwrite, never the photo in neither place.

    The check is byte for byte, not by the content fingerprint: that reads the decoded image and is
    blind to metadata by design, where geotag has just written the position and the corrected times."""
    dest_dir = os.path.dirname(dest) or "."
    fd, tmp = tempfile.mkstemp(dir=dest_dir, prefix=XDEV_TMP_PREFIX, suffix=XDEV_TMP_SUFFIX)
    os.close(fd)
    try:
        shutil.copyfile(src, tmp)                       # contents
        try:
            shutil.copystat(src, tmp)                   # best-effort mtime/mode
        except OSError:
            pass
        if not _same_bytes(src, tmp):
            raise OSError(errno.EIO, "cross-filesystem copy differs from its source", src)
        dfd = os.open(tmp, os.O_RDONLY)                 # durable before we expose it under the final name
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)
        _rename_no_clobber_same_fs(tmp, dest)           # tmp & dest share dest's fs -> no recursion
        tmp = None                                      # consumed by the rename
    finally:
        if tmp is not None and os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
    _fsync_dir(dest_dir)                                # the rename on disk before the source goes
    os.unlink(src)                                      # remove the source LAST (crash-safe)

def name_taken_ignoring_case(dest: str, src: str = None):
    """The path of an entry in `dest`'s folder whose name is `dest`'s, compared without regard to case — `src`, the
    file being moved there, aside — or None where the name is free (RUL-target_free_ignores_case, on every
    filesystem). A folder that does not exist yet holds nothing; one that cannot be listed is not found free
    (RUL-unchecked_counts_as_changed): its own path is returned."""
    folder, name = os.path.split(dest)
    low = name.lower()
    try:
        entries = os.listdir(folder or ".")
    except FileNotFoundError:
        return None
    except OSError:
        return folder
    for e in entries:
        if e.lower() != low:
            continue
        p = os.path.join(folder, e)
        try:
            if src is not None and os.path.samefile(p, src):
                continue
        except OSError:
            pass
        return p
    return None


def _move_no_clobber(src: str, dest: str, cross_fs=False):
    """Move src -> dest, failing (FileExistsError) instead of overwriting an existing destination.
    Primary path is an atomic same-filesystem MOVE (_rename_no_clobber_same_fs). Only a caller that
    passes `cross_fs=True` — merge, whose library may be on another volume — falls back to the cross-fs
    copy-then-remove workaround (BLD-cross_fs_merge_only) when the move cannot cross filesystems (EXDEV).
    A workspace lies on one filesystem (checked every run, `workspace_volume_breaks`), so prep and geotag
    never cross one: for them EXDEV is raised like any other failure, never turned into a copy.
"""
    try:
        _rename_no_clobber_same_fs(src, dest)
    except OSError as e:
        if cross_fs and e.errno == errno.EXDEV:         # merge crossing into the library's volume
            _move_cross_fs_no_clobber(src, dest)
        else:
            raise                                       # incl. FileExistsError (EEXIST): no-clobber


def _dev_of(path: str) -> int:
    """The filesystem (device) a path itself lies on, links not followed."""
    return os.lstat(path).st_dev


def workspace_volume_breaks(workspace_root: str, unlisted: list = None) -> list:
    """Workspace-relative folders that lie on another filesystem than the workspace root
    (BLD-workspace_one_filesystem): a workspace must lie on one filesystem, so every move within it is one rename. Walks
    every folder — the control directory and the quarantine included — without following links, and
    does not descend into a folder found elsewhere. Sorted; empty when the workspace is whole. A folder the walk cannot
    list is added to `unlisted` (workspace-relative): what lies below it is unchecked, never taken for one filesystem
    (RUL-workspace_one_filesystem, RUL-unchecked_counts_as_changed)."""
    root_dev = _dev_of(workspace_root)
    breaks = []

    def cannot_list(e):
        if not isinstance(e, FileNotFoundError) and unlisted is not None:   # vanished mid-walk: nothing lies there
            unlisted.append(os.path.relpath(e.filename, workspace_root) if e.filename else ".")
    for dirpath, dirnames, _files in os.walk(workspace_root, onerror=cannot_list):
        keep = []
        for d in sorted(dirnames):
            p = os.path.join(dirpath, d)
            try:
                dev = _dev_of(p)
            except OSError:
                continue                                # vanished mid-walk: nothing lies there
            if dev != root_dev:
                breaks.append(os.path.relpath(p, workspace_root))
            else:
                keep.append(d)
        dirnames[:] = keep
    return sorted(breaks)


def workspace_volume_error(workspace_root: str):
    """The message stopping a run on a workspace that spans filesystems, or holding a folder that cannot be listed — so
    whether it does cannot be told —, or None when it lies on one."""
    unlisted = []
    breaks = workspace_volume_breaks(workspace_root, unlisted)
    if unlisted:
        shown = ", ".join(f"{u}/" for u in sorted(unlisted)[:5]) + \
            (f" and {len(unlisted) - 5} more" if len(unlisted) > 5 else "")
        return (f"The workspace holds a folder that cannot be listed: {shown}. Whether it lies on one filesystem "
                "cannot be told; make the folder readable and re-run. Nothing was touched.")
    if not breaks:
        return None
    shown = ", ".join(f"{b}/" for b in breaks[:5]) + (f" and {len(breaks) - 5} more" if len(breaks) > 5 else "")
    return (f"The workspace spans more than one filesystem: {shown} lies on another volume than the "
            f"workspace root. A workspace must lie on one filesystem; move it onto one and re-run. "
            f"Nothing was touched.")


# The filesystem types known to be local (BLD-local_filesystem_types): the machine's own disks, or its memory.
# `overlay` is a local union of local filesystems — what a container's root, and many CI runners', is made of.
# Anything else — nfs, cifs/smb3, 9p, virtiofs, every fuse.* (sshfs among them), vfat/exfat/ntfs — is refused.
LOCAL_FILESYSTEM_TYPES = frozenset({
    "ext2", "ext3", "ext4", "xfs", "btrfs", "zfs", "f2fs", "bcachefs", "jfs", "reiserfs", "nilfs2",
    "tmpfs", "ramfs", "overlay",
})
MOUNT_TABLES = ("/proc/self/mountinfo", "/proc/mounts")


def _unescape_mount_field(s: str) -> str:
    """A mount table's field with its octal escapes (`\\040` for a space) decoded."""
    return re.sub(r"\\([0-7]{3})", lambda m: chr(int(m.group(1), 8)), s)


def _mount_table():
    """[(mount point, filesystem type)] in the order the system lists them, from /proc/self/mountinfo or else
    /proc/mounts; None where neither can be read — a system that is not Linux."""
    for path in MOUNT_TABLES:
        try:
            with open(path, encoding="utf-8", errors="surrogateescape") as f:
                lines = f.read().splitlines()
        except OSError:
            continue
        table = []
        for line in lines:
            if path.endswith("mountinfo"):
                head, sep, tail = line.partition(" - ")
                fields, rest = head.split(), tail.split()
                if sep and len(fields) >= 5 and rest:
                    table.append((_unescape_mount_field(fields[4]), rest[0]))
            else:
                fields = line.split()
                if len(fields) >= 3:
                    table.append((_unescape_mount_field(fields[1]), fields[2]))
        return table
    return None


def filesystem_type(path: str):
    """The type of the filesystem `path` lies on: of the mount whose point is the longest prefix of the path's real
    location, the later listed of two at one point (it covers the earlier). None where it cannot be told."""
    table = _mount_table()
    if not table:
        return None
    real = os.path.realpath(path)
    best, best_len = None, -1
    for point, fstype in table:
        p = point.rstrip("/") or "/"
        if p == "/" or real == p or real.startswith(p + "/"):
            if len(p) >= best_len:
                best, best_len = fstype, len(p)
    return best


def local_filesystem_error(ws: str):
    """The message stopping a run on a workspace not on a local filesystem (RUL-workspace_local_filesystem), naming
    its type; None when it is local. A system whose mount table cannot be read cannot tell, and is refused."""
    fstype = filesystem_type(ws)
    if fstype is None:
        return ("Cannot tell what filesystem the workspace lies on — there is no mount table to read "
                f"({' or '.join(MOUNT_TABLES)}); cartographer runs on Linux. Nothing was touched.")
    if fstype in LOCAL_FILESYSTEM_TYPES:
        return None
    return (f"The workspace lies on a {fstype} filesystem, which is not known to be local. A workspace must lie on "
            f"a local filesystem ({', '.join(sorted(LOCAL_FILESYSTEM_TYPES))}); move it onto one and re-run. "
            "Nothing was touched.")


# What a filesystem must do (RUL-filesystem_agnostic), each tried on a scratch file (BLD-filesystem_trial).
FS_LOCKS = "file locks"
FS_ATOMIC_RENAME = "a rename that is atomic"
FS_NO_CLOBBER_MOVE = "a move that fails where its target exists"
FS_FILE_SYNC = "syncing a file to disk"
FS_FOLDER_SYNC = "syncing a folder to disk"
WORKSPACE_FS_REQUIREMENTS = (FS_LOCKS, FS_ATOMIC_RENAME, FS_NO_CLOBBER_MOVE, FS_FILE_SYNC, FS_FOLDER_SYNC)
LIBRARY_FS_REQUIREMENTS = (FS_LOCKS, FS_NO_CLOBBER_MOVE, FS_FILE_SYNC, FS_FOLDER_SYNC)
FS_TRIAL_PREFIX = ".photos-fs-trial-"


def _scratch(d: str, name: str, data: bytes) -> str:
    p = os.path.join(d, name)
    with open(p, "wb") as f:
        f.write(data)
    return p


def _try_locks(d: str) -> bool:
    """An exclusive lock, as the workspace's and the library's are taken, can be taken and let go."""
    fd = os.open(os.path.join(d, "lock"), os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)
    return True


def _try_atomic_rename(d: str) -> bool:
    """A rename onto a taken name replaces it whole."""
    a, b = _scratch(d, "rename-a", b"new"), _scratch(d, "rename-b", b"old")
    os.replace(a, b)
    with open(b, "rb") as f:
        return f.read() == b"new" and not os.path.exists(a)


def _try_no_clobber_move(d: str) -> bool:
    """The move every placement makes refuses a taken name, leaving both files as they were, and moves to a free
    one."""
    src, taken = _scratch(d, "move-src", b"src"), _scratch(d, "move-taken", b"taken")
    try:
        _rename_no_clobber_same_fs(src, taken)
    except FileExistsError:
        pass
    else:
        return False
    with open(taken, "rb") as f:
        if f.read() != b"taken" or not os.path.exists(src):
            return False
    free = os.path.join(d, "move-free")
    _rename_no_clobber_same_fs(src, free)
    return os.path.exists(free) and not os.path.exists(src)


def _try_file_sync(d: str) -> bool:
    fd = os.open(_scratch(d, "sync", b"sync"), os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return True


def _try_folder_sync(d: str) -> bool:
    _fsync_dir(d)
    return True


_FS_TRIALS = {FS_LOCKS: _try_locks, FS_ATOMIC_RENAME: _try_atomic_rename, FS_NO_CLOBBER_MOVE: _try_no_clobber_move,
              FS_FILE_SYNC: _try_file_sync, FS_FOLDER_SYNC: _try_folder_sync}


def filesystem_lacks(folder: str, requirements):
    """The first of `requirements` the filesystem `folder` lies on fails at, tried in order on scratch files in a
    folder of their own made in `folder` and removed after, `folder`'s modification time put back as it was, so the
    trial leaves nothing behind (RUL-filesystem_trial_leaves_nothing); None when it does every one."""
    try:
        st = os.stat(folder)
        d = tempfile.mkdtemp(prefix=FS_TRIAL_PREFIX, dir=folder)
    except OSError:
        return "creating a file"
    try:
        for req in requirements:
            try:
                if not _FS_TRIALS[req](d):
                    return req
            except OSError:
                return req
        return None
    finally:
        shutil.rmtree(d, ignore_errors=True)
        try:
            os.utime(folder, ns=(st.st_atime_ns, st.st_mtime_ns))
        except OSError:
            pass


def workspace_filesystem_error(ws: str):
    """The message stopping a run whose workspace's filesystem cannot hold one, or None: the filesystem local
    (RUL-local_filesystem_checked_first), then each requirement tried in the control directory — in the workspace
    itself on a first prep run, before the control directory is made (RUL-filesystem_requirements_tried)."""
    err = local_filesystem_error(ws)
    if err:
        return err
    cd = control_dir(ws)
    lacks = filesystem_lacks(cd if os.path.isdir(cd) else ws, WORKSPACE_FS_REQUIREMENTS)
    if lacks:
        return (f"The workspace's filesystem fails at {lacks}, which cartographer needs of it. Move the workspace "
                "onto a filesystem that does it and re-run. Nothing was touched.")
    return None


def library_filesystem_error(library_root: str):
    """The message stopping merge on a library whose filesystem fails at a requirement, tried in the library
    (RUL-library_requirements_tried), or None. Its type is not checked: a library may lie on a network filesystem."""
    lacks = filesystem_lacks(library_root, LIBRARY_FS_REQUIREMENTS)
    if lacks:
        return (f"The library's filesystem ({library_root}) fails at {lacks}, which merge needs of it. Nothing was "
                "merged.")
    return None

class PlanFingerprintMemo:
    """Plan-time decode memo (BLD-plan_memo): the fingerprint + metadata prep observed for a file at a
    given path, remembered across planning runs so a re-plan does not decode the same unchanged bytes
    twice.

    Why it exists: cache rows are written by EXECUTE only — planning never mutates the workspace cache
    (RUL-planning_writes_only_its_records), and `plan` enforces that by opening it read-only. A plan
    that is never executed therefore used to discard every fingerprint it computed, so the next plan
    re-decoded the entire workspace. On a real library that is hours of ImageMagick/ffmpeg work thrown
    away because the operator re-planned before executing (a config edit, a corrected folder, an interrupted run).

    Why it does not weaken the rule: the memo lives in its own database file (`plan_memo_db_path`), so
    the workspace cache stays read-only during planning and keeps its single meaning — the state of the
    EXECUTED workspace. A memo row makes no claim about what prep has done: it says only "at this path,
    a file of this size and mtime fingerprinted to this value". It is consulted only when the cache
    misses, and only through the same size/mtime/engine/field-set freshness checks a cache row faces, so
    a stale row is rejected exactly as a stale cache row is. Deleting the file is always safe.

    The (path, size, mtime_ns) key inherits the workspace cache's own identity assumption: a different
    file that lands at the same path with a byte-identical size AND nanosecond-identical mtime would be
    mistaken for the original. That is the pre-existing risk model of `file_cache`, not a new one."""

    def __init__(self, workspace_root: str, in_memory: bool = False):
        self.db_path = ":memory:" if in_memory else plan_memo_db_path(workspace_root)
        if not in_memory:
            ensure_control_dir(workspace_root)
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        with self.conn:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS plan_fingerprint_memo (
                    relative_path TEXT PRIMARY KEY,
                    size INTEGER,
                    mtime_ns INTEGER,
                    record_json TEXT
                )
            """)

    def load(self) -> Dict[str, dict]:
        """Every memo row as {relative_path: record}, where a record is the observed file dict (the same
        shape prep hands to `WorkspaceCache.upsert_file`, `metadata` sub-dict included). A row whose JSON
        no longer parses is dropped rather than raised on — the memo is disposable by design."""
        with self._lock:
            cur = self.conn.cursor()
            try:
                cur.execute("SELECT relative_path, size, mtime_ns, record_json FROM plan_fingerprint_memo")
                rows = cur.fetchall()
            except sqlite3.DatabaseError:
                return {}
        out = {}
        for row in rows:
            try:
                rec = json.loads(row["record_json"])
            except Exception:
                continue
            if isinstance(rec, dict) and rec.get("size") == row["size"] and rec.get("mtime_ns") == row["mtime_ns"]:
                out[row["relative_path"]] = rec
        return out

    def replace_all(self, records: List[dict]) -> int:
        """Record this run's observations and drop every path not observed, so the memo tracks the
        workspace instead of growing forever. Returns the number of rows written.

        Only COMPLETE observations are stored — a content fingerprint AND a metadata record. Non-media
        has no decode to save, and a file whose metadata extraction failed could never satisfy the reuse
        gate anyway (freshness is all-or-nothing), so storing it would buy nothing while relabelling its
        re-hash reason from `new` to `metadata-stale`. Skipping it keeps the memo to rows that can
        actually be reused."""
        rows = []
        for rec in records:
            if not rec or not rec.get("relative_path") or not fingerprint_valid(rec.get("content_hash")):
                continue                     # a failed fingerprint is never reused, so never kept
            if not rec.get("metadata"):
                continue
            rows.append({"relative_path": rec["relative_path"], "size": rec.get("size"),
                         "mtime_ns": rec.get("mtime_ns"), "record_json": json.dumps(rec, sort_keys=True)})
        with self._lock, self.conn:
            self.conn.execute("DELETE FROM plan_fingerprint_memo")
            self.conn.executemany("""
                INSERT INTO plan_fingerprint_memo (relative_path, size, mtime_ns, record_json)
                VALUES (:relative_path, :size, :mtime_ns, :record_json)
            """, rows)
        return len(rows)

    def close(self):
        self.conn.close()


class WorkspaceCache:
    """
    SQLite accelerator cache for inventory, metadata, and hashes.
    """
    def __init__(self, workspace_root: str, db_name: str = None, in_memory: bool = False, read_only: bool = False):
        from .photos_utils import db_path as _db_path
        self.in_memory = in_memory
        self.read_only = read_only
        self.db_path = os.path.join(workspace_root, db_name) if db_name else _db_path(workspace_root)

        if in_memory:
            self.conn = sqlite3.connect(":memory:", check_same_thread=False)
            self._init_db()
        else:
            if read_only:
                if not os.path.exists(self.db_path):
                    # Connect to in-memory as a dummy fallback if it doesn't exist to prevent creating a file
                    self.conn = sqlite3.connect(":memory:", check_same_thread=False)
                    self._init_db()
                else:
                    self.conn = sqlite3.connect(f"file:{self.db_path}?mode=ro", uri=True, check_same_thread=False)
            else:
                from .photos_utils import ensure_control_dir
                ensure_control_dir(workspace_root)
                self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
                self._init_db()

        self.conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        self._batch_depth = 0  # >0 while inside transaction(): defer commits to one batch

    def _init_db(self):
        with self.conn:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS file_cache (
                    relative_path TEXT PRIMARY KEY,
                    size INTEGER,
                    mtime_ns INTEGER,
                    inode INTEGER,
                    media_class TEXT,
                    content_hash TEXT,
                    last_seen_ns INTEGER
                )
            """)
            self.conn.execute("CREATE INDEX IF NOT EXISTS idx_content_hash ON file_cache(content_hash)")

            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS metadata_cache (
                    relative_path TEXT PRIMARY KEY,
                    size INTEGER,
                    mtime_ns INTEGER,
                    content_hash TEXT,
                    extractor TEXT,
                    extractor_version TEXT,
                    field_set_version INTEGER,
                    extraction_options_fingerprint TEXT,
                    metadata_schema_version INTEGER,
                    camera_group_key_version INTEGER,
                    camera_group_key TEXT,
                    has_native_gps INTEGER,
                    has_timestamp INTEGER,
                    parsed_json TEXT,
                    extraction_status TEXT,
                    extraction_error TEXT,
                    FOREIGN KEY(relative_path) REFERENCES file_cache(relative_path) ON DELETE CASCADE
                )
            """)

            # Cache identity/version row (BLD-cache_versions): seeded at creation; prep's execute rewrites the
            # fingerprint-algorithm version, and prep's plan stops on a schema version not this build's.
            self.conn.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT)")
            self.conn.execute("INSERT OR IGNORE INTO meta (key, value) VALUES (?, ?)",
                              ("cache_schema_version", str(CACHE_SCHEMA_VERSION)))
            self.conn.execute("INSERT OR IGNORE INTO meta (key, value) VALUES (?, ?)",
                              ("fingerprint_algorithm_version", FINGERPRINT_ALGORITHM_VERSION))

            # The state the last execution left the workspace's files in (BLD-workspace_record): every execution
            # rewrites it whole at its end, and every checking command compares the files with it first. Its own
            # table, apart from file_cache: that one is prep's, of the files prep fingerprinted and as it found them;
            # this one is of every file the check covers, as the last execution of any phase left it.
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS workspace_record (
                    relative_path TEXT PRIMARY KEY,
                    size INTEGER,
                    mtime_ns INTEGER,
                    inode INTEGER,
                    fingerprint TEXT
                )
            """)

            # Library-file fingerprint cache (BLD-library_file_fingerprinted). The permanent
            # library has no database of its own; when merge fingerprints a resident library file to
            # resolve a collision, it caches the result HERE in the workspace DB, keyed by absolute
            # library path + size + mtime_ns, so the same unchanged library file is fingerprinted at
            # most once per run and across re-runs. Consumed by the merge phase only.
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS library_fingerprint_cache (
                    library_path TEXT PRIMARY KEY,
                    size INTEGER,
                    mtime_ns INTEGER,
                    fingerprint_value TEXT,
                    fingerprint_strategy TEXT,
                    engine_version TEXT
                )
            """)

    def set_meta(self, key: str, value: str):
        with self._write_ctx():
            self.conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (key, value))

    def get_meta(self, key: str) -> Optional[str]:
        with self._lock:
            cur = self.conn.cursor()
            cur.execute("SELECT value FROM meta WHERE key = ?", (key,))
            row = cur.fetchone()
            return row[0] if row else None

    def get_all_files(self) -> Dict[str, dict]:
        with self._lock:
            cur = self.conn.cursor()
            cur.execute("SELECT * FROM file_cache")
            return {row['relative_path']: dict(row) for row in cur.fetchall()}

    def get_all_metadata(self) -> Dict[str, dict]:
        with self._lock:
            cur = self.conn.cursor()
            cur.execute("SELECT * FROM metadata_cache")
            return {row['relative_path']: dict(row) for row in cur.fetchall()}

    def begin_batch(self):
        """Defer per-op commits; effects then commit once via commit_batch."""
        self._batch_depth += 1

    def commit_batch(self):
        if self._batch_depth > 0:
            self._batch_depth -= 1
        if self._batch_depth == 0:
            with self._lock:
                self.conn.commit()

    def rollback_batch(self):
        if self._batch_depth > 0:
            self._batch_depth -= 1
        if self._batch_depth == 0:
            with self._lock:
                self.conn.rollback()

    @contextlib.contextmanager
    def transaction(self):
        """Batch post-verification cache effects into one transaction (BLD-move_row_effects).
        While active, the write methods skip their per-op commit; this commits once on a clean
        exit and rolls back on exception. Reference-counted, so nesting is safe."""
        self.begin_batch()
        try:
            yield
        except BaseException:
            self.rollback_batch()
            raise
        else:
            self.commit_batch()

    @contextlib.contextmanager
    def _write_ctx(self):
        """Per-op commit by default; inside transaction() defer to the batch's single commit."""
        if self._batch_depth > 0:
            with self._lock:
                yield
        else:
            with self._lock, self.conn:
                yield

    def remove_file(self, relative_path: str):
        with self._write_ctx():
            self.conn.execute("DELETE FROM file_cache WHERE relative_path = ?", (relative_path,))
            self.conn.execute("DELETE FROM metadata_cache WHERE relative_path = ?", (relative_path,))

    def upsert_file(self, data: Dict[str, Any]):
        with self._write_ctx():
            self.conn.execute("""
                INSERT INTO file_cache (
                    relative_path, size, mtime_ns, inode, media_class,
                    content_hash, last_seen_ns
                ) VALUES (
                    :relative_path, :size, :mtime_ns, :inode, :media_class,
                    :content_hash, :last_seen_ns
                )
                ON CONFLICT(relative_path) DO UPDATE SET
                    size = excluded.size,
                    mtime_ns = excluded.mtime_ns,
                    inode = excluded.inode,
                    media_class = excluded.media_class,
                    content_hash = excluded.content_hash,
                    last_seen_ns = excluded.last_seen_ns
            """, data)

            # Conditionally upsert metadata if metadata keys are provided
            if 'metadata' in data and data['metadata']:
                md = data['metadata']
                md_row = {
                    "relative_path": data["relative_path"],
                    "size": data["size"],
                    "mtime_ns": data["mtime_ns"],
                    "content_hash": data.get("content_hash"),
                    "extractor": md.get("extractor", "exiftool"),
                    "extractor_version": md.get("extractor_version", "unknown"),
                    "field_set_version": md.get("field_set_version", 1),
                    "extraction_options_fingerprint": md.get("extraction_options_fingerprint", "unknown"),
                    "metadata_schema_version": md.get("metadata_schema_version", 1),
                    "camera_group_key_version": md.get("camera_group_key_version", 1),
                    "camera_group_key": md.get("camera_group_key", "unknown"),
                    "has_native_gps": 1 if md.get("has_native_gps") else 0,
                    "has_timestamp": 1 if md.get("has_timestamp") else 0,
                    "parsed_json": md.get("parsed_json", "{}"),
                    "extraction_status": md.get("extraction_status", "extracted_ok"),
                    "extraction_error": md.get("extraction_error", None)
                }
                self.conn.execute("""
                    INSERT INTO metadata_cache (
                        relative_path, size, mtime_ns, content_hash, extractor,
                        extractor_version, field_set_version, extraction_options_fingerprint,
                        metadata_schema_version, camera_group_key_version,
                        camera_group_key, has_native_gps, has_timestamp, parsed_json,
                        extraction_status, extraction_error
                    ) VALUES (
                        :relative_path, :size, :mtime_ns, :content_hash, :extractor,
                        :extractor_version, :field_set_version, :extraction_options_fingerprint,
                        :metadata_schema_version, :camera_group_key_version,
                        :camera_group_key, :has_native_gps, :has_timestamp, :parsed_json,
                        :extraction_status, :extraction_error
                    )
                    ON CONFLICT(relative_path) DO UPDATE SET
                        size = excluded.size,
                        mtime_ns = excluded.mtime_ns,
                        content_hash = excluded.content_hash,
                        extractor = excluded.extractor,
                        extractor_version = excluded.extractor_version,
                        field_set_version = excluded.field_set_version,
                        extraction_options_fingerprint = excluded.extraction_options_fingerprint,
                        metadata_schema_version = excluded.metadata_schema_version,
                        camera_group_key_version = excluded.camera_group_key_version,
                        camera_group_key = excluded.camera_group_key,
                        has_native_gps = excluded.has_native_gps,
                        has_timestamp = excluded.has_timestamp,
                        parsed_json = excluded.parsed_json,
                        extraction_status = excluded.extraction_status,
                        extraction_error = excluded.extraction_error
                """, md_row)

    def cache_library_fingerprint(self, library_path: str, size: int, mtime_ns: int, fp: Dict[str, Any]):
        """Cache a resident library file's content fingerprint (BLD-library_file_fingerprinted),
        keyed by absolute library path + size + mtime_ns. `fp` is a ContentHasher fingerprint dict
        (value / strategy / engine_version). Re-keying on (path,size,mtime_ns) means a changed library
        file naturally misses and is re-fingerprinted. One taken under no known ImageMagick version is not kept: it
        could never be reused (BLD-library_file_fingerprinted)."""
        if not known_engine_version(fp.get("engine_version")):
            return
        with self._write_ctx():
            self.conn.execute("""
                INSERT INTO library_fingerprint_cache
                    (library_path, size, mtime_ns, fingerprint_value, fingerprint_strategy, engine_version)
                VALUES (:library_path, :size, :mtime_ns, :value, :strategy, :engine_version)
                ON CONFLICT(library_path) DO UPDATE SET
                    size = excluded.size,
                    mtime_ns = excluded.mtime_ns,
                    fingerprint_value = excluded.fingerprint_value,
                    fingerprint_strategy = excluded.fingerprint_strategy,
                    engine_version = excluded.engine_version
            """, {"library_path": library_path, "size": size, "mtime_ns": mtime_ns,
                  "value": fp.get("value"), "strategy": fp.get("strategy"),
                  "engine_version": fp.get("engine_version")})

    def get_cached_library_fingerprint(self, library_path: str, size: int, mtime_ns: int,
                                       engine_version: Optional[str]):
        """Return the cached fingerprint dict for a library file iff the cached size + mtime_ns still
        match the current ones (else None — the file changed, so re-fingerprint) and it was taken by this
        build's photo method under the current, known ImageMagick `engine_version`: a fingerprint from
        another version could differ from prep's for the same pixels, so it is taken again (as in prep, a
        row recording no version is never reused). Shape mirrors a ContentHasher result: {status: 'valid',
        value, strategy, engine_version}."""
        with self._lock:
            cur = self.conn.cursor()
            cur.execute("SELECT size, mtime_ns, fingerprint_value, fingerprint_strategy, engine_version "
                        "FROM library_fingerprint_cache WHERE library_path = ?", (library_path,))
            row = cur.fetchone()
        if row is None or row["size"] != size or row["mtime_ns"] != mtime_ns:
            return None
        if (row["fingerprint_strategy"] != IMAGE_FINGERPRINT_STRATEGY or not known_engine_version(engine_version)
                or row["engine_version"] != engine_version):
            return None
        return {"status": "valid", "value": row["fingerprint_value"],
                "strategy": row["fingerprint_strategy"], "engine_version": row["engine_version"]}

    def close(self):
        self.conn.close()


class LockFileError(Exception):
    """The lock file cannot be opened — a refusal naming the file (RUL-exit_status_says_how_it_ended), never read as
    a lock another run holds."""


class _FlockLock:
    """Non-blocking exclusive flock keyed to an explicit lock-file path, recording this run's owner
    identity {pid, started_at, host}. Opened O_RDWR|O_CREAT (no truncate) so a *failed* acquire never
    clobbers the current holder's identity; only a successful acquire rewrites it. fcntl.flock is
    auto-released by the kernel if this process dies, so a crash never wedges the lock and no stale-lock
    takeover code is needed. Base of both WorkspaceLock and the library-side LibraryLock."""
    def __init__(self, lock_file_path: str):
        self.lock_path = lock_file_path
        self._lock_fd = None
        self.owner = None  # on a failed acquire, the identity of the current holder (if readable)

    def acquire(self) -> bool:
        """True once held; False when another run holds it. A lock file that cannot be opened raises LockFileError
        naming it: that is no run's lock, and saying "locked" would send the user to wait for none."""
        try:
            fd = os.open(self.lock_path, os.O_RDWR | os.O_CREAT, 0o644)
            self._lock_fd = os.fdopen(fd, 'r+')
        except OSError as e:
            self._lock_fd = None
            raise LockFileError(f"The lock file {self.lock_path} cannot be opened ({e.strerror or e}), so the run "
                                "cannot hold the lock; nothing was read or changed. Make the file readable and "
                                "writable, or remove it.") from e
        try:
            fcntl.flock(self._lock_fd.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except (IOError, OSError):
            self.owner = self.read_owner()  # who holds it, for the caller's message
            self._lock_fd.close()
            self._lock_fd = None
            return False
        identity = {
            "pid": os.getpid(),
            "started_at": datetime.now(timezone.utc).isoformat(),
            "host": socket.gethostname(),
        }
        self._lock_fd.seek(0)
        self._lock_fd.truncate(0)
        self._lock_fd.write(json.dumps(identity))
        self._lock_fd.flush()
        return True

    def read_owner(self):
        """Best-effort read of the lock file's recorded owner identity (or None). Reflects the LAST
        holder — `release()` never clears it — so a non-None result does NOT mean the lock is currently
        held. Use it only on a *failed* acquire (where the holder is provably live). For a liveness
        question ("is anyone holding this right now?") use `held_owner`."""
        try:
            with open(self.lock_path, 'r') as f:
                return json.loads(f.read() or "null")
        except Exception:
            return None

    def held_owner(self):
        """Owner identity ONLY if the lock is actually held by a live process right now, else None.
        Probes with a non-blocking flock on a *separate* fd: if we can take it, nobody holds it (the
        owner file is stale from a finished/interrupted run) — we release immediately and report None.
        If the flock fails the lock is genuinely held, so we return the recorded owner. Read-only: the
        momentary probe never disturbs a real holder (it keeps its own fd) and mutates nothing. This is
        the check a monitor (e.g. the console) wants — `read_owner` alone misreports a stale file as
        locked."""
        try:
            fd = os.open(self.lock_path, os.O_RDWR)   # no O_CREAT: a missing file means never-locked
        except OSError:
            return None
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                return self.read_owner()              # contended -> a live process holds it
            fcntl.flock(fd, fcntl.LOCK_UN)            # we took it -> it was free; let go, report None
            return None
        finally:
            os.close(fd)

    def release(self):
        """Releases the lock. Does NOT delete the file to avoid inode race conditions."""
        if self._lock_fd:
            fcntl.flock(self._lock_fd.fileno(), fcntl.LOCK_UN)
            self._lock_fd.close()
            self._lock_fd = None


class LibraryLock(_FlockLock):
    """The library-side lock (BLD-library_lock), keyed to library_root as a
    `.photos-merge.lock` dotfile in the library root. Serializes merge runs writing the SAME library
    even when they originate from different workspaces (each with its own WorkspaceLock). Same
    fail-fast, stale-detectable discipline. The library_root must already exist and be a library (the
    marker/identity check precedes lock acquisition), so the lock file is never dropped into a
    non-library directory. Consumed by the merge phase."""
    def __init__(self, library_root: str):
        super().__init__(library_lock_path(library_root))


class WorkspaceLock(_FlockLock):
    """The whole-run workspace lock (RUL-lock_through_the_run), keyed to the control dir's
    photos-00-workspace.lock. Inherits the non-blocking flock + owner-identity discipline from
    _FlockLock; only the keyed path (and ensuring the control dir exists) differs."""
    def __init__(self, workspace_root: str, create: bool = True):
        # Only prep creates the control directory (BLD-control_dir_by_prep_only). Every other taker passes
        # create=False, having checked the directory exists — so a run in a folder that is not a
        # workspace leaves nothing behind, not even its lock file.
        from .photos_utils import lock_path, ensure_control_dir
        if create:
            ensure_control_dir(workspace_root)
        super().__init__(lock_path(workspace_root))
