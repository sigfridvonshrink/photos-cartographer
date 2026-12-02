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

"""Increment 1 — shared primitives for the library-merge phase (`photos-3-merge`).

These live in `photos_utils.py` and are built ahead of the merge script itself: the library-side
lock, the library identity marker + `init-library` writer, the workspace seal-marker writer, the
library-file fingerprint cache, deep merge-config validation, the shared suffix convention
(allocate/root/max), and the archive re-seal. photos_utils comes from conftest.py.
"""
import json
import os

import photos_utils as utils
import pytest


# --- LibraryLock (BLD-library_lock) -------------------------------------------

@pytest.mark.spec("BLD-library_lock", "RUL-library_lock_holds_only_holder", test="TST-merge_primitives-library_lock_keyed_to_root_records_owner")
def test_library_lock_keyed_to_root_records_owner(tmp_path):
    lib = tmp_path / "library"
    lib.mkdir()
    lock = utils.LibraryLock(str(lib))
    assert lock.acquire() is True
    try:
        assert os.path.isfile(utils.library_lock_path(str(lib)))   # the .photos-merge.lock dotfile
        owner = lock.read_owner()
        assert owner is not None
        assert owner["pid"] == os.getpid()
        assert owner["started_at"] and owner["host"]
    finally:
        lock.release()


def test_library_lock_excludes_then_release_frees(tmp_path):
    lib = tmp_path / "library"
    lib.mkdir()
    l1 = utils.LibraryLock(str(lib))
    assert l1.acquire() is True
    l2 = utils.LibraryLock(str(lib))
    assert l2.acquire() is False          # same library held -> fail-fast, no block
    assert l2.owner and l2.owner["pid"] == os.getpid()
    l1.release()
    l3 = utils.LibraryLock(str(lib))
    assert l3.acquire() is True           # freed by the release above
    l3.release()


def test_workspace_lock_still_works_after_refactor(tmp_path):
    # WorkspaceLock now shares _FlockLock; its behavior must be unchanged.
    lock = utils.WorkspaceLock(str(tmp_path))
    assert lock.acquire() is True
    assert lock.read_owner()["pid"] == os.getpid()
    lock.release()


# --- Library identity marker + init-library writer -----------------------------

@pytest.mark.spec("RUL-library_known_by_mark", test="TST-merge_primitives-library_marker_path_and_identity")
def test_library_marker_path_and_identity(tmp_path):
    lib = tmp_path / "library"
    lib.mkdir()
    assert utils.library_marker_path(str(lib)) == os.path.join(str(lib), ".photos-library")
    assert utils.is_library(str(lib)) is False        # no structural inspection — marker only
    utils.write_library_marker(str(lib))
    assert utils.is_library(str(lib)) is True
    assert os.path.isfile(os.path.join(str(lib), ".photos-library"))


def test_write_library_marker_is_idempotent_no_clobber(tmp_path):
    lib = tmp_path / "library"
    lib.mkdir()
    p1 = utils.write_library_marker(str(lib))
    # Put a sentinel byte in to prove a second call does NOT clobber it.
    with open(p1, "w") as f:
        f.write("x")
    p2 = utils.write_library_marker(str(lib))          # no-op success
    assert p1 == p2
    assert open(p1).read() == "x"                      # untouched


# --- Workspace seal marker writer (BLD-seal_marker) ----------------------------

@pytest.mark.spec("BLD-seal_marker", "RUL-seal_is_authority", test="TST-merge_primitives-write_sealed_marker")
def test_write_sealed_marker(tmp_path):
    ws = tmp_path / "ws"
    ws.mkdir()
    assert utils.is_sealed(str(ws)) is False
    digest = utils.write_sealed_marker(str(ws), "merge-run-42", "/srv/library")
    assert utils.is_sealed(str(ws)) is True
    data = json.loads(open(utils.sealed_marker_path(str(ws))).read())
    assert data == {"sealed": True, "merged_run_id": "merge-run-42", "library_root": "/srv/library"}
    assert digest == utils.sha256_file(utils.sealed_marker_path(str(ws)))


# --- Library-file fingerprint cache (BLD-library_file_fingerprinted) -----------

def _fp(value="abc123"):
    return {"status": "valid", "value": value, "strategy": "image-content-hash-v2",
            "engine_version": "im-7.1"}


@pytest.mark.spec("RUL-library_fingerprint_kept",
                  test="TST-merge_primitives-library_fingerprint_cache_roundtrip_and_staleness")
def test_library_fingerprint_cache_roundtrip_and_staleness(tmp_path):
    cache = utils.WorkspaceCache(str(tmp_path), in_memory=True)
    try:
        p = "/library/Belgium/Brussels/2024-07-03--14-12-21.arw"
        assert cache.get_cached_library_fingerprint(p, 100, 111, "im-7.1") is None      # cold miss
        cache.cache_library_fingerprint(p, 100, 111, _fp("deadbeef"))
        hit = cache.get_cached_library_fingerprint(p, 100, 111, "im-7.1")
        assert hit["value"] == "deadbeef"
        assert hit["strategy"] == "image-content-hash-v2"
        assert hit["engine_version"] == "im-7.1"
        # Changed file (different size or mtime) -> miss, must be re-fingerprinted.
        assert cache.get_cached_library_fingerprint(p, 101, 111, "im-7.1") is None
        assert cache.get_cached_library_fingerprint(p, 100, 222, "im-7.1") is None
        # Re-cache (file changed) overwrites in place.
        cache.cache_library_fingerprint(p, 101, 111, _fp("feedface"))
        assert cache.get_cached_library_fingerprint(p, 101, 111, "im-7.1")["value"] == "feedface"
    finally:
        cache.close()


@pytest.mark.spec("BLD-library_file_fingerprinted", "RUL-library_fingerprint_kept",
                  test="TST-merge_primitives-a_library_row_is_reused_only_from_the_method_in_use")
@pytest.mark.parametrize("row,current", [
    ({"engine_version": "im-7.2"}, "im-7.1"),           # another ImageMagick
    ({"engine_version": None}, "im-7.1"),               # none recorded
    ({"strategy": "another-method"}, "im-7.1"),         # another method
    ({}, None),                                         # the current version unknown
])
def test_a_library_row_is_reused_only_from_the_method_in_use(tmp_path, row, current):
    """A cached library fingerprint is reused only when taken by this build's photo method under the
    current, known ImageMagick; otherwise the file is read again."""
    cache = utils.WorkspaceCache(str(tmp_path), in_memory=True)
    try:
        p = "/library/a.jpg"
        cache.cache_library_fingerprint(p, 100, 111, dict(_fp("deadbeef"), **row))
        assert cache.get_cached_library_fingerprint(p, 100, 111, current) is None
    finally:
        cache.close()


@pytest.mark.spec("BLD-library_file_fingerprinted", "RUL-unchecked_counts_as_changed",
                  test="TST-merge_primitives-a_library_row_under_an_unread_imagemagick_is_neither_kept_nor_reused")
def test_a_library_row_under_an_unread_imagemagick_is_neither_kept_nor_reused(tmp_path):
    """A fingerprint taken while the ImageMagick version could not be read is under no known version: it is not
    kept, and a row recording it is not reused while the version still cannot be read."""
    cache = utils.WorkspaceCache(str(tmp_path), in_memory=True)
    try:
        p = "/library/a.jpg"
        cache.cache_library_fingerprint(p, 100, 111, dict(_fp("deadbeef"), engine_version="unknown"))
        assert cache.conn.execute("SELECT COUNT(*) FROM library_fingerprint_cache").fetchone()[0] == 0
        cache.conn.execute("INSERT INTO library_fingerprint_cache (library_path, size, mtime_ns, fingerprint_value, "
                           "fingerprint_strategy, engine_version) VALUES (?, 100, 111, 'deadbeef', ?, 'unknown')",
                           (p, utils.IMAGE_FINGERPRINT_STRATEGY))
        assert cache.get_cached_library_fingerprint(p, 100, 111, "unknown") is None
    finally:
        cache.close()


@pytest.mark.spec("RUL-unchecked_counts_as_changed",
                  test="TST-merge_primitives-a_prep_fingerprint_under_an_unread_imagemagick_is_not_reused")
def test_a_prep_fingerprint_under_an_unread_imagemagick_is_not_reused():
    """Prep reuses no fingerprint recorded under an ImageMagick version that could not be read, though the version
    still cannot be read: `unknown` is not a version found the same."""
    ch = json.dumps({"status": "valid", "value": "v", "strategy": utils.IMAGE_FINGERPRINT_STRATEGY,
                     "engine_version": "unknown"})
    assert utils.fingerprint_reusable(ch, "image", "unknown") is False
    assert utils.fingerprint_reusable(ch.replace('"unknown"', '"im-7"'), "image", "im-7") is True


# --- Deep merge-config validation (BLD-library_root_validated) -----------------

def _cfg(lib):
    return {"merge": {"library_root": str(lib)}}


def test_validate_merge_config_accepts_valid(tmp_path):
    ws = tmp_path / "ws"; ws.mkdir()
    lib = tmp_path / "library"; lib.mkdir()
    utils.validate_merge_config(_cfg(lib), str(ws))      # no raise


@pytest.mark.spec("RUL-library_place_checked", test="TST-merge_primitives-validate_merge_config_rejects_bad_inputs")
def test_validate_merge_config_rejects_bad_inputs(tmp_path):
    import pytest
    ws = tmp_path / "ws"; ws.mkdir()
    lib = tmp_path / "library"; lib.mkdir()

    with pytest.raises(ValueError, match="merge must be an object"):
        utils.validate_merge_config({"merge": "nope"}, str(ws))
    with pytest.raises(ValueError, match="library_root must be a non-empty"):
        utils.validate_merge_config(_cfg(""), str(ws))
    with pytest.raises(ValueError, match="is not an existing directory"):
        utils.validate_merge_config(_cfg(tmp_path / "missing"), str(ws))
    inside = ws / "inside"; inside.mkdir()                 # exists, but inside the workspace
    with pytest.raises(ValueError, match="outside the workspace"):
        utils.validate_merge_config(_cfg(inside), str(ws))


@pytest.mark.spec("RUL-library_place_checked", test="TST-merge_primitives-validate_merge_config_rejects_library_inside_workspace")
def test_validate_merge_config_rejects_library_inside_workspace(tmp_path):
    import pytest
    ws = tmp_path / "ws"; ws.mkdir()
    inside = ws / "6-photos-by-dest"; inside.mkdir()
    with pytest.raises(ValueError, match="outside the workspace"):
        utils.validate_merge_config(_cfg(inside), str(ws))


@pytest.mark.parametrize("holder", ["parent", "ancestor", "root"])
@pytest.mark.spec("RUL-library_place_checked", "RUL-checked_paths",
                  test="TST-merge_primitives-a_library_holding_the_workspace_is_refused")
def test_a_library_holding_the_workspace_is_refused(tmp_path, holder):
    ws = tmp_path / "pictures" / "inbox" / "ws"; ws.mkdir(parents=True)
    lib = {"parent": tmp_path / "pictures" / "inbox", "ancestor": tmp_path / "pictures", "root": "/"}[holder]
    with pytest.raises(ValueError, match="must not hold the workspace"):
        utils.validate_merge_config(_cfg(lib), str(ws))
    sibling = tmp_path / "pictures" / "library"; sibling.mkdir()
    utils.validate_merge_config(_cfg(sibling), str(ws))   # a sibling of the workspace is fine


# --- Shared suffix convention (BLD-name_suffix; RUL-merge_suffix_above_highest append-at-max+1) ---

def test_allocate_suffix_sequential_and_case_insensitive():
    idx = set()
    assert utils.allocate_suffix("name", "arw", idx) == "name-001.arw"
    assert utils.allocate_suffix("name", "arw", idx) == "name-002.arw"   # index mutated
    # A pre-occupied (differently-cased) name is skipped.
    idx2 = {"photo-001.jpg"}
    assert utils.allocate_suffix("Photo", "JPG", idx2) == "Photo-002.JPG"
    # start_idx lets merge begin past the highest existing suffix.
    assert utils.allocate_suffix("x", "tif", set(), start_idx=5) == "x-005.tif"
    # No extension form.
    assert utils.allocate_suffix("base", "", set()) == "base-001"
    # bare_first (prep's by-date naming, RUL-suffix_choice_by_phase): the un-suffixed name is taken first, then -NNN.
    bidx = set()
    assert utils.allocate_suffix("ts", "jpg", bidx, bare_first=True) == "ts.jpg"
    assert utils.allocate_suffix("ts", "jpg", bidx, bare_first=True) == "ts-001.jpg"   # collision
    # bare_first still suffixes when the bare name is already occupied (merge's default stays unaffected).
    assert utils.allocate_suffix("x", "jpg", {"x.jpg"}, bare_first=True) == "x-001.jpg"


def test_suffix_root_strips_only_the_dedup_suffix():
    assert utils.suffix_root("foo") == "foo"
    assert utils.suffix_root("foo-001") == "foo"
    assert utils.suffix_root("foo-017") == "foo"
    # A bare civil-time name (2-digit fields) is NOT mistaken for a suffixed name.
    assert utils.suffix_root("2024-07-03--14-12-21") == "2024-07-03--14-12-21"
    # A real dedup suffix on top of a timestamp is stripped back to the timestamp.
    assert utils.suffix_root("2024-07-03--14-12-21-001") == "2024-07-03--14-12-21"


def test_max_suffix():
    names = ["foo.arw", "foo-001.arw", "foo-003.arw", "bar-009.arw"]
    assert utils.max_suffix("foo", names) == 3          # highest for foo, ignores bar
    assert utils.max_suffix("bar", names) == 9
    assert utils.max_suffix("none", names) == 0         # absent root
    assert utils.max_suffix("foo", ["foo.arw"]) == 0    # bare name only -> 0
    # Case-insensitive root match.
    assert utils.max_suffix("FOO", ["foo-005.arw"]) == 5


@pytest.mark.spec("RUL-suffix_choice_by_phase", "RUL-merge_suffix_above_highest", test="TST-merge_primitives-append_at_max_plus_one_integration")
def test_append_at_max_plus_one_integration():
    # The merge collision-rename composition: root + max(library, incoming) + 1.
    lib_names = ["ts.arw", "ts-002.arw"]
    incoming_names = ["ts-004.arw"]
    root = utils.suffix_root("ts")
    start = max(utils.max_suffix(root, lib_names), utils.max_suffix(root, incoming_names)) + 1
    occupied = {n.lower() for n in lib_names + incoming_names}
    assert utils.allocate_suffix(root, "arw", occupied, start_idx=start) == "ts-005.arw"


# --- The cross-filesystem copy's temporary name (BLD-cross_fs_temp) -------------

@pytest.mark.spec("RUL-temp_name_own", test="TST-merge_primitives-a_temporary_copy_bears_a_name_no_photo_bears")
def test_a_temporary_copy_bears_a_name_no_photo_bears(tmp_path, monkeypatch):
    """A move into the library across filesystems copies the photo to a temporary name beside its place: a name of its
    own — a fresh one for every copy, neither the photo's nor any other file's there — and one no photo bears: a
    hidden name, which prep never takes for media (RUL-not_inventoried), with an extension of no media class. The
    sweep of a crash's leftover copies goes by that name, and no photo answers to it."""
    place = tmp_path / "library" / "Trip"
    place.mkdir(parents=True)
    resident = "2024-07-03--14-00-00.jpg"
    (place / resident).write_bytes(b"already in the library")
    temps, real_copy = [], utils.shutil.copyfile

    def copy(src, dst, *a, **k):
        temps.append(os.path.basename(dst))
        return real_copy(src, dst, *a, **k)
    monkeypatch.setattr(utils.shutil, "copyfile", copy)
    photos = ["2024-07-03--15-00-00.jpg", "2024-07-03--15-00-00-001.arw", "2024-07-03--16-00-00.mp4"]
    for name in photos:
        src = tmp_path / name
        src.write_bytes(b"photo " + name.encode())
        utils._move_cross_fs_no_clobber(str(src), str(place / name))
    assert len(temps) == len(photos) and len(set(temps)) == len(photos), temps     # a fresh name for every copy
    for temp in temps:
        assert temp not in photos + [resident], temp
        assert temp.startswith("."), temp                                         # hidden: never media to prep
        assert utils.media_class_for_ext(os.path.splitext(temp)[1]) == "other", temp
        assert temp.startswith(utils.XDEV_TMP_PREFIX) and temp.endswith(utils.XDEV_TMP_SUFFIX)  # what the sweep takes
    assert not [n for n in photos + [resident]
                if n.startswith(utils.XDEV_TMP_PREFIX) and n.endswith(utils.XDEV_TMP_SUFFIX)]   # no photo answers to it
    assert sorted(os.listdir(place)) == sorted(photos + [resident])               # and no copy is left behind


# --- Archive re-seal (RUL-merge_repackages) ---------------------------------------

@pytest.mark.spec("RUL-phase_writes_own_records", "RUL-repackage_rederives_nothing", test="TST-merge_primitives-reseal_writes_own_manifest_and_never_touches_the_25")
def test_reseal_writes_own_manifest_and_never_touches_the_25(tmp_path):
    ws = tmp_path / "ws"
    cd = utils.ensure_control_dir(str(ws))
    # A realistic subset of package artifacts present, including the geotag manifest.
    for name, body in [
        ("photos-00-config.json", {"a": 1}),
        ("photos-11-handoff.json", {"files": []}),
        ("photos-26-complete-log.json", {"photos": {}}),
        ("photos-26-archive-manifest.json", {"artifact_name": "photos-26-archive-manifest.json"}),
        ("photos-31-merge-summary.json", {"status": "success"}),
        ("photos-35-merge-log.json", {"photos": {}}),
    ]:
        utils.write_json_artifact(os.path.join(cd, name), body)
    cal_manifest = os.path.join(cd, "photos-26-archive-manifest.json")
    cal_before = utils.sha256_file(cal_manifest)

    digest, _archive = utils.reseal_archival_package(
        str(ws), workspace_name="ws", plan_id="p1", execution_id="e1",
        merge_run_id="m1", generated_at="2026-06-11T00:00:00Z")

    mpath = utils.merge_archive_manifest_path(str(ws))
    assert os.path.isfile(mpath)
    assert digest == utils.sha256_file(mpath)
    manifest = json.loads(open(mpath).read())
    assert manifest["artifact_name"] == "photos-35-archive-manifest.json"
    assert manifest["supersedes"] == "photos-26-archive-manifest.json"
    assert manifest["merge_run_id"] == "m1"
    # Present artifacts are listed with correct hashes; absent ones (e.g. the DB) are omitted.
    c = manifest["contents"]
    assert "photos-31-merge-summary.json" in c and "photos-35-merge-log.json" in c
    assert "photos-26-archive-manifest.json" in c          # geotag's manifest is bundled
    assert "photos-00-ingest.db" not in c                  # not present in this fixture
    assert c["photos-11-handoff.json"]["sha256"] == utils.sha256_file(
        os.path.join(cd, "photos-11-handoff.json"))
    # RUL-phase_writes_own_records: geotag's own manifest is bundled (read), never rewritten.
    assert utils.sha256_file(cal_manifest) == cal_before
