# Shared — how this build does it

How this build meets [the shared intent](../intent/shared.md): the files, names, tools and steps. Each item `realises`
the intent it implements. *Why* a choice was made is in [the rationale](../rationale/shared.md).

## The pipeline

:::{bld} The phases are three commands
:id: BLD-phase_commands
:status: ruled
:uses: DEF-prep, DEF-geotag, DEF-merge

The phases SHALL be the commands `photos-cartographer prep`, `geotag` and `merge` — named in the specs, and in their
records, `photos-1-prep`, `photos-2-geotag` and `photos-3-merge`.
:::

:::{bld} The exit statuses
:id: BLD-exit_statuses
:status: ruled
:realises: RUL-exit_status_says_how_it_ended, RUL-blocked_plan_ends_refused

Prep's plan, dry run, execute and `prune-quarantine`, and geotag's and merge's commands, SHALL exit 0 for a run that did what it was
asked; 1 for a workspace or a library found locked; 2 for a refusal — no control directory, a workspace's filesystem
not local or failing a requirement, a lock file that cannot be opened, the seal, a workspace spanning filesystems, a
change in the workspace no command made and none a person is expected to make, a workspace whose state no execution recorded (geotag's
and merge's), a record of accepted changes or of the answer about the table of countries it cannot read, a precondition,
a required tool absent, a plan missing, stale or failing its checks, a plan of prep's own it cannot read, a plan or
journal of merge's own it cannot read, a workspace database of another schema, a required snapshot not taken, a
library's filesystem failing a requirement, the library short of room, a prune's selection refused, and a plan, or a
dry run, that reports a blocker; 3 for an execution that ended partial or failed — an operation failed, or
prep's log or handoff not written after its operations; 4 for an error the build did not foresee, which each phase's
`run` and `cli.main` catch (`ends_unforeseen_error_apart`); and 130 for an interrupt. Prep's execute or dry run with
nothing to do ends 0. `merge init-library` ends 0 when it marks or finds a library, 1 when the workspace is locked
and 2 when it refuses, and a phase named with no command prints what it does and ends 0.
:::

## One run at a time

:::{bld} The workspace lock
:id: BLD-workspace_lock
:status: ruled
:realises: RUL-one_workspace_lock, RUL-lock_fail_fast, RUL-lock_refusal_says_locked, RUL-lock_released_on_any_end, RUL-lock_through_the_run, RUL-stale_lock_recovered, RUL-stale_takeover_conservative, INV-one_run_at_a_time

`WorkspaceLock` SHALL be an exclusive non-blocking `flock` on `.photos-ingest/photos-00-workspace.lock`, one per
workspace for every command, taken without waiting, released by the kernel however its holder ends, the file never
deleted; a run that cannot take it stops at once with exit status 1, saying the workspace is locked by a run in
progress.
:::

:::{bld} The lock is taken after the filesystem checks, before the guard is read
:id: BLD-lock_before_guard_read
:status: ruled
:realises: RUL-lock_before_reading

The lock SHALL be taken as soon as the filesystem checks ({need}`BLD-local_filesystem_types`) and, for geotag and
merge, the control directory's existence have passed, before the guard, `photos-00-workspace-guard`, or anything else
in it is read.
:::

:::{bld} Only prep creates the control directory
:id: BLD-control_dir_by_prep_only
:status: ruled
:realises: RUL-only_prep_builds_structure

`WorkspaceLock` SHALL create the control directory only when prep takes it; every other taker passes `create=False`.
:::

:::{bld} Geotag and merge stop where there is no control directory
:id: BLD-no_control_dir_stops
:status: ruled
:realises: RUL-only_prep_builds_structure

Geotag and merge SHALL check that the control directory exists before they take the lock, and where it does not, stop
with exit status 2, having created nothing.
:::

:::{bld} The lock records its owner
:id: BLD-lock_owner_record
:status: ruled
:realises: RUL-stale_takeover_conservative
:uses: BLD-workspace_lock

The lock SHALL record the identity of the process that holds it and the time it started, for the user's information —
never the test of staleness, which is whether the `flock` can be had ({need}`BLD-workspace_lock`).
:::

:::{bld} The phases run inside the run's lock
:id: BLD-phases_inside_lock
:status: ruled
:realises: RUL-lock_through_the_run

Each phase's `plan`, `dry-run` and `execute` SHALL run with the lock taken at start already held, none taking it again
or scoping it on its own ({need}`RUL-lock_through_the_run`).
:::

## A snapshot before changing, optionally

:::{bld} The snapshot is a ZFS snapshot, configured by the `zfs` block
:id: BLD-snapshot_is_zfs
:status: ruled
:realises: RUL-snapshot_optional, RUL-snapshot_off_by_default, RUL-snapshot_per_plan

The snapshot SHALL be a ZFS snapshot, configured by the `zfs` block of the workspace configuration,
`photos-00-config.json`; with no `zfs` block, or one not enabled, none is taken. Its name carries the plan id.
:::

:::{bld} What a required snapshot means
:id: BLD-snapshot_required
:status: ruled
:refines: BLD-snapshot_is_zfs
:realises: RUL-required_snapshot_or_nothing, RUL-unrequired_snapshot_proceeds

`snapshots_required` SHALL decide what a failed snapshot means: true, the run aborts before its first change; false, or
the block not configured, it proceeds without one.
:::

:::{bld} Merge's two snapshots
:id: BLD-merge_snapshots
:status: ruled
:realises: RUL-merge_snapshots_library, RUL-no_library_only_snapshot

Merge's `_take_snapshots` SHALL snapshot the workspace's dataset and then, where the library's differs, the library's —
each pinned by `zfs.datasets.workspace` and `zfs.datasets.library` or detected from its path — taking the library's
only after the workspace's has succeeded, and recording both in `photos-31-merge-summary.json` under `snapshot`.
:::

:::{bld} One snapshot mechanism for every phase
:id: BLD-one_snapshot_mechanism
:status: ruled
:realises: RUL-snapshot_timing, RUL-snapshot_after_validation, RUL-snapshot_under_lock

The three phases SHALL take their snapshots through one mechanism — prep's execute, geotag's
({need}`BLD-geotag_execution`) and merge's ({need}`BLD-merge_execute`) invoke it, and none redefines it —, each execute
taking it under the workspace lock, after revalidating its plan and before its first operation.
:::

:::{bld} Only the snapshot runs `zfs`
:id: BLD-zfs_only_in_snapshot
:status: ruled
:realises: RUL-filesystem_agnostic

The `zfs` command SHALL be run only by the snapshot's helpers — `take_zfs_snapshot`, `zfs_dataset` with
`detect_zfs_dataset`, and `_zfs_snapshot_exists` — called by prep's, geotag's and merge's executes (merge's through
`_take_snapshots`) and running nothing where `zfs.enabled` is not true; every other file operation uses calls of no one
filesystem — `flock`, `os.replace`, `fsync`, and `renameat2` with `RENAME_NOREPLACE`, falling back to `os.link` then
`os.unlink` where the filesystem refuses it ({need}`BLD-no_clobber_rename`).
:::

## One configuration, kept in the workspace

:::{bld} The configuration is `photos-00-config.json`, in the control directory
:id: BLD-config_file
:status: ruled
:realises: RUL-one_configuration, RUL-config_never_media
:uses: DEF-configuration

The configuration SHALL be the JSON file `photos-00-config.json` in the workspace's control directory, `.photos-ingest/`,
which prep skips wholesale ({need}`BLD-prep_skip_set`) — its values never taken from the in-code template once the file exists.
:::

:::{bld} Every phase reads the configuration through one loader
:id: BLD-config_loader
:status: ruled
:realises: RUL-one_configuration, RUL-config_complete, RUL-config_no_unknown_settings, RUL-config_authoritative, RUL-missing_setting_named, RUL-unknown_setting_named

Every phase SHALL read the configuration through `load_config`, which refuses a file lacking any setting of the built-in
template, naming each with its default, or holding one the template lacks, naming each, and otherwise replaces the in-code `CONFIG` with the file wholesale, the
extension-to-class map rebuilt from it. Seed defaults supplied by a deployment are refused the same way.
:::

:::{bld} Prep seeds from a template a deployment may replace
:id: BLD-config_seed_template
:status: ruled
:realises: RUL-config_seeded_once

Prep SHALL seed the configuration from a default template. A deployment MAY supply its own seed defaults; how it does
so is the deployment's concern, not the specification's.
:::

:::{bld} `init-library` may write `merge.library_root`
:id: BLD-init_library_writes_library_root
:status: ruled
:realises: RUL-library_setup_writes_one_setting

The setup command `init-library` ({need}`BLD-init_library_cases`), run inside a workspace with an explicit library path,
MAY write the `merge.library_root` key into the configuration, and only that key, writing the file again whole through
`write_json_artifact`: every other setting keeps its value, while the file's layout — the order of its keys, its
indentation, characters beyond ASCII written as escapes — becomes that of the control records. It is not part of
merge's data path.
:::

:::{bld} Field-scoped fingerprints, and one whole-file SHA-256
:id: BLD-config_fingerprints
:status: ruled
:realises: RUL-staleness_by_area, RUL-config_in_dependencies, RUL-organization_settings_restale, RUL-config_digest_recorded

Two things SHALL be derived from the configuration: field-scoped hashes — the filename format, the camera-time and
timezone policy, the GPX thresholds, the camera-group-key version, the snapshot policy, the folder-name set, the
media-extension lists, and others — which drive staleness, the folder-set and media-extension fingerprints among the
dependencies of geotag's executable plan and of merge's plan; and one SHA-256 of the whole file, the dependency of the
plans ({need}`BLD-whole_hash_in_the_plan`) and recorded in the archival manifest.
:::

:::{bld} The whole-file hash is in the executable plan's dependencies
:id: BLD-whole_hash_in_the_plan
:status: ruled
:realises: RUL-any_config_change_replans

The whole-file hash ({need}`DEF-hash`) SHALL be carried in the `depends_on` of geotag's executable plan
({need}`BLD-geotag_dependencies`) and of merge's plan, `config_fingerprint`, each plan refused when it no longer matches
the file.
:::

:::{bld} The costly caches are keyed on their own areas
:id: BLD-costly_caches_keyed_by_area
:status: ruled
:realises: RUL-costly_results_survive_unrelated_edits, RUL-times_survive_unrelated_config_edits

The costly cache SHALL be keyed on its own area instead of the whole-file hash: resolved UTC on the
time-policy subset ({need}`BLD-resolved_utc_fingerprint`); the renames, which keep no cache, are worked out again by
every plan.
:::

:::{bld} Prep guards execution with the whole-file hash
:id: BLD-prep_guards_with_the_whole_hash
:status: ruled
:realises: RUL-any_config_change_replans

Prep SHALL re-plan from the filesystem each run and guard execution with the whole-file hash, keeping no folder or
extension fingerprint of its own.
:::

:::{bld} The control directory is always `.photos-ingest/`
:id: BLD-control_directory_fixed
:status: ruled
:realises: RUL-control_directory_fixed

The control directory SHALL be `.photos-ingest/` at the workspace root, in every workspace, no configuration key naming
it.
:::

:::{bld} The configuration's keys
:id: BLD-config_keys
:status: ruled
:realises: RUL-folder_names_not_roles, RUL-camera_classes_not_derivation, RUL-extension_one_class, RUL-folder_found_by_role, RUL-config_lists_extensions, RUL-unlisted_extension_other, RUL-setting_bounds_one_thing
:uses: DEF-config_areas

The areas SHALL be, at least: the `zfs` block and `snapshots_required` ({need}`BLD-snapshot_is_zfs`);
`camera_time_and_timezone_policy.device_groups`, with `phones` and `fixed_clock_cameras` ({need}`DEF-camera_group`), and
`several_bodies_groups` beside it ({need}`BLD-several_bodies_groups`);
`filename_timestamp_format` ({need}`BLD-filename_timestamp_format`); `gpx_root` and the GPX thresholds, such as `gpx_direct_match_max_seconds`,
`gpx_interpolation_max_gap_seconds` and `gpx_anchor_max_point_distance_meters` ({need}`DEF-tracks`), each read for one judgement only; the camera-time policy
flags, such as `single_anchor_auto_apply` and `multi_anchor_auto_apply` (geotag); `merge.library_root`
(merge; {need}`DEF-library`) and `library_space_margin_percent` beside it ({need}`BLD-library_space`); `folders`, a role→name map of the numbered managed folders
`0-sources`…`6-photos-by-dest` ({need}`DEF-managed_folders`), whose code finds each folder by its role; `destination_distribution_subfolders`
({need}`DEF-development`); and `media_extensions`, mapping `image`, `raw` and `video` to lists of canonical extensions —
lowercase, no leading dot ({need}`RUL-checked_extension_lists`) —, an extension in no list being `other`, and none in
two. `CAMERA_GROUP_KEY_VERSION` is a code constant, never a configuration field.
:::

:::{bld} An extension is looked up lowercased
:id: BLD-extension_case_folded
:status: ruled
:realises: RUL-extension_matched_ignoring_case

`media_class_for_ext` SHALL classify a file by its extension lowercased and stripped of its leading dot, looked up in
the map `_build_media_class_map` builds from `media_extensions`, each listed extension lowercased the same way, one
found in no list being `other`; every phase classifies a file through it.
:::

:::{bld} What validating the configuration checks
:id: BLD-config_values_checked
:status: ruled
:realises: RUL-config_validated_before_use, RUL-checked_paths, RUL-checked_snapshot_names, RUL-checked_filename_format, RUL-checked_numbers, RUL-checked_extension_lists, RUL-checked_folder_names, RUL-checked_fixed_set, RUL-drift_window_positive, RUL-checked_timezones, RUL-filename_format_varies_with_time, RUL-filename_format_not_suffix_shaped, RUL-checked_development_subfolder_names

Validating the configuration (`validate_config`) SHALL check that a path is not blank and holds no NUL; that the ZFS
snapshot prefix is a syntactically valid snapshot component; that `filename_timestamp_format` is a format that yields a
non-empty name varying with the time, with no `/` or NUL, no field that reads a timezone, and no ending of `-` and
three or more digits, the shape of a differentiating suffix; that every threshold is a
number, none below zero, and the drift window above zero; that each `folders` name is a single non-empty path component,
not dot-prefixed, distinct from the others and from the control directories; that each `media_extensions` entry is a
bare lowercase extension, with no dot, in one list only; that `destination_distribution_subfolders` is a non-empty
list of single path components; that each value of a fixed set — a device class, a flag — is one
of its set; and that a timezone is an IANA zone.
:::

:::{bld} A filename format reading a zone is refused
:id: BLD-filename_format_zone_checked
:status: ruled
:realises: RUL-filename_format_zone_free
:uses: BLD-authored_checks_by_phase

`validate_config` SHALL refuse a `filename_timestamp_format` that formats one time differently without a zone and with
a UTC offset of +05:30 — one holding `%z`, `%:z` or `%Z` —, or holding `%s`, which renders a time without a zone
through the host's, saying that prep names files from a time without a zone and
geotag from one with a zone; every phase reads the configuration through it before anything else.
:::

## The control records, apart from the media

:::{bld} The control directory's contents
:id: BLD-control_directory_contents
:status: ruled
:realises: RUL-control_records_together
:uses: DEF-control_records

The control records SHALL be these files in `.photos-ingest/` ({need}`DEF-archival_package` and {need}`DEF-workspace_database` for the archival and database ones):

```text
.photos-ingest/
  photos-00-config.json            workspace configuration (seeded by prep, BLD-config_file)
  photos-00-workspace.lock         the workspace lock: held by every run while it plans or executes (RUL-lock_through_the_run)
  photos-00-decision-editor.lock   the decision editor's lock: one editor at a time on a workspace
  photos-00-workspace-guard        workspace root sentinel: marks the workspace as INITIALIZED (written last by prep on init)
  photos-00-sealed.json            terminal/sealed marker, written by a successful merge ALONGSIDE the guard (a separate file, not a field inside the guard) — its presence seals the workspace (BLD-seal_marker)
  photos-00-ingest.db              the workspace database: identity and metadata records and what is derived from them (live working DB, BLD-workspace_database)
  photos-00-plan-memo.db           prep-phase scratch: plan memo, what planning read of each media file (disposable, NOT part of the record)
  photos-01-accepted-changes.json  the changes to the workspace the user accepted, each by its code (BLD-accept_changes); an earlier one kept under -NNN
  photos-02-zone-table.json        the answer to whether to download the table of countries, and the copy downloaded (BLD-zone_table_question); an earlier one kept under -NNN
  photos-15-prep-ingest.db         prep-phase artifact: database image, end of prep (BLD-database_images)
  journal-*.json                   execution journals
  photos-10-prep-plan.json         prep-phase artifact: prep plan (written by `plan`, consumed by `dry-run`/`execute`; see "Canonical plan persistence" below)
  photos-11-handoff.json           prep-phase artifact: handoff manifest
  photos-15-prep-log.json          prep-phase artifact: prep's log, end of prep (BLD-prep_log_build)
  photos-16-prune-record.json      prep-phase artifact: what the latest deleting quarantine prune removed, and when (BLD-prune_record)
  photos-21-time-decisions.json    geotag-phase artifact
  photos-22-gps-drift-validation.json  geotag-phase artifact: the GPS-drift check (BLD-drift_validation)
  photos-23-gps-decisions.json     geotag-phase artifact
  photos-24-executable-plan.json   geotag-phase artifact
  photos-25-execution-summary.json geotag-phase artifact
  photos-26-complete-log.json      geotag-phase artifact: full transformation log (prep+geotag, at finalize, BLD-phase_logs)
  photos-26-geotag-ingest.db       geotag-phase artifact: database image, end of geotag (BLD-database_images)
  photos-26-finalized-media.json   geotag-phase artifact: each by-dest photo's size and mtime as finalize found it
  photos-26-archive-manifest.json  geotag-phase artifact: the archival package's manifest, at finalize (BLD-archive_manifest)
  photos-26-archive.tar.gz         geotag-phase artifact: the archival package, at finalize (BLD-archive_manifest)
  photos-30-merge-plan.json        merge-phase artifact: merge plan (written by `plan`, consumed by `dry-run`/`execute`)
  photos-31-merge-summary.json     merge-phase artifact: library-merge summary (BLD-merge_records)
  photos-35-merge-log.json         merge-phase artifact: full transformation log (prep+geotag+merge, BLD-phase_logs)
  photos-35-fingerprint-map.json   merge-phase artifact: each fingerprint another ImageMagick changed, old value to new (BLD-fingerprint_map)
  photos-35-merge-ingest.db        merge-phase artifact: database image, end of merge (BLD-database_images)
  photos-35-archive-manifest.json  merge-phase artifact: the remade package's manifest, superseding photos-26's (BLD-merge_success_sequence)
  photos-35-archive-YYYY-MM-DD-HH-MM.tar.gz  merge-phase artifact: the archival package, remade (BLD-merge_archive_name)
  executed/<plan id>/              geotag: the decision records each executed plan ran against (BLD-history_kept)
  <artifact>-NNN.<ext>             a superseded plan or decision record, kept when it was replaced (BLD-plan_backups)
  gpx/                             gpx_root, when configured to live here (BLD-gpx_root)
```

The ids in it name the items that govern each entry.
:::

:::{bld} An artifact's first digit names the phase that made it
:id: BLD-artifact_numbering
:status: ruled
:uses: DEF-control_records

The numbered artifacts SHALL follow this scheme:

```text
0X  workspace infrastructure (phase-neutral): config, guard, live database
1X  prep-phase artifacts        (for example: 10 = prep plan, 11 = handoff, 15 = prep's log + prep's database image, 16 = prune record)
2X  geotag-phase artifacts        (for example: 21–26; 26 = complete log + geotag's database image + archive manifest)
3X  merge-phase artifacts        (for example: 30 = merge plan, 31 = merge summary, 35 = merge log + fingerprint map + merge's database image + archive manifest)
```

The first digit means only the producing phase. The second is a sequence number within the phase with no
further meaning: an absent number is not reserved, not headroom and not missing, and nothing is to be inferred from a
gap. Records a phase writes together MAY share a number — `photos-15-prep-log.json` and
`photos-15-prep-ingest.db` are both the end-of-prep record, one the human-readable log and one the database image;
likewise `photos-26-complete-log.json`, `photos-26-geotag-ingest.db` and `photos-26-archive-manifest.json`, and the
`photos-35` files. The full filename — number, name and
extension — is the identifier, never the number alone; `photos-0X-*` (and `1X`, `2X`, `3X`) names a band. The
bands are unrelated to the numbered media folders `0-sources`…`6-photos-by-dest`.
:::

:::{bld} Every JSON record is written alike
:id: BLD-json_written_alike
:status: ruled
:realises: RUL-records_written_alike

Every numbered JSON record SHALL be written as `json.dumps(obj, indent=2, sort_keys=True)`, by a temporary name and an
atomic rename (`write_json_artifact`, `write_versioned_json`).
:::

:::{bld} What prep skips
:id: BLD-prep_skip_set
:status: ruled
:realises: RUL-not_inventoried, RUL-control_records_never_media, RUL-config_never_media, RUL-strays_never_processed
:uses: DEF-strays_folder

Prep SHALL skip `.photos-ingest/`, `.photos-ingest-quarantine/` and `.git` at the workspace's top level as whole
subtrees, every dot-prefixed file,
and the strays folder `1-strays/` with all its `<plan-id>` subfolders ({need}`BLD-strays_per_run`), the strays of a run
going to `1-strays/<plan-id>/`.
:::

:::{bld} A hidden folder among the photos is a blocker
:id: BLD-hidden_folder_blocker
:status: ruled
:refines: BLD-prep_skip_set
:realises: RUL-hidden_folder_among_photos_blocks

A hidden folder in a managed folder other than `0-sources` and `1-strays` SHALL not be read, and one holding any file — a link
counted — is a blocker naming it.
:::

:::{bld} A write's leftover is quarantined, or warned of in photos by destination
:id: BLD-write_leftover_quarantined
:status: ruled
:realises: RUL-write_leftovers_quarantined, RUL-write_leftover_in_by_dest_left, RUL-write_leftover_in_by_dest_warned, RUL-user_backup_is_a_stray

Prep SHALL recognise a file named `<media name>_exiftool_tmp` as the one leftover of a write, take one outside photos
by destination out of the inventory and move it to the quarantine (`exiftool_leftover`), and leave one inside photos by
destination where it is, warning of it; `<media name>_original` is a file of no media class like any other.
:::

:::{bld} Hidden files in a dump go to the quarantine
:id: BLD-dump_dotfiles_quarantined
:status: ruled
:realises: RUL-dump_hidden_files_quarantined

`_collect_dump_dotfiles` SHALL sweep to the quarantine ({need}`BLD-quarantine_layout`), as `dump_dotfile` moves, every
file of a dump area — the inbox on every run, the workspace's top level on the run that initializes it — whose own name,
or the name of a folder it lies under below the dump area, starts with a dot; at the top level it passes over the
control directory, the quarantine, `.git` and the managed folders. A link among them blocks, and a track file blocks,
left where it is ({need}`BLD-track_file_blocker`); a folder the sweep leaves holding no file is removed by the plan's
`rmdir` ({need}`BLD-folder_removals`).
:::

:::{bld} The plans' fixed paths
:id: BLD-canonical_plan_paths
:status: ruled
:realises: RUL-plan_at_fixed_place, RUL-no_plan_location_option, RUL-no_plan_no_run

The plan and decision artifacts SHALL be prep's `photos-10-prep-plan.json`, geotag's `photos-21`, `photos-22`,
`photos-23` and `photos-24`, and merge's `photos-30-merge-plan.json`, in `.photos-ingest/`: every phase's `plan` writes its file there,
`dry-run` and `execute` read it there, and no command takes a path flag for it.
:::

:::{bld} A dry run checks the saved plan as execute would, and summarises it
:id: BLD-dry_run_reads_saved_plan
:status: ruled
:realises: RUL-dry_run_summarises_the_real_plan, RUL-dry_run_validates_saved_plan

Prep's and merge's `dry-run` SHALL read the plan at its fixed path ({need}`BLD-canonical_plan_paths`), none there
stopping it with exit status 2, check it with the check their execute makes before its first change — prep's
`PlanValidator.validate_plan_preflight`, merge's `revalidate_plan_deps` —, one failing stopping it with exit status 2,
and report a summary of that plan, never each operation: its `plan_id`, its operations counted by type (prep) or its
moves and `totals` by disposition (merge), its warnings, and the plan's path — a plan holding a blocker never reaching the summary, the check refusing it with
each blocker named; prep's dry run that finds
nothing to do (`_prep_nothing_to_do`) ends 0 before it reads the plan.
:::

:::{bld} A dry run writes nothing but its locks' owners and an acceptance
:id: BLD-dry_run_writes_nothing
:status: ruled
:realises: RUL-dry_run_changes_nothing

Prep's and merge's `dry-run` SHALL write nothing but the owner records of `WorkspaceLock` and, for merge, `LibraryLock`,
and the acceptance `check_workspace` adds to `photos-01-accepted-changes.json` when given its code
({need}`BLD-accept_changes`) — the filesystem trials' scratch folders removed again ({need}`BLD-filesystem_trial`,
{need}`BLD-library_trial`): no plan, journal, summary, snapshot or move, prep's opening no `WorkspaceCache` and merge's
writing no `library_fingerprint_cache` row ({need}`BLD-library_file_fingerprinted`).
:::

:::{bld} No plan: the command names `plan`
:id: BLD-no_plan_stops
:status: ruled
:realises: RUL-no_plan_says_plan_first

`prep dry-run`, `prep execute`, `geotag execute`, `merge dry-run` and `merge execute` SHALL, finding no plan at its
fixed path ({need}`BLD-canonical_plan_paths`), stop with exit status 2 before any change, naming the missing artifact
and the phase's `plan` as the command to run first.
:::

:::{bld} A superseded plan goes aside under `-NNN`
:id: BLD-plan_backups
:status: ruled
:realises: RUL-replanning_keeps_the_prior, RUL-record_in_place_while_replaced, RUL-set_aside_plan_reported

A differing re-plan SHALL first copy the existing artifact to the shared incremental `-NNN` suffix ({need}`BLD-name_suffix`) —
`photos-10-prep-plan-001.json`, say, the copy landing under that name only whole — then replace the artifact atomically,
and announce where. Prep's plan carries an id of the run that made it ({need}`BLD-prep_replan_unchanged`); geotag's and merge's plan ids
derive from their content. The journals keep their `journal-<plan id>.json` naming; this
convention governs the plan and decision artifacts.
:::

:::{bld} A byte-identical re-plan writes nothing
:id: BLD-identical_replan_writes_nothing
:status: ruled
:realises: RUL-unchanged_replan_writes_nothing

A re-plan whose content is byte-identical to the saved artifact SHALL write nothing and back up nothing — prep's plan,
which names its run, compared as {need}`BLD-prep_replan_unchanged` gives.
:::

:::{bld} A prep plan saying the same is kept
:id: BLD-prep_replan_unchanged
:status: ruled
:realises: RUL-unchanged_replan_writes_nothing
:uses: BLD-history_kept

`prep plan` SHALL keep `photos-10-prep-plan.json` as it is, writing and backing up nothing, where the plan it has made
says what the saved one says; otherwise it writes its plan, the saved one set aside ({need}`BLD-plan_backups`). Two
plans say the same where they are equal once each is taken without its `plan_id`, wherever it appears — the quarantine
and strays paths carry it — its `created_at`, its `summary`, each operation's `operation_id`, and all of each database
effect but its action and its path: what is left is the operations, their sources, destinations, reasons,
preconditions and evidence, the blockers and warnings, the inventory, the file preconditions and the dependencies. A
kept plan an execution already began under is executed again under its id, its earlier journal set aside
({need}`BLD-history_kept`).
:::

:::{bld} A plan of the same state is the same plan
:id: BLD-plan_deterministic
:status: ruled
:realises: RUL-no_op_run_same_result

Each phase's planning SHALL make the same plan of the same workspace state: prep walks it sorted and gathers its
workers' results by path, two of its plans differing only where {need}`BLD-planning_order` says; geotag's records carry
no time of their making and `photos-24` takes its `plan_id` from the SHA-256 of its `depends_on`; merge sorts each
destination's records by `by_dest_source`, records no time of its making and takes its `plan_id` from the SHA-256 of its
`depends_on`, `destinations` and `library_root`; and every record is written with sorted keys
({need}`BLD-json_written_alike`).
:::

:::{bld} The handoff's two hashes
:id: BLD-handoff_hashes
:status: ruled
:realises: RUL-handoff_verified_by_content, RUL-run_only_refresh_restales_nothing

The handoff SHALL be `photos-11-handoff.json` in `.photos-ingest/`, which geotag checks by its `content_fingerprint` —
the content-scoped staleness key prep stamps on it ({need}`BLD-handoff_content_fingerprint`) — recomputing it and comparing it with the value in
geotag's dependency block ({need}`BLD-geotag_dependencies`). Its whole-file SHA-256 is kept as an integrity and archival
hash ({need}`DEF-archival_package`), never the dependency check.
:::

:::{bld} The workspace's top level
:id: BLD-top_level_entries
:status: ruled
:realises: RUL-top_level_only_managed, RUL-misplaced_entry_blocks, RUL-first_dump_at_top_level

The top level of an initialized workspace SHALL hold exactly the managed folders `0-sources`…`6-photos-by-dest` and
`.photos-ingest/`, `.photos-ingest-quarantine/`, `.git` and other dotfiles and dot-directories, the inbox being
`0-sources/`. Prep applies this check, geotag at startup ({need}`RUL-shape_checked_first`), merge in its preflight
({need}`BLD-merge_preflight`).
:::

:::{bld} One check of the top level for all three phases
:id: BLD-one_top_level_check
:status: ruled
:realises: RUL-top_level_only_managed, RUL-misplaced_entry_blocks

Prep, geotag and merge SHALL find a workspace's misplaced top-level entries with the one function they share,
`photos_utils.misplaced_top_level_entries`, so the three cannot disagree on what belongs there.
:::

:::{bld} Where each phase applies the shape guards
:id: BLD-shape_guards_by_phase
:status: ruled
:realises: RUL-no_links, RUL-who_checks_for_links, RUL-missing_folder_blocks, RUL-shape_checked_first, RUL-link_named, RUL-geotag_merge_check_links, RUL-missing_folder_named, RUL-empty_inbox_normal, RUL-link_never_followed, RUL-missing_folder_never_recreated

Links: prep across the tree it walks ({need}`RUL-who_checks_for_links`); geotag and merge at the workspace root and
throughout `6-photos-by-dest` at startup, by a walk that follows nothing and reads no file
({need}`RUL-geotag_merge_check_links`), and through the handoff for the rest. Missing managed folders: prep, geotag and merge alike ({need}`RUL-missing_folder_blocks`), and prep's execute
again before its first operation, so a folder lost since the plan is not made again by a move into it
({need}`RUL-missing_folder_never_recreated`). A link or a missing folder
is named in its blocker, and an empty inbox passes.
:::

:::{bld} A managed folder is there while a folder holds its name
:id: BLD-missing_folder_check
:status: ruled
:realises: RUL-empty_folder_restores, RUL-missing_folder_remedy_told

`missing_managed_folders` SHALL name each managed folder whose name at the workspace root holds no directory
(`os.path.isdir`), whatever a directory there holds — so an empty folder put back restores it, a link there being
blocked as a link ({need}`BLD-shape_guards_by_phase`) —; and each block of one — prep's shape check (`_shape_blockers`), its plan and its execute's check again before the first
operation (`validate_plan_preflight`), geotag's preflight, merge's preflight and `init-library`'s (`_shape_refusal`) —
names the folders it returns and tells the user to restore them before running again.
:::

:::{bld} A link stops a phase before its records
:id: BLD-link_blocks_before_records
:status: ruled
:realises: RUL-link_block_produces_nothing

A link SHALL stop every geotag command, merge's `plan`, `dry-run` and `execute`, and `init-library` (`_shape_refusal`)
before they write any decision record, plan or summary, exit 2; and prep's commands, one at the top level before the
scan (`_shape_blockers`) and one its walk meets deeper once the scan is done: `prep plan` names each
(a blocker beginning `LINK_BLOCKER`), saves no plan — the saved one left as it was, none set aside — writes neither
the plan memo ({need}`BLD-plan_memo`) nor the zone table's answer ({need}`BLD-zone_table_question`), and ends with exit
status 2; a link come since a plan was saved stops dry-run and execute before any change, the plan refused as stale
({need}`BLD-handoff_after_link_free_scan`).
:::

## Camera groups, derived once

:::{bld} `camera_group_key` and its version
:id: BLD-camera_group_key
:status: ruled
:realises: RUL-prep_derives_camera_group, RUL-geotag_reuses_camera_group, RUL-camera_group_in_handoff, RUL-camera_group_in_prep_records
:uses: DEF-camera_group

The key SHALL be `camera_group_key`, computed by prep from the serial, make, model and owner fields and emitted in both
the handoff manifest and SQLite ({need}`BLD-metadata_extraction`); geotag consumes and classifies it
({need}`BLD-known_camera_group`).
:::

:::{bld} Blank identity values
:id: BLD-camera_identity_values
:status: ruled
:uses: BLD-camera_group_key
:realises: RUL-prep_derives_camera_group, RUL-unidentified_files_solved_alone

Each identity field a file holds — `BodySerialNumber`, `CameraSerialNumber`, `InternalSerialNumber`, `SerialNumber`,
`Make`, `Model`, `OwnerName`, in that order — SHALL enter `camera_group_key` as its value's text with the blanks
around it stripped, the parts joined by `|`; a file whose identity fields are all absent or blank, or whose only one
reads `unknown`, has `NO_IDENTITY_KEY` (`unknown`), and is taken for a file naming no camera
({need}`BLD-unidentified_files`).
:::

:::{bld} `CAMERA_GROUP_KEY_VERSION`
:id: BLD-camera_group_key_version
:status: ruled
:realises: RUL-camera_group_derivation_versioned

The derivation of `camera_group_key` SHALL be versioned by `CAMERA_GROUP_KEY_VERSION`, recorded with each file's
metadata and in each plan's dependencies, and compared with the running code's: by prep's metadata freshness, by geotag's
plan against every file of the handoff, and by geotag's execute against its plan.
:::

:::{bld} A camera group is known when it is listed
:id: BLD-known_camera_group
:status: ruled
:realises: RUL-known_when_classified

A group SHALL be known when its key is listed under `camera_time_and_timezone_policy.device_groups` in exactly one of
`phones` (mobile) and `fixed_clock_cameras` (fixed-clock); in neither or in both, it is unknown
({need}`BLD-group_in_both_lists`).
:::

## One filename format

:::{bld} `filename_timestamp_format`
:id: BLD-filename_timestamp_format
:status: ruled
:realises: RUL-one_filename_format, RUL-filename_format_configured
:uses: DEF-timestamp_name

The format SHALL be the configuration key `filename_timestamp_format`, a `strftime` format giving a timestamp such as
`YYYY-MM-DD--HH-MM-SS`. Prep, geotag and merge read it; geotag's plans also depend on it through the filename-format
fingerprint ({need}`DEF-dependency_cascade`).
:::

:::{bld} The `-NNN` suffix
:id: BLD-name_suffix
:status: ruled
:realises: RUL-suffix_no_clobber, RUL-suffix_choice_by_phase, RUL-suffix_zero_padded

The names SHALL be `<timestamp>.ext`, else `<timestamp>-NNN.ext` with NNN three digits, zero-padded, from `001`; prep and
geotag take the lowest free, merge the one above the highest ({need}`BLD-collision_suffix`).
:::

:::{bld} The order a suffix is allocated in
:id: BLD-suffix_order
:status: ruled
:realises: RUL-suffix_deterministic

Each phase SHALL allocate the `-NNN` suffix in an order fixed by the files themselves, never by the order they are met
in, each name given added to the names taken (`allocate_suffix`, `allocate_stem`): prep over its scan sorted by path
({need}`BLD-planning_order`); geotag in the order {need}`BLD-rename_planning` gives, its last key the path; merge over
`enumerate_finalized`'s entries sorted by their path in the workspace ({need}`BLD-merge_target`), from one above the
highest suffix among the folder's names and the batch's ({need}`BLD-collision_suffix`).
:::

:::{bld} Geotag's final name, step by step
:id: BLD-geotag_final_name
:status: ruled
:realises: RUL-geotag_name_final, RUL-names_local_in_repeated_hour

Geotag SHALL compute the final name as resolved UTC → the destination's civil timezone → a local naive datetime → the
format. Two instants of the hour a zone repeats give one local time, and the name is that local time for both.
:::

:::{bld} The `UNKN_` mark
:id: BLD-untimed_mark
:status: ruled
:realises: RUL-untimed_mark_once
:uses: DEF-untimed_name

The untimed name SHALL be `UNKN_<name it came with>`, with the `-NNN` suffix when that is taken; a file whose name
already starts `UNKN_` keeps it, never marked twice.
:::

:::{bld} What prep checks a name against
:id: BLD-name_check
:status: ruled
:realises: RUL-misnamed_file_stops_prep, RUL-misnamed_file_named, RUL-set_aside_jpeg_named_as_raw, RUL-by_date_untimed_to_missing_metadata

At plan, prep SHALL check the name of every media file in the dated, missing-metadata, redundant-JPG and by-destination
folders: without its extension and `-NNN` suffix, it is the file's recorded time ({need}`RUL-recorded_time_order`)
formatted by `filename_timestamp_format`, or starts with `UNKN_` for a file with no recorded time and for every file in
the missing-metadata folder. A dated file with no recorded time is moved to the missing-metadata folder instead, and the
strays folder is not checked. A JPEG in the redundant-JPG folder whose name without its extension is that of the raw
file its prep log names ({need}`BLD-set_aside_pair_recorded`), found by its fingerprint, is rightly named.
:::

:::{bld} A file's time is read from its metadata alone
:id: BLD-time_from_metadata
:status: ruled
:realises: RUL-no_meaning_from_names

A file's time SHALL be taken by `recorded_time` from the fields exiftool reads (`RECORDED_TIME_TAGS`:
`DateTimeOriginal`, `CreateDate`, `ModifyDate`) and kept as `selected_source_naive_timestamp` with its tag; no phase
parses a time from a file's name — prep's name check formats the recorded time and compares the name with it
({need}`BLD-name_check`), and geotag takes each photo's time from its handoff record.
:::

:::{bld} A misnamed file's blocker gives the name it should carry
:id: BLD-misnamed_expected_name
:status: ruled
:realises: RUL-misnamed_file_expected_name

Prep's blocker for a misnamed file (`_misnamed_blocker`) SHALL carry the name `_expected_name` gives it: its recorded
time formatted by `filename_timestamp_format` with the file's own extension, or, with no recorded time or in the
missing-metadata folder, its name behind `UNKN_` ({need}`BLD-untimed_mark`).
:::

:::{bld} The format recorded in the handoff
:id: BLD-format_recorded
:status: ruled
:realises: RUL-format_fixed_once_named

The handoff SHALL record the format prep named the files in as `filename_timestamp_format`; prep compares it with the
configured format at plan once a file outside the inbox carries a timestamp name, and geotag and merge at their start.
:::

## The tracks, kept outside the managed folders

:::{bld} `gpx_root`
:id: BLD-gpx_root
:status: ruled
:realises: RUL-tracks_outside_managed_folders, RUL-tracks_geotag_only
:uses: DEF-tracks

The tracks' location SHALL be the configuration key `gpx_root`: a path, absolute or relative to the workspace, resolved
through links before use; empty means no tracks. It MAY be anywhere outside `0-sources` … `6-photos-by-dest` — on any
disk, or under the control directory, such as `.photos-ingest/gpx/`, which prep's skip of `.photos-ingest/` already keeps
out of the scan and the package leaves out ({need}`BLD-archive_manifest`). Geotag catalogues every `*.gpx` file beneath it ({need}`BLD-track_catalogue`). The value and the matching thresholds are read by geotag;
their detail is {need}`BLD-track_points` and {need}`BLD-anchor_matching`.
:::

:::{bld} `gpx_root` checked against the managed folders
:id: BLD-gpx_root_checked
:status: ruled
:realises: RUL-tracks_outside_managed_folders

Configuration validation, in every phase, SHALL resolve `gpx_root` against the workspace, through links, and refuse it
when it is a managed folder, lies inside one, or contains one — the workspace root among them —, or lies at or under
any other entry of the workspace's top level that is not hidden ({need}`RUL-top_level_only_managed`).
:::

:::{bld} A track file
:id: BLD-track_file
:status: ruled
:uses: DEF-tracks

A track file SHALL be a file named `*.gpx`, `*.kml`, `*.kmz`, `*.fit`, `*.tcx`, `*.nmea` or `*.igc`, in any case. Of
these geotag reads only the `*.gpx` files beneath `gpx_root`.
:::

:::{bld} Prep's blocker for a track file
:id: BLD-track_file_blocker
:status: ruled
:realises: RUL-track_files_block_prep, RUL-track_file_left_in_place

Prep SHALL raise one blocker for each track file it inventories, naming it, and leave it out of the plan
({need}`RUL-track_files_block_prep`); execute raises the same blocker for one that appeared after planning
({need}`RUL-new_file_restales_plan`).
:::

:::{bld} The GPX fingerprint
:id: BLD-gpx_fingerprint
:status: ruled
:realises: RUL-tracks_in_dependencies

The GPX fingerprint SHALL be a SHA-256 over a version tag, the ranking of the tracks, and every point in the tracks'
window ({need}`BLD-track_window`), in time order, each with its time, position, file under `gpx_root`, index, track and
segment — so a track file's bytes outside the window, and the root's own path, enter it not at all. An empty
`gpx_root`, a `gpx_root` that is not a directory, and one with a folder that cannot be listed, each give a value
of their own, the last two with a warning. It is recorded as `gpx_fingerprint` in the
`depends_on` of `photos-21-time-decisions.json`, `photos-22-gps-drift-validation.json`, `photos-23-gps-decisions.json`
and `photos-24-executable-plan.json`, and checked before each is used.
:::

## Nothing used once what it came from has changed

:::{bld} Each phase's dependencies, in full
:id: BLD-phase_dependencies
:status: ruled
:realises: INV-no_stale_use, RUL-dependencies_recorded_in_record, RUL-dependencies_validated_before_deriving

Each phase SHALL record a record's dependencies in its `depends_on` block and check them before use, as its own spec
states in full: prep in {need}`BLD-prep_dependencies`; geotag in {need}`BLD-geotag_dependencies`; merge in {need}`BLD-merge_plan`. The cascade consumes media by content fingerprints, records by their
hashes — the handoff by its content fingerprint ({need}`BLD-handoff_content_fingerprint`) —, the field-scoped
configuration hashes ({need}`DEF-config_areas`) that keep staleness surgical, and the code and tool versions that
made them.
:::

:::{bld} How a fingerprint is computed
:id: BLD-fingerprint
:status: ruled
:realises: RUL-fingerprint_survives_mutation, RUL-fingerprint_covers_every_frame, RUL-fingerprint_covers_every_stream
:uses: DEF-fingerprint

A photo's fingerprint SHALL be ImageMagick's signature — a SHA-256 of the normalized pixel stream — of its one frame, or, of a file of several frames, the SHA-256 of every frame's signature, one to a line, in order, the same whichever of the two ways of running ImageMagick took it; a video's, the `ffmpeg` MD5 of all its streams as stored, copied out without decoding (`-map 0 -c copy -copy_unknown`).
:::

:::{bld} How a hash is computed
:id: BLD-hash
:status: ruled
:realises: RUL-hash_detects_any_change, RUL-hash_is_the_dependency_check
:uses: DEF-hash

A hash SHALL be a SHA-256 over the exact bytes of a numbered JSON record or the configuration.
:::

## One loop across the phases

:::{bld} The loop's commands
:id: BLD-loop_commands
:status: ruled
:realises: RUL-finalize_explicit, RUL-more_dumps_until_merge
:uses: DEF-operator_loop, DEF-finalize

The loop SHALL run as: `prep plan`, `dry-run`, `execute`; the sort, by hand; the prep commands again; `geotag plan`, the
decision editor (`edit`) for what it asks, and `geotag plan` again until `photos-24-executable-plan.json` is ready;
`geotag execute`, which writes `photos-25-execution-summary.json`; `geotag finalize`, which writes
`photos-26-complete-log.json` and the archival package; and `merge plan`, `dry-run`, `execute`.
:::

:::{bld} Geotag runs prep itself when the inbox is empty
:id: BLD-geotag_auto_reprep
:status: ruled
:realises: RUL-prep_records_sort, RUL-geotag_plans_on_current_record, RUL-auto_reprep_moves_no_media

When the only change prep has not recorded is one {need}`BLD-reprep_pending` names and the inbox is empty, `geotag
plan` SHALL run prep's `plan` and `execute` itself, inside its own lock, saying so, before it plans. Between the two it reads the plan prep saved and, where that holds a move, a rename or a quarantine of a media file, runs no execute: it stops, the plan left for the user to inspect and carry out.
:::

:::{bld} What prep has yet to record
:id: BLD-reprep_pending
:status: ruled
:realises: RUL-prep_records_sort, RUL-geotag_plans_on_current_record

`by_dest_reprep_pending` SHALL name, from sizes and modification times alone, a photo in photos by destination the
handoff does not record at its path, one the handoff records in photos by date or by destination that is gone, or one
it records in photos by destination whose size or `mtime_ns` differs from its record: `geotag plan` stops on it with
the one re-prep blocker, and runs prep itself when {need}`BLD-geotag_auto_reprep` allows; prep's nothing-to-do guard
does not stop while it names one. It reads into no hidden folder, as prep does not, but names a hidden folder holding a file as pending, so that prep runs
and stops on it ({need}`RUL-hidden_folder_among_photos_blocks`).
:::

:::{bld} Where the loop's gates are checked
:id: BLD-loop_gates
:status: ruled
:realises: RUL-geotag_gates, RUL-sort_photos_only, RUL-development_after_merge, RUL-unfingerprinted_photo_stops_geotag

The gates SHALL be checked as follows: `geotag plan`, `execute` and `finalize` check every gate — at `execute` and
`finalize` a photo in `6-photos-by-dest` counting as recorded where the handoff records it or the plan's renames name
it, prep's other checks of its record ({need}`BLD-reprep_pending`) being the plan's own dependencies there, and a
`<photo>_exiftool_tmp` beside a photo the plan writes being left to the writer ({need}`BLD-metadata_safe_write`);
merge's preflight checks the inbox, the
development gate, that photos by date holds no photo, and that photos by destination holds only photos ({need}`BLD-merge_preflight`). A development subfolder
is one named in `destination_distribution_subfolders`. Geotag's preflight stops as well on a photo in `6-photos-by-dest` whose handoff record holds no fingerprint, named.
:::

:::{bld} Geotag's gates read the workspace as it stands
:id: BLD-geotag_gates_present_state
:status: ruled
:realises: RUL-geotag_gates_ignore_history, RUL-geotag_rerunnable

Geotag's `preflight` SHALL decide its gates from the workspace as it stands alone — the inbox, photos by date and
photos by destination as listed now, the current `photos-11-handoff.json` and prep's log, and, at `execute` and
`finalize`, the renames of the plan they carry out — reading no earlier plan, journal,
`photos-25-execution-summary.json` or `photos-26-*` record and counting no earlier run; so a workspace geotag has
planned, executed and finalized before is refused for it by none of geotag's commands, the seal aside
({need}`BLD-phases_check_seal`), each re-run setting aside the records it replaces ({need}`BLD-plan_backups`,
{need}`BLD-geotag_records_versioned`).
:::

:::{bld} A development subfolder's name, case folded
:id: BLD-development_subfolder_case
:status: ruled
:realises: RUL-development_subfolder_any_case
:uses: BLD-loop_gates

Geotag's and merge's preflights SHALL take a folder under `6-photos-by-dest` for a development subfolder when its name,
case folded, is one of `destination_distribution_subfolders`, case folded.
:::

:::{bld} Geotag marks what it wrote
:id: BLD-rerun_recognition
:status: ruled
:realises: RUL-geotag_rerun_keeps_settled, RUL-position_carries_its_method, RUL-only_corrected_time_marked

Geotag SHALL record what it wrote in the file's `GPSProcessingMethod`: the bare value beside each position it writes —
`matched`, `interpolated` or `extrapolated` for one from the tracks, within the direct-match window of a track point,
between two or past a track's end, `manual_locked` or `manual_fallback` for one the user set — and, on a photo whose
time it writes — a `metadata_time_write` in the plan — or wrote on an earlier run — its field carrying the suffix, a
position marker beside a time recorded as geotag's ({need}`BLD-time_written_recorded`), or, on a photo with no own
values pinned, any mark of geotag's — and to which it writes no position but the photo's own, the suffix `+carto-time`
appended once to the device's own value. A photo whose time is resolved to what it holds, with no mark, gets no suffix;
with no position written either, no `gps_marker_write` is planned for it. A position marker beside which the plan
places no position gives way to the device's own value, suffixed only so. Any other value is the device's own, and the
GPS beside it native.
:::

:::{bld} A file's own values are pinned before geotag first writes it
:id: BLD-original_values_pinned
:status: ruled
:realises: RUL-geotag_rerun_keeps_settled

Before geotag's first write to a file, execution SHALL pin its own recorded time, its `DateTimeOriginal` and
`CreateDate` with their offset tags, its position and `GPSProcessingMethod` in an original-values ledger keyed by
fingerprint — the database's `original_values`, where a photo's own values ({need}`DEF-own_values`) are pinned —
once, unless it already carries geotag's mark; a later plan decides about a pinned file from those values
and plans only the writes that differ from what it holds ({need}`BLD-decided_from_own_values`).
:::

:::{bld} The times geotag writes are recorded beside the pin
:id: BLD-time_written_recorded
:status: ruled
:realises: RUL-changed_time_stops_plan
:uses: BLD-original_values_pinned

Before it writes a time to a file whose own values are pinned, execution SHALL record the `DateTimeOriginal` and
`OffsetTimeOriginal` it writes beside the pin in the original-values ledger, keeping every one it has recorded there,
so a write interrupted after it landed is known as geotag's own.
:::

:::{bld} A plan stops on a time changed since geotag wrote it
:id: BLD-changed_time_blocks
:status: ruled
:realises: RUL-changed_time_stops_plan
:uses: BLD-time_written_recorded

The executable plan SHALL be `blocked` by a file with pinned values whose `DateTimeOriginal` and `OffsetTimeOriginal`
are neither the pinned pair — the true time the ledger keeps for it, where it keeps one
({need}`BLD-changed_time_kept_pinned`) — nor one the ledger records geotag writing, and whose question photos-21 holds no answer to
in effect ({need}`BLD-changed_time_question`), its blocker naming the file, the pair it holds, the last pair geotag wrote
to it — or that geotag wrote it no time — and its pinned pair; a file with no pin is not checked, and only those two
fields are compared.
:::

:::{bld} photos-21 asks of each changed time, by its photo
:id: BLD-changed_time_question
:status: ruled
:realises: RUL-changed_time_asked, RUL-every_question_answerable_by_hand
:uses: BLD-changed_time_blocks

Each file such a pair blocks SHALL be asked about in photos-21, in its destination's `changed_times` keyed by its path:
the cell names its `content_fingerprint`, its `held_time`, the last pair geotag wrote (`geotag_wrote`, or null) and its
`own_time` — the pinned pair, or the true time kept for it — and asks `user_decision.keep` — `new`, keep the time it holds, or `geotag`, take back geotag's —
with `answered_for`, the `held_time` it is given for. The answer is found again by the file's fingerprint and is in
effect (`effective_answer`) while `answered_for` is the pair the file holds, and, for `new`, while that pair holds a
time; another `keep`, or an answer with no `answered_for`, is a blocker; one given for another pair is
`stale_user_decision`. While a cell has no answer in effect it requires input, and photos-21 is not complete.
:::

:::{bld} A time kept is resolved by its destination's zone
:id: BLD-changed_time_kept
:status: ruled
:realises: RUL-changed_time_kept_is_true
:uses: BLD-changed_time_question, BLD-resolved_utc, BLD-local_time_readings, BLD-other_time_fields_written

A file whose answer in effect is `new`, or whose pin keeps a true time ({need}`BLD-changed_time_kept_pinned`), SHALL
be resolved from that pair's `DateTimeOriginal`, its recorded time, read by its destination's timezone
(`kept_true_time`) and by no cell's offset — a time the zone skips or repeats asked in `local_time_readings` as any
time the zone reads — its time write, that time with the zone's offset and its other time fields, planned as any
corrected time's.
:::

:::{bld} A time kept is left out of the clock's evidence
:id: BLD-changed_time_kept_not_anchor
:status: ruled
:realises: RUL-kept_time_not_clock_evidence
:uses: BLD-changed_time_kept, BLD-offset_buckets

A file resolved from a kept true time SHALL be left out, as a time geotag corrected is, of the photos its camera
group's offset cells are built from — anchors, fix times and recorded offsets — and of the drift check, of the photos
set against its destination's timezone, of the unreadable offset tags and of the question of files naming no camera.
:::

:::{bld} A kept time's offset tag that its zone does not give
:id: BLD-changed_time_kept_tag_noted
:status: ruled
:realises: RUL-kept_time_tag_disagreement_told, RUL-kept_time_tag_disagreement_recorded
:uses: BLD-changed_time_question

Each `changed_times` cell whose `held_time` holds a time and an `OffsetTimeOriginal` that is an offset, and whose
destination's timezone gives another at that time — neither of its two, at a time it skips or repeats — SHALL hold
`offset_tag_disagrees`: `recorded_offset_seconds`, `timezone` and `timezone_offsets_seconds`; `geotag plan` warns of
each after writing photos-21. Kept, the time is read by the zone still.
:::

:::{bld} A time kept is recorded beside the pin at execution
:id: BLD-changed_time_kept_pinned
:status: ruled
:realises: RUL-changed_time_kept_is_true, RUL-kept_time_holds_while_answer_stands
:uses: BLD-changed_time_kept, BLD-original_values_pinned

The executable plan SHALL carry each kept pair, with its file's `content_fingerprint`, under `true_times_kept` by the
file's path, which execution writes into the file's pin in the original-values ledger as its `true_time` before any
write, while the file still holds that pair, the pinned own values staying — so every later plan resolves the file
from it, and asks nothing of the file holding it or a pair geotag wrote — while the answer stands: photos-21 keeps the
file's `changed_times` cell, `keep` `new` for the kept pair, asking nothing. Its answer withdrawn there — `keep` no
longer `new`, `answered_for` empty or the kept pair — the plan decides from the pinned own values without it, so the
file's time is asked about again and nothing is planned until answered; answered otherwise, the plan lists the file
under `true_times_dropped`, and execution takes the `true_time` out of its pin before any write.
:::

:::{bld} A time taken back is planned like any other
:id: BLD-changed_time_restored_written
:status: ruled
:realises: RUL-changed_time_restored
:uses: BLD-changed_time_question, BLD-decided_from_own_values

A file whose answer in effect is `geotag` SHALL be planned as before the change — from its pinned values, or the true
time its pin keeps — its time write planned over the pair it holds as any write that differs from what a file holds.
:::

:::{bld} A re-run treats a marked file as geotag's work
:id: BLD-marked_file_rerun
:status: ruled
:realises: RUL-geotag_rerun_keeps_settled, RUL-rerun_rederives_written_position

On a re-run, a file with no pinned values carrying a position marker or the suffix SHALL be resolved from its own time
and offset tag with no clock offset, as no clock anchor and in no drift check, a camera group's offset cells being built
from its unmarked files alone. A file with a position marker counts as having no native GPS and is placed again; one now
placed nowhere has geotag's position and marker cleared and carries the suffix alone.
:::

:::{bld} A re-run plans only the writes and renames that differ
:id: BLD-rerun_writes_only_differences
:status: ruled
:realises: RUL-geotag_rerun_keeps_settled, RUL-withdrawal_recomputes_time_and_name

A write SHALL be planned only where the file does not already hold its value, names being recomputed from the
destination's local time, a file already so named getting no rename ({need}`BLD-rename_planning`,
{need}`BLD-rerun_recognition`).
:::

:::{bld} Each photo as finalize found it
:id: BLD-finalized_media
:status: ruled
:realises: RUL-merge_refuses_changed_since_finalize

`geotag finalize` SHALL write `photos-26-finalized-media.json`, giving each photo in photos by destination, under its
final path, its size and modification time, and as `handoff_content_fingerprint` the handoff's content fingerprint
({need}`BLD-handoff_content_fingerprint`) as finalize found it; merge's preflight refuses when a photo still there
differs from it, when the handoff's content fingerprint is no longer the one it holds, or when the record is missing.
:::

## Change only what needs changing

:::{bld} What each phase reuses
:id: BLD-idempotency
:status: ruled
:realises: RUL-reuse_valid_work, RUL-decision_kept, RUL-rerun_asks_only_affected, RUL-rerun_does_what_changed

Each phase SHALL reuse what is still valid: prep, the cached fingerprint and metadata of a file whose size and
modification time are unchanged, carrying a moved file's identity forward without reading it ({need}`RUL-moved_file_carried`), a plan never executed leaving its fingerprints and metadata for the next plan to reuse
({need}`RUL-plan_memo_kept`); geotag decides from no photo it reads,
taking every photo's metadata from prep, works out its results again on each run — a result that comes out the same
leaving everything that depends on it as it is — keeps each decision whose target is unchanged
({need}`RUL-decision_kept`), and reads only a track file new or changed since the catalogue recorded it, or one the
tracks' window has grown into, taking the rest from the points the catalogue keeps ({need}`BLD-track_catalogue`); merge, a library file's fingerprint while its size and
modification time are unchanged ({need}`BLD-library_file_fingerprinted`). Planning thus fingerprints (ImageMagick
`identify`, `ffmpeg`), extracts metadata (`exiftool`) and parses GPX only for new or changed inputs — the checks
execution makes before it changes a file aside. Each phase's own
consequences are in its spec:
{need}`RUL-no_op_run`, {need}`RUL-geotag_execution_resumable` and {need}`RUL-merge_resumable`.
:::

:::{bld} Staleness follows the field-scoped hashes
:id: BLD-staleness_by_field_fingerprints
:status: ruled
:realises: RUL-remake_only_what_depends

Staleness SHALL follow the dependencies each record carries ({need}`DEF-dependency_cascade`): a plan depends on the
whole configuration's hash, a costly result on the hash of the areas it reads.
:::

:::{bld} An operation only where the file differs
:id: BLD-operation_only_where_different
:status: ruled
:realises: RUL-mutate_on_difference, RUL-no_op_run, RUL-no_op_run_reports_reuse

A file's operation SHALL be planned only where the file does not already hold the target: prep does not move or rename a
file already in place, geotag plans no write a file already holds and recomputes an already-final name to itself
({need}`BLD-rename_planning`, {need}`BLD-rerun_writes_only_differences`), and merge records a photo already in the
library as already present ({need}`RUL-collision_same_content`).
:::

## Nothing changes that the user did not write down

:::{bld} Where the decisions live
:id: BLD-decision_records
:status: ruled
:realises: RUL-user_writes_decisions, RUL-decision_fields_laid_out

The decisions SHALL live in the `user_decision` fields of geotag's `photos-21`, `photos-22` and `photos-23`, each field
created by geotag and preserved across regeneration ({need}`RUL-decision_stage_writes_record`,
{need}`RUL-decision_kept`), and in `fingerprint_mismatches` of `photos-25-execution-summary.json`, the decision editor
writing only those fields, in the configuration a camera group's class and its several bodies
({need}`BLD-editor_answers_every_question`), and, in `photos-02-zone-table.json`, the answer to whether to download
the table of countries ({need}`BLD-editor_answers_zone_table`).
:::

:::{bld} How a change is traced to its decision
:id: BLD-change_traced
:status: ruled
:realises: RUL-cause_locatable, RUL-decision_revisable

A change SHALL be traced from its decision record through the `depends_on` fingerprints ({need}`DEF-dependency_cascade`)
to the executable plan and the run's journal ({need}`BLD-prep_journal`; {need}`BLD-geotag_dependencies`,
{need}`BLD-geotag_execution`). Merge takes no decision; its placement is a fixed rule over recorded inputs, recorded the
same way ({need}`BLD-merge_journal_resume`, {need}`BLD-merge_records`).
:::

:::{bld} Every plan decides from a photo's own values
:id: BLD-decided_from_own_values
:status: ruled
:realises: RUL-withdrawal_undoes, RUL-withdrawn_derived_position_derived_again, RUL-decision_revisable, RUL-wrong_choice_needs_no_hand_repair

Every plan SHALL decide about a photo from its own values, pinned before geotag first wrote to it
({need}`BLD-original_values_pinned`), so a withdrawn manual position is undone like any decision: the photo is placed
again, its own pinned position written back where it has one (a `metadata_gps_write` of origin `restore_own`), or
geotag's position cleared; an automatic position is recomputed, never rolled back.
:::

## The record of what was done, kept beyond the workspace

:::{bld} The per-phase logs
:id: BLD-phase_logs
:status: ruled
:realises: RUL-record_whole_each_phase, RUL-carry_forward_by_copy

Each phase SHALL write its log: prep `photos-15-prep-log.json` at the end of every prep execution that
succeeds ({need}`BLD-prep_log_build`), and of one that fails, its changes by hand alone
({need}`BLD-workspace_changes_logged`); geotag's
finalize copies it to `photos-26-complete-log.json` and appends each photo's geotag steps
({need}`BLD-geotag_log_steps`); merge copies that to `photos-35-merge-log.json` and appends its own.
:::

:::{bld} Finalize keeps the steps of a photo no longer in photos by destination
:id: BLD-finalize_keeps_steps_of_gone
:status: ruled
:realises: RUL-finalize_keeps_steps_of_photo_gone
:uses: BLD-phase_logs, BLD-geotag_records_versioned

Finalize's `build_complete_log` SHALL continue the entry of each photo of prep's log that is not in photos by destination
— a photo merge placed, or one taken out by hand — from the `photos-26-complete-log.json` it is about to set aside
(`previous`): the steps of `phase` `geotag` that log's entry of the fingerprint holds appended to prep's journey, and
each field prep's entry lacks added, nothing of prep's changed; a log that cannot be read gives nothing, and stays among
the copies set aside.
:::

:::{bld} A copied log carries the earlier one unchanged
:id: BLD-log_copy_checked
:status: ruled
:realises: RUL-carry_forward_by_copy, RUL-log_entry_append_only

Each copy SHALL carry the earlier log unchanged — every entry, every field and every step as it was, a phase only adding
— which finalize and merge check: a copy that would change the earlier record is not written, and merge refuses while
`photos-26-complete-log.json` no longer carries `photos-15-prep-log.json` so, or cannot be read.
:::

:::{bld} Prep's log is checked against the handoff
:id: BLD-prep_log_checked
:status: ruled
:realises: INV-no_stale_use, RUL-unchecked_counts_as_changed, RUL-finalize_on_vouched_log, RUL-merge_on_vouched_log

`geotag finalize` and merge's `plan`, `dry-run` and `execute` SHALL stop while `photos-15-prep-log.json` is not the
log the handoff vouches for ({need}`BLD-prep_log_vouched`) — missing, unreadable, its SHA-256 other than
`depends_on.prep_log`'s, or the handoff recording none — through the shared `prep_log_blocker`: finalize, exit 2, before
it writes any record of the package, merge among its gathered preconditions.
:::

:::{bld} Each phase's records stay on disk
:id: BLD-job_records_kept
:status: ruled
:realises: RUL-record_whole_each_phase

Each phase's records — prep's handoff and log, geotag's decision, plan and execution-summary records, merge's
summary — SHALL stay on disk, as do every pass's plan and journal and the decision records each execution kept
({need}`BLD-history_kept`).
:::

:::{bld} The code's hash
:id: BLD-code_fingerprint
:status: ruled
:realises: RUL-plan_carried_out_by_its_code

The code's hash, `code_fingerprint` — a field named before *hash* was kept for exact bytes — SHALL be the SHA-256 over the files of the `cartographer` package the
zipapp ships, as loaded — from the zipapp or a checkout, which agree — each one's path and bytes in path order. Prep's
plan records it as `code_fingerprint`, compared at execute and dry run after the plan's schema version and command and
before its operations; geotag's executable plan and merge's plan record it in their `depends_on`, a plan recording
another value or none stale at dry run and execute alike.
:::

:::{bld} Which phase writes which record
:id: BLD-record_ownership
:status: ruled
:realises: RUL-phase_writes_own_records, RUL-config_writers
:uses: BLD-artifact_numbering, BLD-init_library_writes_library_root

A phase SHALL write only records in its own number band of the numbering scheme: prep `photos-1X`, geotag `photos-2X`,
merge `photos-3X`, and on success the seal, `photos-00-sealed.json`, which merge alone writes; prep writes the guard
`photos-00-workspace-guard`; each phase writes its own plan's journal `journal-<plan id>.json`; geotag's execute writes
`executed/<plan id>/` copies of the decision records. The configuration and
the database are phase-neutral, each with its own writers' rule: prep seeds
the configuration, which `init-library` may later extend by `library_root` alone
({need}`BLD-init_library_writes_library_root`) and the decision editor by a camera group's class and its naming as
several bodies alone ({need}`BLD-editor_writes_device_groups`, {need}`BLD-editor_marks_several_bodies`); prep writes
the database's cache and identity rows while geotag and merge write only their own regions of it, every execution the
record of the state it leaves and a prune that deletes that record's rows of what it removed
({need}`BLD-workspace_database`); `photos-01-accepted-changes.json` is written by any checking command
({need}`BLD-accept_changes`) and `photos-02-zone-table.json` by `prep plan` ({need}`BLD-zone_table_question`) and by
the decision editor, which records the same answer ({need}`BLD-editor_answers_zone_table`); and the editor writes, of geotag's records, the user's answers
alone. Bundling copies of every phase's records into
the archival package reads them, and is no write.
:::

:::{bld} What a plan writes
:id: BLD-planning_writes
:status: ruled
:realises: RUL-planning_changes_no_media, RUL-planning_writes_only_its_records

A phase's `plan` SHALL carry out none of its operations, writing — beside its locks, the control directory its lock
makes on a first run ({need}`BLD-control_dir_by_prep_only`), and `photos-01-accepted-changes.json` where it is given an
accepting code ({need}`BLD-accept_changes`) — only: prep, `photos-10-prep-plan.json`, the plan memo
({need}`BLD-plan_memo`), `photos-02-zone-table.json` ({need}`BLD-zone_table_question`) and, on the first run, the seeded
`photos-00-config.json` ({need}`BLD-seed_before_fingerprints`), opening `photos-00-ingest.db` read-only
(`WorkspaceCache(read_only=True)`); geotag, `photos-21` to `photos-24` and, in `photos-00-ingest.db`,
`resolved_utc_cache` and the track catalogue ({need}`BLD-track_catalogue`); merge, `photos-30-merge-plan.json` and the
rows of `library_fingerprint_cache` ({need}`BLD-library_file_fingerprinted`); each record it replaces set aside under
`-NNN` ({need}`BLD-plan_backups`). The prep execution geotag's plan may run is prep's ({need}`BLD-geotag_auto_reprep`).
:::

:::{bld} The package: the control directory, archived with its manifest
:id: BLD-archive_manifest
:status: ruled
:realises: RUL-finalize_non_destructive, RUL-package_contents, RUL-package_self_describing, RUL-package_lists_contents, RUL-config_archived, RUL-database_archived, RUL-scratch_database_not_archived

`geotag finalize` SHALL write `photos-26-complete-log.json` and the database image `photos-26-geotag-ingest.db`, then
list every file of the control directory but the transient ones — locks, `.tmp-` files and the editor's `<record>.tmp`
write temporaries, SQLite's `-journal` files, the
plan memo `photos-00-plan-memo.db`, and any `*-archive.tar.gz`, its `-NNN` copy or merge's package
({need}`BLD-merge_archive_name`) — and but the tracks' folder where
`gpx_root` lies inside it, or the track files where `gpx_root` is the control directory itself ({need}`BLD-gpx_root`) —
with its SHA-256 and path in
`photos-26-archive-manifest.json`, recording the workspace's identity — the init run id prep wrote in the guard — with
the folder's name beside it, and the plan and execution ids, and archive those files and the manifest into
`photos-26-archive.tar.gz` in the control directory, by a temporary name and an atomic rename — besides `photos-26-finalized-media.json` ({need}`BLD-finalized_media`) and
the `-NNN` copies of its earlier records, writing nothing else but what the workspace check records of an acceptance
({need}`BLD-accept_changes`),
and requiring a ready plan whose execution succeeded ({need}`BLD-finalize_preconditions`). Merge's repackaging does the same
into `photos-35-archive-manifest.json` and its own package ({need}`BLD-merge_success_sequence`,
{need}`BLD-merge_archive_name`).
:::

:::{bld} Merge's package manifest
:id: BLD-merge_archive_manifest
:status: ruled
:realises: RUL-package_self_describing, RUL-merge_repackages
:uses: BLD-archive_manifest

`photos-35-archive-manifest.json` SHALL hold `artifact_type` `archive_manifest`, its `artifact_name`, `schema_version`
1, the workspace's folder name as `workspace` and its identity as `workspace_id`, the merge plan's `plan_id`, the merge
run's id as both `execution_id` and `merge_run_id`, `supersedes` naming `photos-26-archive-manifest.json`, `contents` —
each file it lists keyed by its path in the control directory, with its path in the workspace (`path`) and its
`sha256` — and `run_metadata.generated_at`, the merge run's start.
:::

:::{bld} The log's format
:id: BLD-log_format
:status: ruled
:realises: RUL-log_entry_grows, RUL-log_keyed_by_fingerprint, RUL-log_cites_decisions, RUL-log_human_readable, RUL-no_log_entry_for_other, RUL-log_step_names_run, RUL-log_carries_name_chain, RUL-log_stably_ordered

Each log SHALL be pretty-printed JSON with sorted keys, every step naming its `run`, its `photos` keyed by the content fingerprint
(`content_fingerprint`), each entry carrying where each phase left the photo — `prep_path`, written by prep and updated
by every prep run; `geotag_path`, by finalize, its by-dest folder under the name its last final rename gave it;
`library_path`, by merge, a list — and a `journey` of steps, each step naming its `phase` and `action`, a move or rename its
`from` and `to` — merge's placement its `from` and `library_path` ({need}`BLD-merge_log_steps`), the first step's
`from` being the photo's path in the dump — and, where a decision caused it, a
`because` naming the decision exactly: a clock offset its `photos-21` cell, with its day where the camera's photos there
span days (`camera_group_time_decisions.<group>@<date>`), or the `photos-22` drift confirmation whose validated offset
replaced it; a time kept as the true time its entry of the destination's `changed_times`
(`changed_times[<path>]`); a time a date fallback gave the `date_fallback` cell of the destination it was written at;
a timezone its destination's cell; a manual position the photo's chosen position among `photos-23`'s review items or
the destination's folder fallback, with the destination it is inherited from where it is inherited.
:::

:::{bld} Geotag's steps in the log
:id: BLD-geotag_log_steps
:status: ruled
:realises: RUL-log_entry_grows, RUL-log_records_gps_reverts, RUL-log_records_time_replaced, RUL-log_records_other_times_replaced, RUL-log_records_null_island_replaced

Geotag's steps SHALL be `clock_offset_applied` (its `offset_seconds` with an `offset_description` in words, such as
"camera clock 1 h 55 min ahead of UTC"), `resolved_utc`, `timezone_resolved`, `time_written` (with its `writes`, the
`pre_state` it replaced — the value each field it writes held — the field `read_from` and the `rule`, from the plan),
`true_time_kept` (the time the user kept as the photo's true time, its `value`, from the plan's `true_times_kept`),
`date_fallback_applied` (the date fallback that gave a photo with no recorded time its time: its `value` as the user
wrote it, the day it was `filled` to and the cell it was written in as `because`, from the time write's provenance),
`gps_written` (with its
origin, method and, for a manual position, the photo's own position given back or one written over a position the
device wrote that is none of the photo's own, the `pre_state` it replaced, from the plan), `gps_cleared` (a position geotag
wrote and no longer places, with that position, from the plan, and the method left), `gps_preserved` and `final_rename`,
each naming its `run`; finalize takes them from every executed pass — each superseded `photos-24` whose journal shows it
ran, oldest first, matched by fingerprint — before the current plan's, from the provenance each time write carries.
:::

:::{bld} Merge's step in the log
:id: BLD-merge_log_steps
:status: ruled
:realises: RUL-log_entry_grows, RUL-log_step_names_run, RUL-merge_records_landing, RUL-shared_fingerprint_each_merged
:uses: BLD-log_format, BLD-phase_logs

Merge SHALL append to the `journey` of each photo it placed or found already in the library one step: `phase`
`merge`; its `run`, the merge plan that placed it — the earlier one for a photo a re-plan carried forward
({need}`BLD-merge_carry_forward`); `action` `placed`, or `already_present`; `from`, its path in photos by destination;
`library_path`, its place in the library; and `renamed_for_library`, whether it took a name of its own there — setting
the entry's `library_path` to a list, sorted: that place, or, where photos sharing the entry's fingerprint were each
merged, the place of each, each step naming its own.
:::

:::{bld} The journals and the decisions each execution used are kept
:id: BLD-history_kept
:status: ruled
:realises: RUL-history_retained, RUL-log_cites_decisions, RUL-prep_journal_kept

Each plan's journal SHALL be kept as its own `journal-<plan id>.json` — prep's, where the plan is executed again,
first copied to the next free `journal-<plan id>-NNN.json` (`backup_existing_artifact`) — each geotag execution keeping the decision records its
plan depended on, verified by hash, in `executed/<plan id>/`, which a step's `because_record` and
`because_record_sha256` name.
:::

:::{bld} A log that cannot rebuild a journey is marked partial
:id: BLD-partial_log_marked
:status: ruled
:realises: RUL-partial_history_shown

A log whose kept history cannot rebuild a journey SHALL be marked partial: prep marks its log partial and warns when its
history cannot rebuild a journey ({need}`BLD-prep_log_build`); geotag's finalize marks `partial` the entry of a photo carrying geotag's
mark whose own values the workspace never pinned, with a `history_incomplete` step of its own saying why, and names in
the log's `warnings`, the log then `partial`, any pass whose journal is kept but whose plan is missing.
:::

:::{bld} The database: its file and its writers
:id: BLD-workspace_database
:status: ruled
:realises: RUL-one_database, RUL-database_is_record, RUL-database_regions_disjoint, RUL-other_databases_scratch, RUL-finalize_reads_database
:uses: BLD-record_ownership

The workspace database SHALL be SQLite, `photos-00-ingest.db` in `.photos-ingest/`, written by: prep, of the file and
metadata caches (`file_cache`, `metadata_cache`) and their version row (`meta`), through its single-writer path (execute's main
thread); geotag, of the resolved-UTC cache (`resolved_utc_cache`), the values each photo held before geotag first wrote
to it and the times geotag wrote to it (`original_values`, {need}`BLD-original_values_pinned`,
{need}`BLD-time_written_recorded`), and the catalogue of the tracks with the points kept and the tracks each executed plan
used (`gpx_track_files`, `gpx_track_points`, `gpx_track_use`, {need}`BLD-track_catalogue`); merge, of the library-file fingerprint cache
(`library_fingerprint_cache`, keyed by the library file's absolute path with its size and modification time); every
execution, of the record of the state it leaves the workspace's files in (`workspace_record`, {need}`BLD-workspace_record`)
and the `meta` rows that name it (`workspace_record_id`, `executions_unrecorded`); and a prune that deletes, of the
`workspace_record` rows of what it removed. Finalize only reads it: the rows its log is made from
(`GeotagCache.get_rows`) and the image it takes (`write_db_snapshot`, a `VACUUM INTO` a new file). Where each
photo landed is in merge's
JSON records, not the database. The other database is scratch, re-derivable and deletable at any time: prep's
plan memo, `photos-00-plan-memo.db` ({need}`BLD-plan_memo`).
:::

:::{bld} The database images and how each is captured
:id: BLD-database_images
:status: ruled
:realises: RUL-database_image_each_phase, RUL-database_image_whole, RUL-image_never_working_data, RUL-images_archived, RUL-image_capture_atomic, RUL-image_untouched_by_failed_run, RUL-image_untouched_by_other_phase

The images SHALL be `photos-15-prep-ingest.db`, written when prep writes its handoff and log;
`photos-26-geotag-ingest.db`, written by finalize with the complete log; and `photos-35-merge-ingest.db`, written when
merge succeeds, before it repackages — each captured under the workspace lock by `VACUUM INTO` a `.tmp-` name in the
control directory, checked with `PRAGMA quick_check`, then renamed over the phase's earlier image. The run succeeds,
for the image ({need}`RUL-image_untouched_by_failed_run`), once the image is captured: a finalize or a merge whose
package fails after it leaves the new image in place, for the next success to capture again.
:::

## Merge: the library kept, the workspace sealed

:::{bld} Where merge looks in the library
:id: BLD-merge_collision
:status: ruled
:realises: RUL-library_not_scanned
:uses: BLD-workspace_database

Merge SHALL map each photo by destination to its place under `library_root`, and list only the folders its photos go to
— for the names taken there — and the library's top folder, for temporary copies a crash of its own left
({need}`BLD-temp_sweep`).
:::

:::{bld} A library file in the way is fingerprinted, through a cache
:id: BLD-library_file_fingerprinted
:status: ruled
:realises: RUL-collision_by_content, RUL-library_file_read_once, RUL-collision_same_content, RUL-library_file_rechecked_before_removal, RUL-engine_change_is_checked, RUL-library_fingerprint_kept

Where a file is there, merge SHALL fingerprint it — from `library_fingerprint_cache` when its path, size and
modification time match a row taken by this build's photo method under the current, known ImageMagick version,
otherwise by decoding it and storing the row — and compare it with the incoming photo's fingerprint — prep's, or its value under the ImageMagick now in use where
{need}`BLD-changed_fingerprint_mapped` maps it. A file
whose name differs from the target's only in case is such a file: the same content is already present at its name.
Only planning writes these rows; execute fingerprints afresh and writes no row.
:::

:::{bld} A different photo under a taken name takes the suffix above the highest
:id: BLD-collision_suffix
:status: ruled
:realises: RUL-collision_different_content, RUL-merge_suffix_above_highest

An incoming photo whose name is taken by different content SHALL take, in the shared suffix convention
({need}`BLD-name_suffix`), the suffix one above the highest its name's root carries — the root its own name less any
`-NNN` it already carries — among the names in its library folder and those of every incoming photo bound for that
folder, passing over one taken there without regard to case; the library's own name keeps its bare form.
:::

:::{bld} Every library file at a photo's place is compared
:id: BLD-one_library_file_compared
:status: ruled
:realises: RUL-collision_by_content, RUL-collision_same_content, RUL-same_pixels_other_file_blocks, RUL-unsettled_collision_blocks, RUL-library_mirrors_destinations

Merge SHALL compare with each photo every library file at its place — the one under the photo's own name, then,
in sorted order, those whose names differ from it only in case (`_at_place`): the photo is already in the library
where any of them holds it byte for byte; it is blocked where none does and one cannot be fingerprinted or compared, or
holds the same picture in other bytes; and only where none is the photo does it take a name of its own beside them.
:::

:::{bld} The library's mark
:id: BLD-library_marker
:status: ruled
:realises: RUL-library_known_by_mark, RUL-library_mark_made_by_setup, RUL-library_mark_required, RUL-library_mark_idempotent

A library SHALL be marked by an empty `.photos-library` file in `library_root`, which `is_library` tests with
`os.path.isfile` and `merge init-library` alone creates, with `O_CREAT|O_EXCL`, leaving one already there as it is.
:::

:::{bld} A library is bound to no workspace
:id: BLD-library_bound_to_no_workspace
:status: ruled
:realises: RUL-library_takes_many_workspaces

A library SHALL name no workspace: its mark `.photos-library` is empty and tested alone by `is_library`,
`merge init-library` leaves a mark already there as it is, and the seal a merge writes is the workspace's own
`photos-00-sealed.json` ({need}`BLD-seal_marker`); so a merge from any workspace whose `merge.library_root` names a
marked library proceeds there, one at a time under `LibraryLock` ({need}`BLD-library_lock`), each photo set against the
files already at its place ({need}`BLD-one_library_file_compared`).
:::

:::{bld} `validate_merge_config` checks the library's place
:id: BLD-library_root_validated
:status: ruled
:realises: RUL-library_place_checked, RUL-library_outside_every_workspace

`validate_merge_config` SHALL require `merge.library_root` to be non-empty and to resolve to an existing directory that is neither the workspace nor inside it nor holds it; `library_workspace_error`, called by merge's preflight and by every `init-library` that marks a library, refuses one that is a workspace, lies inside one — any folder above it holding a `.photos-ingest` directory, initialized or not — or holds one among its immediate folders.
:::

:::{bld} Merge makes a destination's folder as it places a photo
:id: BLD-library_folders_made
:status: ruled
:realises: RUL-library_creates_only_placements

Merge SHALL create a missing destination directory under `library_root` with `os.makedirs` as it places a photo there.
:::

:::{bld} The library holds no record of merge's
:id: BLD-library_holds_no_record
:status: ruled
:realises: RUL-library_no_database

Merge SHALL keep what it records of the library in the workspace — the library files' fingerprints in
`library_fingerprint_cache` of `photos-00-ingest.db` ({need}`BLD-workspace_database`), its plan, journal and summary in
`.photos-ingest/` — and write into `library_root` only the photos it places and the folders it makes for them
({need}`BLD-library_folders_made`), its `.tmp-xdev-*.part` copies ({need}`BLD-cross_fs_temp`), the lock file
`.photos-merge.lock` ({need}`BLD-library_lock`) and the trial's scratch folder, removed again
({need}`BLD-library_trial`); `init-library` alone adds the empty mark `.photos-library` ({need}`BLD-library_marker`).
:::

:::{bld} The library lock
:id: BLD-library_lock
:status: ruled
:realises: RUL-library_lock, RUL-library_lock_fail_fast, RUL-library_confirmed_before_lock, RUL-library_lock_holds_only_holder, RUL-library_lock_stale_recovered

The library lock SHALL be `LibraryLock`: an exclusive, non-blocking `flock` on `.photos-merge.lock` in `library_root`,
recording its holder's `pid`, `started_at` and `host` and nothing else, released by the kernel when its process dies,
the file never deleted; merge's `plan`, `dry-run` and `execute` take it after the workspace lock and after the
preflight's `validate_merge_config` and `is_library` checks, and hold it to their end, one that cannot take it stopping
with exit status 1.
:::

:::{bld} Merge's move: one rename, or copy, verify, rename and remove
:id: BLD-merge_move
:status: ruled
:realises: RUL-library_never_altered, RUL-merge_moves, RUL-unplaced_photo_stays, RUL-merge_removes_once_placed

Each photo SHALL move into its place without overwriting it: on the library's own filesystem by a single rename that
refuses an existing name; across filesystems by a copy to a temporary name beside its place, checked byte for byte against
the photo, renamed into the place only if it is still free, the rename made durable, and only then removed from photos
by destination.
:::

:::{bld} A place found taken at execute
:id: BLD-merge_move_place_taken
:status: ruled
:refines: BLD-merge_move
:realises: RUL-target_free_at_execute, RUL-collision_same_content

A place found taken at execute SHALL make the photo already present where it holds the planned content, and block the
photo where it holds other content — the plan's alternative name used only where the plan recorded one.
:::

:::{bld} Merge's journal, and how a re-run resumes
:id: BLD-merge_journal_resume
:status: ruled
:realises: RUL-merge_resumable, RUL-resume_rechecks_library, RUL-resume_blocks_missing
:uses: BLD-placed_bytes_journalled

The journal — one per plan, `journal-<plan id>.json`, written by each execute before its first move, so that it exists
from when an execute of the plan began, a later execute of the same plan carrying the earlier's
confirmations into it and writing it again whole with each of its own, `updated_at` that execute's start — SHALL record
each confirmed photo, a re-run taking a place already holding the planned content, fingerprinted again, as done, and
removing the workspace copy if it remains; a photo whose workspace copy is gone counts as done only once its place is
checked again ({need}`BLD-placed_bytes_journalled`) and found to hold it, and is blocked otherwise — the journal is the record of what ran, never what
decides it.
:::

:::{bld} A photo already present is removed once the library's copy is checked
:id: BLD-already_present_removed
:status: ruled
:realises: RUL-library_file_rechecked_before_removal, RUL-collision_same_content_copy_removed

A photo already present SHALL be removed from photos by destination after the library's copy is fingerprinted again and
found to hold its content.
:::

:::{bld} A photo already present is compared byte for byte first
:id: BLD-already_present_bytes_compared
:status: ruled
:refines: BLD-already_present_removed
:realises: RUL-same_pixels_other_file_blocks, RUL-same_pixels_both_named, RUL-collision_same_content

Before a photo already present is removed, on every path that removes one, its bytes SHALL be compared with the library
copy's: a library file of the same fingerprint and other bytes blocks the photo, the plan's record carrying
`library_match` (`bytes` or `pixels`) and, for a block, `same_picture` — the two paths and their sizes.
:::

:::{bld} The merge summary
:id: BLD-merge_records
:status: ruled
:realises: RUL-merge_records_landing, RUL-nothing_built_from_merge_records, RUL-merge_outcome_recorded, RUL-merge_summary_only_for_execution, RUL-merge_run_records_kept
:uses: BLD-archive_manifest, BLD-workspace_database

Merge SHALL write `photos-31-merge-summary.json` when its execute ends — `success`, `partial` or `failed` — or refuses
for a required snapshot or the library's room ({need}`BLD-library_space`), and on no other outcome: not for a failed
precondition of its preflight, a plan missing, unreadable or stale, a journal unreadable, or an interrupt, the file then
left as it was. It holds, per photo, grouped by destination, where it landed, whether it was renamed for the library or
already present, whether it left photos by destination, and, blocked, why — with no library path; in total, the photos
placed new, renamed, already present and blocked, the removed the sum of the first three; the status `success`,
`partial`, `failed` (every photo blocked) or `rejected` (a required snapshot not taken or the library short of room,
nothing changed); the merge run and plan ids, `library_root`, the geotag plan and execution ids, the photos it newly
moved and those an earlier run had, and the SHA-256 of `photos-24-executable-plan.json`,
`photos-25-execution-summary.json` and `photos-11-handoff.json`; and, apart, the run's times and job count. A run whose
terminal writes ({need}`BLD-merge_success_sequence`) fail after its summary leaves the summary `success` and no seal,
which the next run completes. The summary is written as {need}`BLD-plan_backups` writes a plan, an existing one that
differs first copied whole to the next free `-NNN`.
:::

:::{bld} What a whole merge writes, and the seal last
:id: BLD-merge_success_sequence
:status: ruled
:realises: RUL-merge_repackages, RUL-seal_on_success_only, RUL-repackage_rederives_nothing, RUL-empty_merge_seals, RUL-unplaced_photo_run_partial

Only on success — every photo placed or already present, none left, a plan of no photo among them — SHALL merge then,
in order, write `photos-35-merge-log.json`, `photos-35-fingerprint-map.json`, `photos-35-merge-ingest.db`, the package's
`photos-35-archive-manifest.json` and the package ({need}`BLD-merge_archive_name`), and last the seal.
:::

:::{bld} Merge's package's name
:id: BLD-merge_archive_name
:status: ruled
:realises: RUL-merge_package_named_by_time
:uses: BLD-archive_manifest

Merge's package SHALL be `photos-35-archive-YYYY-MM-DD-HH-MM.tar.gz` in the control directory, the year, month, day,
hour and minute those of the moment merge makes it, in the host's local time. A package of the same name already there —
left by a run that failed after making it in the same minute — is replaced; one of an earlier minute is kept, and
carried by no later package.
:::

:::{bld} The seal
:id: BLD-seal_marker
:status: ruled
:realises: RUL-seal_is_authority, RUL-sealed_records_readable

The seal SHALL be `photos-00-sealed.json` in the control directory, its own file beside the workspace guard — which only
prep writes — recording `sealed`, the merge run id (`merged_run_id`) and `library_root`; its presence alone seals.
`write_sealed_marker` writes it and nothing else, the control directory's records and the archival package left in
place as they were written.
:::

:::{bld} The phases check the seal first
:id: BLD-phases_check_seal
:status: ruled
:realises: RUL-sealed_refuses, RUL-sealed_new_dump_warned, RUL-sealed_new_dump_left, RUL-merge_is_terminal, RUL-merged_batch_no_op

Prep's `plan`, `dry-run` and `execute`, every geotag command, and merge's `plan`, `dry-run` and `execute` SHALL check
the seal under the workspace lock before reading anything else but the filesystem checks
({need}`BLD-local_filesystem_types`), and stop with exit status 2 if it is there, adding the
likely-new-dump warning when `likely_new_dump` finds an entry at the workspace's top level other than its managed
folders and hidden entries, or anything in the inbox.
:::

:::{bld} The editor checks the seal
:id: BLD-editor_checks_seal
:status: ruled
:realises: RUL-editor_refuses_sealed, RUL-sealed_new_dump_warned, RUL-sealed_new_dump_left, RUL-editor_refuses_sealed_save

`edit` SHALL refuse to serve a sealed workspace, with the same warning, its save writing nothing there.
:::

:::{bld} `init-library` checks the seal before recording a library
:id: BLD-init_library_checks_seal
:status: ruled
:realises: RUL-sealed_no_library_recorded

`merge init-library` given a path from inside a workspace, which would record it as `library_root` in the configuration,
SHALL check the seal under the lock the same way, and stop with exit status 2 having marked nothing; without a path, or
from outside any workspace, it writes nothing in the workspace and does not check.
:::

:::{bld} `prune-quarantine` does not check the seal
:id: BLD-prune_ignores_seal
:status: ruled
:realises: RUL-sealed_prune_allowed

`prune-quarantine` SHALL not be refused by the seal.
:::

## Every value the user writes is checked

:::{bld} Where the configuration is checked
:id: BLD-authored_checks_by_phase
:status: ruled
:realises: INV-authored_values_checked, RUL-checked_every_run, RUL-invalid_value_stops, RUL-checked_shapes
:uses: BLD-config_values_checked

`validate_config` SHALL check the configuration each time it is read: by prep as it seeds and reads it, by geotag and
merge as they load it, merge checking besides, with `validate_merge_config`, that `merge.library_root` is an
existing folder neither inside the workspace nor holding it.
:::

:::{bld} Where geotag checks the decisions
:id: BLD-geotag_checks_decisions
:status: ruled
:realises: RUL-checked_shapes, RUL-checked_positions, RUL-checked_timezones, RUL-invalid_value_stops, RUL-invalid_value_located, RUL-invalid_decision_kept, RUL-invalid_value_never_repaired, RUL-checked_every_run, RUL-unknown_decision_field_refused, RUL-checked_decision_structure, RUL-checked_clock_offsets, RUL-invalid_decision_reported

Geotag SHALL check the decisions in `photos-21`, `photos-22` and `photos-23`, and the content acceptances of
`photos-25` (`fingerprint_mismatches[*].user_decision`), as it reads them — those of `photos-22` and `photos-23` that a
value can be checked by alone (`authored_value_blockers`: their structure and fields, a drift answer's flags and
offsets, a fallback's or a review item's position, the photo a chosen position names) before it writes `photos-21`, so
that an invalid value in any of the three stops the plan before any of them is written, and `photos-25`'s before
execute does anything: each blocker names the artifact, the destination, the cell or the file, and the field, and an
artifact holding one is left as it is, its plan not written. A decision artifact that cannot be read, does not parse as JSON or is not a JSON object is
such a blocker, located to where parsing failed — never taken as absent. So is a `user_decision` of
`photos-21`, `photos-22`, `photos-23` or `photos-25` holding a field its decision does not have — those `DECISION_FIELDS` lists
for its block or cell, a review item's `manual_lat` and `manual_lon` among them (`unknown_decision_fields`) — one
blocker per field, naming it.
:::

## Nothing overwritten, nothing left half-done

:::{bld} One rename that refuses a taken name
:id: BLD-no_clobber_rename
:status: ruled
:realises: RUL-target_free_at_execute, RUL-operations_atomic, RUL-split_move_never_lost

Every move and rename that carries content SHALL go through `_move_no_clobber`: on one filesystem `renameat2` with
`RENAME_NOREPLACE`, one call that refuses an existing name, or where that is unavailable `os.link` then `os.unlink`;
across filesystems, for merge alone, `_move_cross_fs_no_clobber`. A refused name stops that operation: prep records it
failed and stops; geotag records the operation failed, with a blocker naming the photo, leaving it under its name
({need}`BLD-geotag_failed_write`); merge records a blocker and leaves the photo where it is. Merge also tests its target before
moving, and geotag compares names ignoring case ({need}`BLD-rename_planning`). The rename that completes an operation is
thus itself the check that its name is free ({need}`RUL-target_free_at_execute`).
:::

:::{bld} Names that differ only in case are one name, on every filesystem
:id: BLD-names_case_folded
:status: ruled
:realises: RUL-target_free_ignores_case, RUL-suffix_case_insensitive

Every phase SHALL take a name as taken where it differs only in case from one on disk or planned, on every filesystem,
whether or not it tells them apart: prep's execute refuses a move onto a name that differs only in case from one there
or planned before it; geotag's renames and merge's placements are planned with names compared ignoring case, merge
settling a library file under such a name by its content ({need}`BLD-library_file_fingerprinted`).
:::

:::{bld} Only merge's moves fall back to a copy
:id: BLD-cross_fs_merge_only
:status: ruled
:realises: RUL-workspace_moves_one_filesystem

`_move_no_clobber` SHALL fall back to a cross-filesystem copy only when its caller passes `cross_fs=True`, which merge
alone does; for prep and geotag the `EXDEV` of a move across filesystems is raised as a failure.
:::

:::{bld} Geotag's metadata writes
:id: BLD-metadata_safe_write
:status: ruled
:realises: RUL-rewrite_in_place_atomic

Geotag SHALL write metadata by having `exiftool -o` write the new file beside the photo as `<file>_exiftool_tmp` —
the photo itself untouched — then giving it the photo's permissions, syncing it to disk, renaming it over the photo
and syncing the folder, having first removed a `<file>_exiftool_tmp` an interrupted write left where
{need}`BLD-own_leftover_cleared` allows it.
:::

:::{bld} A rewritten record is on disk before it replaces the earlier one
:id: BLD-rewrite_synced_before_rename
:status: ruled
:realises: RUL-rewrite_in_place_atomic

Every file cartographer rewrites in the control directory and the quarantine — the configuration's seed, the plans,
decisions and their backups, the journals, the handoff, the logs, the guard, the quarantine manifest, the database
images and the archival package — SHALL be written whole to a temporary file in its folder, synced to disk, renamed
over the earlier one, and the folder then synced.
:::

:::{bld} The cross-filesystem copy
:id: BLD-cross_fs_temp
:status: ruled
:realises: RUL-cross_fs_all_or_nothing, RUL-temp_name_own

`_move_cross_fs_no_clobber` SHALL copy to a `.tmp-xdev-<random>.part` file in the destination directory, check it holds
the source's bytes — the same size, compared byte for byte — sync it, rename it into its place without overwriting, sync
the destination directory, and then remove the source.
:::

:::{bld} Merge's sweep of temporary copies
:id: BLD-temp_sweep
:status: ruled
:realises: RUL-crash_temps_cleared, RUL-crash_temps_counted

Merge's `execute` SHALL, after revalidating its plan and taking its snapshot and before its first move, remove every
`.tmp-xdev-*.part` file directly in `library_root` and in each planned target's directory, and record how many in
`photos-31-merge-summary.json` as `run_metadata.orphan_temps_swept`.
:::

:::{bld} Prep's failed operation
:id: BLD-failed_operation
:status: ruled
:realises: RUL-failed_operation_clean, RUL-failure_recorded, RUL-failure_never_done, RUL-move_stands_when_recording_fails

Prep SHALL journal an operation that raised as `failed`, and stop — an operation being its move and its database
effects after it, so that one whose effects raise is journalled `failed` with the file at its destination, for the next
plan to find.
:::

:::{bld} Geotag's failed write
:id: BLD-geotag_failed_write
:status: ruled
:realises: RUL-failed_operation_clean, RUL-failure_recorded, RUL-failure_never_done

Geotag SHALL record a metadata write whose tool failed, or a rename that raised, as failed, confirming neither: a
failed write leaves the file as exiftool found it, a failed rename leaves it under its name.
:::

:::{bld} Merge's failed placement
:id: BLD-merge_failed_placement
:status: ruled
:realises: RUL-failed_operation_clean, RUL-failure_recorded, RUL-failure_never_done

Merge SHALL record a placement that raised as blocked, its photo left in photos by destination.
:::


## The workspace as the last execution left it

:::{bld} The record of the workspace's state
:id: BLD-workspace_record
:status: ruled
:realises: RUL-execution_records_state, RUL-planning_leaves_record, RUL-check_covers_media_folders, RUL-prune_removals_no_difference

The record SHALL be the table `workspace_record` of `photos-00-ingest.db` — each file's `relative_path`, `size`,
`mtime_ns`, `inode` and `fingerprint` (prep's `file_cache.content_hash` where that row still has the file's size and
time, else the earlier record's for the same file: at the path a run of the tool's own moved or rewrote it from, at its
own path unchanged, or anywhere under the same size, time and inode) — named by `meta.workspace_record_id`, of every
file `workspace_entries` finds: in each managed folder but the inbox, hidden entries left out as prep leaves them, and
in `.photos-ingest-quarantine/` whole but the `.tmp-` files of a manifest's rewrite, a link an entry of its own.
`write_workspace_record` rewrites it whole, in one transaction, with a new id: prep's execute after its handoff and
before its database image, or in its `finally` once its operations have begun; geotag's `execute_plan` in a `finally`
once it begins applying photos, each written or renamed photo's fingerprint carried from the path it was planned under;
merge's `execute_plan` in a `finally` once its moves have begun, before its summary, database image and seal. A prune
that deletes takes out of the record every file under the run folders it removes that is no longer on disk
(`forget_in_workspace_record`), in a `finally`, so a removal cut short midway is taken out as far as it went, the
workspace not sealed. No plan, dry run or finalize writes it.
:::

:::{bld} Recognising the work of an execution killed before its record
:id: BLD-interrupted_run_recognised
:status: ruled
:realises: RUL-interrupted_work_passes, RUL-interrupted_work_exact

Each execution SHALL note itself begun, before its first change, by adding `{phase, plan_id, record_id}` to the list
`meta.executions_unrecorded` of `photos-00-ingest.db` (`note_execution_begun`) — prep's execute before its operations,
geotag's `execute_plan` and merge's `execute_plan` before their photos — nothing noted where no record exists yet; and
`write_workspace_record` deletes the list in the transaction that writes the record. A note left with the current
record's id is therefore an execution begun since that record and never recorded — the interrupted run. The check
(`recognise_interrupted_work`, before `compare_workspace`) finds each such run's plan by its id — `photos-10`, `photos-24`
or `photos-30`, or the version a re-plan kept under `-NNN` — and its journal `journal-<plan id>.json`, and takes into
the record it compares with, over a copy of it: for prep, each file its move, rename and quarantine operations take,
followed through them in plan order, found at exactly one place they take it with the recorded file's size, time and
inode — or, from the inbox, the plan's preconditioned size and time — gone from where it was (an inbox path looked
for on disk, the inbox being in no record) and at a place no recorded file holds, and `<quarantine>/<plan id>/manifest.json` where it holds only entries of the plan's quarantine operations;
for geotag, each photo whose rename target (or own path) the journal's `media_after` notes, found there with exactly
that size and time, gone from its recorded path where renamed; for merge, each photo of the plan gone from photos by
destination that the journal confirms, or whose `library_target` has its recorded size and time. Each is returned as
`interrupted_run` with its `phase` and `plan_id`, printed by run and returned with the changes the run names
(BLD-workspace_changes_logged); `write_workspace_record` takes the same copy for the earlier record, so each file keeps
its fingerprint at the place it was taken to. A plan not found, or a plan or journal of another shape, recognises
nothing; whatever is not recognised is compared as any other change.
:::

:::{bld} The check every checking command makes first
:id: BLD-workspace_check
:status: ruled
:realises: RUL-workspace_checked_first, RUL-change_told_by_entries, RUL-sorting_passes, RUL-culling_passes, RUL-moved_back_passes, RUL-hand_time_passes, RUL-copy_passes, RUL-unexpected_change_stops, RUL-record_needed, RUL-first_prep_compares_nothing, RUL-maintenance_unchecked

`check_workspace` SHALL compare `workspace_entries` — each file's `lstat`, no file opened — with the record through
`compare_workspace`, in this order: a file at its recorded path with its recorded size, time and inode is unchanged; one
at a new path with a recorded file's size, time and inode is that file moved; at its own path, the same size and time
under a new inode is `copied`, and a size or time changed is `time_given` in `2-missing-metadata`, `changed` elsewhere;
one of a recorded file's size, time and name under a new inode, the only such pair, is that file moved; a recorded file
left over is `deleted` in photos by date, photos by destination, videos by date and the redundant JPEGs, `removed`
elsewhere; any file left over `appeared`. A move from photos by date into photos by destination, or within the latter,
is `sorted` (`copied` under a new inode), one back from photos by destination into photos by date `moved_back`, any
other `moved`. `changed`, `appeared`, `removed` and `moved` stop the command, exit 2; the others pass. Prep calls it in
`_run_locked` for its plan, dry run and execute once its shape check has passed and the configuration loads, initialized
or not, comparing nothing where there is no record; geotag in `run` for its plan, execute and finalize, before the automatic re-prep,
where its preflight would find the workspace initialized and unsealed, the configuration readable, the top level as it
should be and no link in photos by destination; merge in `_run_locked_workflow` for its plan, dry run and execute,
before its preflight validates the library, the handoff or the photos, where the preflight's first steps find the
workspace initialized and unsealed, the configuration readable, the top level as it should be and no link in photos by
destination. Geotag and merge stop, exit 2, on a workspace with no record. `prune-quarantine`,
`init-library` and the editor never call it.
:::

:::{bld} Accepting a list of changes by its code
:id: BLD-accept_changes
:status: ruled
:realises: RUL-stop_gives_acceptance_code, RUL-code_accepts_only_its_list, RUL-acceptance_recorded, RUL-accepted_change_not_stopped_again

A stop SHALL print `format_changes` of its changes — a line per kind and folder (`in <folder>`, `within <folder>`,
`from <folder> to <folder>`), each file under it — then `photos-cartographer <phase> <command> --accept-changes <code>`,
the code the first 12 hex digits of the SHA-256 of those lines joined by newlines, and emit both as a `ChangesEvent`.
Every checking command takes `--accept-changes <code>`: where the code is that of the list the check would print, the
check adds to `photos-01-accepted-changes.json`, through `write_versioned_json` — the earlier file kept under `-NNN` —
an acceptance holding the code, phase, command, time, the record's id and each change with its entry as found, and the
command goes on; with any other code it stops as without one. A change equal to one an acceptance holds for the current
record's id stops nothing. A `photos-01-accepted-changes.json` that cannot be read stops the command, exit 2, and is
never written over. It lies in the control directory, so the archival package carries it.
:::

:::{bld} Where the changes by hand are named
:id: BLD-workspace_changes_logged
:status: ruled
:realises: RUL-allowed_changes_named, RUL-accepted_changes_logged, RUL-failed_prep_logs_hand_changes

The check SHALL print the changes it passes, `sorted` aside, and those accepted, and return them — `kind`, `path`,
`from`, the `accepted` code, an interrupted run's `phase` and `plan_id` and, where the record holds one, the
`content_fingerprint` — for the execution's record:
prep's execute adds them, each with its `run`, to `workspace_changes` of `photos-15-prep-log.json`, after the earlier
runs' — an execute that ends short of writing its log adds them there, the rest of the log as it was, before it records
the state it leaves; geotag's execute writes them as `workspace_changes` of `photos-25-execution-summary.json`, merge's as
`workspace_changes` of `photos-31-merge-summary.json`; an execute of either cut short, which writes no summary, adds them
to `workspace_changes` of its plan's journal in the same step that records the state it leaves, each later write of that
journal carrying them over. A plan, a dry run and finalize print them.
:::

## The workspace's filesystem

:::{bld} Each run checks the workspace's devices
:id: BLD-workspace_one_filesystem
:status: ruled
:realises: RUL-workspace_one_filesystem, RUL-one_filesystem_checked_every_run, RUL-spanning_workspace_stops, RUL-spanning_workspace_located

`workspace_volume_breaks` SHALL walk every folder of the workspace without following links, comparing each one's device
with the workspace root's and not descending into a folder found on another; prep's and geotag's `run`, and merge's
plan, dry run, execution and in-workspace `init-library`, call it through `workspace_volume_error` once they hold the
workspace lock and have found the workspace not sealed against them ({need}`BLD-phases_check_seal`) and, on a folder
found elsewhere, report it and exit 2.
:::

:::{bld} The workspace's filesystem type, from the mount table
:id: BLD-local_filesystem_types
:status: ruled
:realises: RUL-workspace_local_filesystem, RUL-local_filesystem_checked_first, RUL-not_local_stops, RUL-not_local_named

`filesystem_type` SHALL read `/proc/self/mountinfo`, or else `/proc/mounts`, and take the type of the mount whose
point is the longest prefix of the workspace's real path, the later listed of two at one point; `local_filesystem_error`
accepts the types of `LOCAL_FILESYSTEM_TYPES` — `ext2`, `ext3`, `ext4`, `xfs`, `btrfs`, `zfs`, `f2fs`, `bcachefs`,
`jfs`, `reiserfs`, `nilfs2`, `tmpfs`, `ramfs` and `overlay` — and refuses any other, naming it, and a system with no
mount table to read. `workspace_filesystem_error` asks it, then tries the requirements ({need}`BLD-filesystem_trial`):
prep's and geotag's `run`, merge's plan, dry run, execution and in-workspace `init-library`, and the editor's start and
save, call it before they take the workspace's or the editor's lock — geotag, merge and the editor once they have found
the workspace — and on a refusal report it and exit 2, the editor's save refused.
:::

:::{bld} The filesystem's requirements, tried on scratch files
:id: BLD-filesystem_trial
:status: ruled
:realises: RUL-filesystem_requirements_tried, RUL-filesystem_lacking_stops, RUL-filesystem_lacking_named, RUL-filesystem_trial_leaves_nothing

`filesystem_lacks` SHALL make a folder of its own, `.photos-fs-trial-` and a random suffix, in the folder it is given,
and try in it, in order, each requirement asked: an exclusive non-blocking `flock` taken and let go; `os.replace` onto
a taken name; `_rename_no_clobber_same_fs` refusing a taken name, both files left as they were, and moving to a free
one; `fsync` of a file; `fsync` of the folder — returning the first that fails or raises, then removing its folder and
putting back the given folder's modification time. The workspace's are all five, tried in the control directory, or in
the workspace itself on a first prep run, before the control directory is made; a folder the trial cannot make its own
folder in is reported as lacking the making of a file.
:::

## The decision editor

:::{bld} The editor's own lock, held for its session
:id: BLD-editor_session_lock
:status: ruled
:realises: RUL-one_editor_at_a_time, RUL-editor_kept_until_stopped

The decision editor SHALL take `photos-00-decision-editor.lock`, an exclusive lock taken without waiting that records
its owner, as `edit` opens a workspace, holding it until `edit` stops; the console's Edit tab takes it on its first
request for a workspace and holds it until the console stops. While another holds it, `edit` refuses to start and the
tab refuses to read or save. It is the editor's alone, apart from the workspace lock its saves take
({need}`BLD-editor_save_locks`).
:::

:::{bld} The editor's save takes the lock
:id: BLD-editor_save_locks
:status: ruled
:realises: RUL-every_command_locks

The decision editor's save SHALL take the workspace lock for the time it writes, refusing at once while a run holds it;
the editor's display reads take none, each record being replaced whole.
:::

:::{bld} The save checks it writes over what was loaded
:id: BLD-editor_save_checks_loaded
:status: ruled
:refines: BLD-editor_save_locks
:realises: RUL-save_only_what_was_shown

The editor's save SHALL send back the SHA-256 of the bytes of each record it loaded, given it with the record, and,
under the lock, compare them with the records on disk and check that every edit names a decision its record holds,
writing none of the records otherwise, and return the hashes of what it leaves.
:::

:::{bld} The order of the editor's save
:id: BLD-editor_save_order
:status: ruled
:realises: RUL-save_writes_in_order
:uses: BLD-editor_save_locks

The decision editor's save SHALL write, of the records it changes, `photos-21-time-decisions.json`,
`photos-22-gps-drift-validation.json`, `photos-23-gps-decisions.json`, `photos-25-execution-summary.json`, then
`photos-00-config.json`, and then `photos-02-zone-table.json`, the answer about the table of countries, which stands on
none, in that order, each replaced atomically and synced to disk before the next is begun; a write
that fails ends the save there, the records before it written and those after it as they were.
:::

:::{bld} The editor's save keeps the replaced record under `-NNN`
:id: BLD-editor_keeps_replaced_record
:status: ruled
:realises: RUL-save_keeps_the_replaced
:uses: BLD-plan_backups

Before it writes a record whose new bytes differ from those it loaded, the decision editor's save SHALL copy the record
to its next free `-NNN` sibling through `backup_existing_artifact`, the set-aside {need}`BLD-plan_backups` makes, so a
save's copies and a re-plan's are numbered as one series; a record whose bytes would not change is written with nothing
set aside. The configuration, written through `write_json_artifact`, keeps no copy, as merge's `init-library` keeps
none.
:::

:::{bld} Every question is a decision field the editor answers
:id: BLD-editor_answers_every_question
:status: ruled
:realises: RUL-every_question_in_editor, RUL-every_question_answerable_by_hand

Each question geotag asks SHALL be a `user_decision` of a cell of its record, its fields documented in
`cartographer/editor/decision-json-reference.md`, which geotag reads whether the editor or a hand wrote it. The
editor loads and saves each by its kind: in photos-21, `timezone` (`destination_timezone`), `date` (`date_fallback`,
{need}`BLD-date_fallback_cell`), `offset` (a cell of
`camera_group_time_decisions`, a phone's among them, by its key — a day's split where its clock changed answered on the
day's cell, its parts never, and withdrawn there where geotag holds it stale, no change being proposed now), `reading` (an entry of `local_time_readings`, by
its photo's path), `changed` (an entry of `changed_times`, by its photo's path) and `unidentified`
(`unidentified_files`); in photos-22, `drift`; in photos-23, `fallback`, `review` and `chosen` (a photo of a
destination's `placed_photos`, by its path: written as its `chosen_by_user` review item, added where it has none —
{need}`BLD-chosen_position`);
in `photos-25-execution-summary.json`, which `geotag execute` reads, `fingerprint` (an entry of `fingerprint_mismatches`,
by its photo's path); and in the configuration a camera group's class, `camera` ({need}`BLD-editor_lists_new_camera_groups`),
and whether a camera group is several bodies, `bodies` ({need}`BLD-editor_marks_several_bodies`).
:::

:::{bld} Each answer is written as geotag takes it
:id: BLD-editor_writes_answers_as_taken
:status: ruled
:refines: BLD-editor_answers_every_question
:realises: RUL-every_question_in_editor

The editor SHALL write each answer as geotag takes it, in each cell it is given for: where an offset cell lists
`conflicts_with`, a proposal the user takes there is written as `manual_offset_seconds`, the user's own offset, which
keeps its effect ({need}`RUL-chosen_offset_not_withheld`) — never as an acceptance, which geotag withholds there again;
and on a phone's day kept as it records itself, any other answer ends the keeping, which would outrank it
({need}`BLD-phone_offset_cell`).
:::

:::{bld} The editor's timezone questions, as the working decisions settle them
:id: BLD-editor_zone_asking
:status: ruled
:realises: RUL-editor_answer_ends_zone_asking

The editor SHALL show a timezone cell that requires input as settled once the decisions being edited give it a zone —
a `manual_iana_timezone` written there, a country of one timezone in effect there, the zone a country's photos fit, as
geotag gives one ({need}`BLD-zone_from_photos_in_country`), or a zone reaching it from the folders above as geotag
passes one down ({need}`BLD-timezone_cell`, {need}`BLD-country_choice`), unless the last run found its photos speak
against that zone and it is not confirmed despite them — and a container's,
once each destination of its `asked_for` is so settled, or it is given a zone itself.
Settled so, a cell whose photos then speak against the zone asks again on the next run.
:::

:::{bld} The editor's date fallback questions, as the working decisions settle them
:id: BLD-editor_date_asking
:status: ruled
:realises: RUL-editor_answer_ends_date_asking

The editor SHALL show a date fallback cell that requires input as settled once the decisions being edited give it a
date — its own `date`, or that of the nearest destination above it that has one ({need}`BLD-date_fallback_cell`).
:::

:::{bld} The editor's folder fallback questions, as the working decisions settle them
:id: BLD-editor_fallback_asking
:status: ruled
:realises: RUL-editor_answer_ends_fallback_asking

The editor SHALL show a folder fallback cell that requires input, and the review item of a photo with no reliable GPS
source (`no_reliable_gps_source`), as settled once the decisions being edited put a folder fallback in effect at its
destination — written there, or inherited from the nearest destination above that has one
({need}`BLD-folder_fallback_cell`).
:::

:::{bld} The editor lists the camera groups geotag stops on
:id: BLD-editor_lists_new_camera_groups
:status: ruled
:realises: RUL-every_question_in_editor
:uses: BLD-known_camera_group

The decision editor SHALL list, as `cameras`, each camera group of the handoff's photos under photos by destination that
`camera_time_and_timezone_policy.device_groups` lists in neither `phones` nor `fixed_clock_cameras`, or in both — the
groups geotag stops on, keyed as geotag keys them (`unclassified_camera_groups`) — with its photos' count and three of
their paths, and a `user_decision.device_class` it answers: `phones` or `fixed_clock_cameras`. Geotag's stop on such a
group still prints the two arrays, to paste in by hand.
:::

:::{bld} The editor writes a new camera group's class into `device_groups`
:id: BLD-editor_writes_device_groups
:status: ruled
:realises: RUL-editor_classes_camera_group, RUL-every_question_answerable_by_hand
:uses: BLD-editor_lists_new_camera_groups, BLD-editor_save_locks

The decision editor's save of a camera group's class SHALL, under the workspace lock and only while the configuration
is the one it loaded, by its SHA-256, put the group in the array named and take it out of the other, refusing unless the
group is still unclassed and the configuration then passes the checks `load_config` makes, and write the file again
whole through `write_json_artifact`, every other setting keeping its value.
:::

:::{bld} The editor names a camera group several bodies in the configuration
:id: BLD-editor_marks_several_bodies
:status: ruled
:uses: BLD-several_bodies_groups, BLD-editor_save_locks
:realises: RUL-editor_marks_several_bodies

The decision editor SHALL list, as `cameras.bodies`, each camera group of the handoff's photos under photos by
destination that `device_groups` classes `fixed_clock_cameras` alone (`camera_groups_of_class`), with its photos' count,
three of their paths and `user_decision.several_bodies` — whether `several_bodies_groups` names it — never requiring
input; its save of one, `kind: "bodies"`, under the workspace lock and only while the configuration is the one it
loaded, by its SHA-256, puts the key into `camera_time_and_timezone_policy.several_bodies_groups` or takes it out,
refusing unless the group is still such a group of the photos, the answer a boolean, and the configuration then passes
the checks `load_config` makes, and writes the file again whole through `write_json_artifact`, every other setting
keeping its value.
:::
