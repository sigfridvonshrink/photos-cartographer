# Shared — why

**Not normative.** Each item here is the reasoning behind the [intent](../intent/shared.md) or [build](../build/shared.md)
items it `justifies`. Where the two differ, the intent wins and this is stale.

## The pipeline

:::{rat} How a run ended is what runs it next
:id: RAT-exit_status_decides_next
:status: ruled
:forced: no
:follows_from: RAT-discrete_stages
:justifies: RUL-exit_status_says_how_it_ended, RUL-blocked_plan_ends_refused

A command is run from a terminal, but also by a script or the console, which see only how it ended. Each end asks for
something else: nothing; the same command again once the other run is done; a fix, with nothing to undo; a look at the
summary for what was left; the command again to finish. A plan that reports a blocker cannot be carried out whole as
it stands, and ended as a success it would let a script go on as if it could.
:::

## One run at a time

:::{rat} A plan made beside another run cannot be trusted
:id: RAT-planning_inside_lock
:status: ruled
:forced: yes
:follows_from: RAT-no_mutation_outside_plan
:justifies: RUL-lock_before_reading

Planning changes nothing but the fingerprints it keeps for later runs, but it must still not run concurrently: a plan
computed against a workspace another process is reading or changing is untrustworthy, so planning is inside the lock too.
:::

:::{rat} The lock and revalidation guard different things
:id: RAT-lock_and_revalidation
:status: ruled
:forced: yes
:follows_from: RAT-planning_inside_lock, RAT-no_mutation_outside_plan
:justifies: INV-one_run_at_a_time, RUL-lock_through_the_run

This whole-run lock is independent of, and stricter than, the dependency-revalidation discipline: revalidation guards
against *stale* inputs across separate runs, while the lock guarantees runs never overlap in the first place. A run's
records are part of its work, so the lock lasts until the last of them is written.
:::

:::{rat} A locked run is refused, never queued
:id: RAT-locked_run_refused
:status: ruled
:forced: no
:follows_from: RAT-lock_and_revalidation
:justifies: RUL-lock_fail_fast

A run that waited for the lock would start on a workspace another run has just changed, with what it read before, and
from a script or the console it would hang with no word of why. Refused at once, it says so, and is run again when the
other is done.
:::

:::{rat} A crash never locks a workspace for good
:id: RAT-crash_never_locks_for_good
:status: ruled
:forced: yes
:follows_from: RAT-recoverable_core
:justifies: RUL-stale_lock_recovered, RUL-library_lock_stale_recovered

Runs can die — a power cut, a killed terminal, the system running out of memory — and a dead run cannot release its
lock. Held for good, it would leave the user to find and delete a control file by hand, the one edit the tool otherwise
never asks of them; recognised as stale, it lets the next run go on.
:::

:::{rat} A live lock is never taken
:id: RAT-live_lock_never_taken
:status: ruled
:forced: yes
:follows_from: RAT-crash_never_locks_for_good, RAT-non_destructive_core
:justifies: RUL-stale_takeover_conservative

Taking over a lock whose owner is still running would let two runs change the same originals at once — the very thing
the lock exists to stop. Leaving a stale lock alone costs a retry; taking a live one could cost photos. So a doubtful
owner counts as alive — and the lock's record of its owner, which a crash can leave saying anything, is never what
decides it: only the system's own account of who holds the lock is.
:::

## A snapshot before changing, optionally

:::{rat} A snapshot is an extra layer, not the safety model
:id: RAT-snapshot_is_extra
:status: ruled
:forced: no
:follows_from: RAT-non_destructive_core
:justifies: RUL-snapshot_optional, RUL-unrequired_snapshot_proceeds

**Snapshots are an optional extra safety layer, not a requirement.** The pipeline operates fully and safely without
them: correctness and recoverability rest on the journal, recoverable quarantine, no-clobber operations, and
filesystem-as-truth reconciliation. Snapshots add a clean-slate rollback path on top of those for operators whose
filesystem supports it; they are not the basis of the safety model.
:::

:::{rat} Why the snapshot alone may touch the filesystem
:id: RAT-one_filesystem_specific_part
:status: ruled
:forced: no
:follows_from: RAT-snapshot_is_extra
:justifies: RUL-filesystem_agnostic, BLD-snapshot_is_zfs

The mechanism is named for ZFS because that is the reference implementation, but it is deliberately the *only* part
of the pipeline that touches a feature of one particular filesystem, and it is optional; everything else asks only
what POSIX filesystems share, which is not nothing — locks, atomic renames, refusing moves and syncing are what the
safety of every change rests on.
:::

:::{rat} A rollback point is the state just before the change
:id: RAT-snapshot_just_before
:status: ruled
:forced: yes
:follows_from: RAT-snapshot_is_extra, RAT-planning_inside_lock
:justifies: RUL-snapshot_timing

A snapshot restores the state just before a plan's changes. Taken before the plan is validated, it may precede a plan
that is then refused; taken outside the lock, another run may change the workspace between it and the first change;
taken after a change, it no longer restores the state before it.
:::

:::{rat} Required means a condition of changing anything
:id: RAT-required_means_condition
:status: ruled
:forced: yes
:follows_from: RAT-snapshot_is_extra
:justifies: RUL-required_snapshot_or_nothing

An operator who requires snapshots has made a rollback point a condition of any change. Going on without one would break
that condition silently, so the run stops before its first change, when stopping costs nothing.
:::

:::{rat} A rollback is chosen by hand, later
:id: RAT-rollback_chosen_by_hand
:status: ruled
:forced: no
:follows_from: RAT-snapshot_is_extra, RAT-consolidated_log
:justifies: RUL-snapshot_per_plan

A rollback is done by hand, often long after the run. The snapshot must say which plan's changes it precedes, so the
operator can find the right one and tell the phases' snapshots apart.
:::

:::{rat} A snapshot of the library alone would lose what merge moved
:id: RAT-library_snapshot_alone_loses
:status: ruled
:forced: yes
:follows_from: RAT-snapshot_is_extra, RAT-non_destructive_core
:justifies: RUL-merge_snapshots_library, RUL-no_library_only_snapshot

Merge's changes land in two places: it adds each photo to the library and removes it from the workspace. Rolled back
alone, a snapshot of the library takes the merged photos out of the library while the workspace no longer holds them —
the rollback loses them, a rollback point that destroys what it should protect. A snapshot of the workspace alone is
safe: rolled back, it gives the photos back to the workspace while the library keeps them, a duplicate the next merge
finds already present. So merge snapshots the workspace always, the library beside it where it can, and never the
library alone; with no snapshot of the workspace it takes none at all.
:::

:::{rat} One mechanism, so the phases cannot diverge
:id: RAT-one_snapshot_mechanism
:status: ruled
:forced: no
:follows_from: RAT-snapshot_is_extra
:justifies: BLD-one_snapshot_mechanism

Each phase that mutates uses the same mechanism so the phases behave identically and cannot diverge.
:::

## One configuration, kept in the workspace

:::{rat} One place for every setting
:id: RAT-one_place_for_settings
:status: ruled
:forced: no
:follows_from: RAT-consolidated_log, RAT-idempotent_reruns
:justifies: RUL-one_configuration

Settings read from more than one place — a phase's own file, an environment variable, the program's defaults — can
disagree, and a run's result would then depend on where it ran, not on the workspace. With one configuration in the
workspace, everything that governed a run is in one file, hashed, checked and archived with what it governed.
:::

:::{rat} A workspace keeps the settings it started with
:id: RAT-workspace_keeps_its_settings
:status: ruled
:forced: yes
:follows_from: RAT-multi_session_job, RAT-idempotent_reruns
:justifies: RUL-config_seeded_once, RUL-config_authoritative

A workspace's runs, spread over days or weeks, must all read the settings it was set up with, or a later run could
process the same files differently from an earlier one. The seed defaults belong to the installed program, which may be
upgraded or redeployed meanwhile; so they are copied once into the workspace, where they can be read, edited and
archived, and from then on the copy governs, not the program.
:::

:::{rat} Every change to the configuration is one someone chose
:id: RAT-config_changes_chosen
:status: ruled
:forced: yes
:follows_from: RAT-why_did_this_change, RAT-idempotent_reruns
:justifies: RUL-config_writers, RUL-library_setup_writes_one_setting, RUL-editor_classes_camera_group, RUL-editor_marks_several_bodies

Prep's seeding happens once, before anything is made under the configuration; the user's own edits are the intended way
to change it; the library setup records only the one answer it was asked for, and the decision editor only the class
the user gave a camera group geotag stopped on, or whether a camera group is several bodies — the answer the user would
otherwise write in by hand. A phase that rewrote the configuration on
its own would change what governs the workspace with nobody having decided it, and restale every plan with no cause the
user can find.
:::

:::{rat} A configuration in a file is bound to what it governed
:id: RAT-config_is_a_file
:status: ruled
:forced: yes
:follows_from: RAT-one_place_for_settings, RAT-consolidated_log
:justifies: DEF-configuration, RUL-config_in_dependencies, RUL-config_archived, RUL-config_digest_recorded

Making the config a file binds it intrinsically to the workspace and to everything processed in it. Hashed and folded
into the dependency cascade, it closes the gap where an ambient config could change a run without leaving a trace; and
archived, it lets a future reader know not only what was decided but **under what configuration**.
:::

:::{rat} A setting read twice cannot be tuned once
:id: RAT-setting_read_once
:status: ruled
:forced: no
:follows_from: RAT-one_place_for_settings
:justifies: RUL-setting_bounds_one_thing

A threshold is tuned against one judgement — how close a track must pass to anchor a photo, how far two points may be
joined across. Read for a second judgement as well, it cannot be moved for the first without moving the second unseen,
and the user who retunes it for a museum has also changed when two tracks are said to disagree. Each judgement has a
setting of its own, at the cost of more settings to read. Reading a setting to gather what its own judgement will
need — as the tracks' window reads each reader's reach ({need}`RAT-track_window_from_readers`) — is that judgement
still, not a second one.
:::

:::{rat} Surgical staleness: one hash for everything would restale everything
:id: RAT-surgical_staleness
:status: ruled
:forced: yes
:follows_from: RAT-idempotent_reruns
:justifies: RUL-staleness_by_area, RUL-costly_results_survive_unrelated_edits, RUL-times_survive_unrelated_config_edits

Collapsing all staleness to a single whole-file hash would needlessly restale unrelated artifacts on any edit, and is
explicitly not done.
:::

:::{rat} A coarse trigger for the cheap plan, a precise one for the costly caches
:id: RAT-coarse_trigger_for_the_cheap_plan
:status: ruled
:forced: no
:follows_from: RAT-surgical_staleness, RAT-no_mutation_outside_plan
:justifies: RUL-any_config_change_replans, RUL-costly_results_survive_unrelated_edits, RUL-times_survive_unrelated_config_edits

The whole-file hash restaling the plan is a catch-all guaranteeing no config-driven change is ever silently
missed, even one in an area without its own field-scoped hash. It is intentional belt-and-braces *alongside* the
field-scoped hashes, not a contradiction of surgical staleness: they keep the **expensive** derived caches from
restaling on unrelated edits, while the **cheap-to-rebuild** plan simply re-plans on any config change. What surgical
staleness rules out is collapsing the *surgical* caches onto the whole-file hash; using that hash as an additional
coarse trigger for a cheap artifact is consistent with — indeed protective of — surgical staleness.
:::

:::{rat} Folder names and media classes decide which files exist where
:id: RAT-organization_decides_where_files_are
:status: ruled
:forced: yes
:follows_from: RAT-surgical_staleness, RAT-discrete_stages
:justifies: RUL-organization_settings_restale, BLD-prep_guards_with_the_whole_hash

Geotag's and merge's plans locate the destination tree by name and classify the tree, and renaming a managed folder or
moving an extension between media and `other` changes which files exist where. Prep re-plans from the filesystem each
run and guards execution with the whole-file hash, so it needs no separate folder or extension hash of its own.
:::

:::{rat} A file's class decides how it is handled
:id: RAT-class_decides_handling
:status: ruled
:forced: yes
:follows_from: RAT-non_destructive_core
:justifies: RUL-extension_one_class, RUL-config_lists_extensions, RUL-unlisted_extension_other

A file's class decides everything the pipeline does with it: a photo is organized by date and geotagged, a video goes to
its own folder, anything else is set aside as a stray. An extension in two classes would leave that undecided; a class
the configuration invented would have no handling, since the phases are written for the classes they know; and an
extension nobody listed is safest set aside, recoverably, rather than guessed at.
:::

:::{rat} Case says nothing about a format
:id: RAT-case_says_nothing
:status: ruled
:forced: yes
:follows_from: RAT-class_decides_handling, RAT-idempotent_reruns
:justifies: RUL-extension_matched_ignoring_case

One camera writes `JPG`, another `jpg`, and a file copied through another system may come back either way; the format
is the same. Matching by case would make the same photo a stray in one dump and a photo in the next.
:::

:::{rat} The control records are found before anything is read
:id: RAT-control_records_found_first
:status: ruled
:forced: yes
:follows_from: RAT-consolidated_log
:justifies: RUL-control_directory_fixed

Every phase, the editor and the console must find the control records before reading any of them — and the
configuration, which might otherwise name the place, is itself one of them. A fixed place is also what lets prep leave
it out wholesale, and lets anyone opening an old workspace find its record.
:::

:::{rat} A folder's role is pipeline logic
:id: RAT-folder_roles_are_logic
:status: ruled
:forced: yes
:follows_from: RAT-configurable_folder_names
:justifies: RUL-folder_names_not_roles, RUL-folder_found_by_role

The roles — the inbox, the read-only destination tree, the order in which duplicates are retained, which folders are
the photo and video bands — are pipeline logic, so the user sets the names and never the roles.
:::

:::{rat} The derivation's version must stay the code's
:id: RAT-derivation_version_is_code
:status: ruled
:forced: yes
:follows_from: RAT-one_source_per_fact, RAT-grouping_computed_once
:justifies: RUL-camera_classes_not_derivation

The version of the camera-group derivation takes part in the dependencies, so a change to the derivation is
detectable; it versions the code that computes the key, so only the code can set it.
:::

## The control records, apart from the media

:::{rat} One skipped place instead of a list of names
:id: RAT-one_skipped_place
:status: ruled
:forced: yes
:justifies: RUL-control_records_together, RUL-control_records_never_media, RUL-not_inventoried
:follows_from: RAT-consolidated_log, RAT-non_destructive_core

Skipping the control directory wholesale means a control or artifact file can never be mistaken for a photo. There is
no per-file "ignore list" to maintain: whatever the control directory holds, now or later, is skipped with it.
:::

:::{rat} A duplicate and its explanation are not separated
:id: RAT-quarantine_manifest_beside_duplicates
:status: ruled
:forced: no
:follows_from: RAT-no_automatic_deletion, RAT-consolidated_log
:justifies: DEF-control_records

A quarantine manifest says why each file beside it was set aside. Kept in the quarantine folder it describes, it cannot
be parted from those files: whoever looks at a duplicate finds its reason next to it, and pruning a folder removes the
files and their manifest together, leaving no record of files that are gone. What each manifest said is kept in the
transformation log, so pruning loses nothing of the record.
:::

:::{rat} A dump leaves no hidden litter
:id: RAT-no_hidden_litter
:status: ruled
:forced: no
:follows_from: RAT-no_automatic_deletion, RAT-empty_inbox_means_nothing_waits
:justifies: RUL-dump_hidden_files_quarantined

Hidden dotfiles are swept to the recoverable quarantine, not merely skipped, so a dump leaves no hidden litter.
:::

:::{rat} A plan in one known place is the plan that runs
:id: RAT-one_place_per_plan
:status: ruled
:forced: no
:follows_from: RAT-no_mutation_outside_plan
:justifies: RUL-plan_at_fixed_place, RUL-no_plan_location_option

A plan kept in one known place is the plan that runs: the dry run and the execution read exactly what the last planning
wrote, and the user always knows where to review it. An option naming another place would let a run carry out a plan
other than the last one made — an old copy, or another workspace's — and would ask the user to remember where they put
it, in a tool used a few times a year.
:::

:::{rat} Nothing runs that the user could not review
:id: RAT-plan_before_run
:status: ruled
:forced: yes
:follows_from: RAT-no_mutation_outside_plan
:justifies: RUL-no_plan_no_run

Execution carries out only a plan the user could review first. With none saved, there is nothing reviewed to carry out,
and planning on the spot would skip the review the plan exists for.
:::

:::{rat} The dry run reads the persisted plan
:id: RAT-dry_run_reads_the_saved_plan
:status: ruled
:forced: yes
:follows_from: RAT-no_mutation_outside_plan
:justifies: RUL-dry_run_summarises_the_real_plan

A simulation is a second path that can disagree with execution: it can pass where execution would fail, or the
reverse. Checking the very plan execution will carry out means what the dry run passed is what runs. A summary is
enough because the whole plan is on disk to read.
:::

:::{rat} A superseded plan stays recoverable; an unchanged one adds nothing
:id: RAT-superseded_plans_recoverable
:status: ruled
:forced: yes
:follows_from: RAT-non_destructive_core, RAT-idempotent_reruns
:justifies: RUL-replanning_keeps_the_prior, RUL-unchanged_replan_writes_nothing

Setting the prior artifact aside keeps a superseded plan and any authored decisions recoverable; writing nothing on an
unchanged re-run means the iterative decision-editing loop does not accumulate redundant backups. Prep's plan names
the run that made it, and two runs that would do the same to the same files have made the same plan: it is what a
plan says that is compared, not the name and the hour of its making, or planning twice before executing would set a
copy aside each time for nothing.
:::

:::{rat} What a run reported stays on the record
:id: RAT-run_records_outlive_the_next
:status: ruled
:forced: yes
:follows_from: RAT-superseded_plans_recoverable
:justifies: RUL-geotag_run_records_kept, RUL-prep_journal_kept, RUL-merge_run_records_kept

An execution's summary is the one account of what that run did — what it applied, what failed, which pictures came
out changed — and a package is what was handed on for keeping. The next execution, or a finalize run again after a
further pass, would otherwise replace them, and with them a failure not yet looked at or the package already copied
to storage, which the workspace could then no longer show as it was. A prep journal is the same account of an attempt: a plan
executed again after a failed or interrupted attempt would otherwise replace the record of what that attempt did. Set
aside, as a superseded plan is, they cost a file each and lose nothing.
:::

:::{rat} Set aside by copy, so the record is never absent
:id: RAT-record_never_absent
:status: ruled
:forced: yes
:follows_from: RAT-plain_json_record, RAT-recoverable_core
:justifies: RUL-record_in_place_while_replaced

The decision records are read back at the start of every run, and a record that is not there means nothing has been decided yet. Set aside by moving it, the record is gone from its path until the new one lands; a run killed in that instant leaves the next one starting every decision from nothing, silently, the answers surviving only under a numbered name nobody is told to look at.
:::

:::{rat} The handoff is invisible to the scan, yet verified
:id: RAT-handoff_by_content
:status: ruled
:forced: yes
:follows_from: RAT-one_skipped_place, RAT-bytes_are_the_safe_check
:justifies: RUL-handoff_verified_by_content, RUL-run_only_refresh_restales_nothing, RUL-hash_is_the_dependency_check

Living in the skipped directory is independent of the handoff's role as a dependency: it is invisible to prep's media
scan yet fully verified as a dependency by geotag — verified by content, not by exact bytes, so a run-only refresh of
it does not restale downstream.
:::

:::{rat} Every phase relies on the shape when it scans
:id: RAT-phases_rely_on_the_shape
:status: ruled
:forced: yes
:follows_from: RAT-discrete_stages
:justifies: INV-undisturbed_shape, RUL-shape_checked_first

The structural facts are shared by every phase because each relies on them when it scans, and a violation of any one
means the workspace was disturbed out-of-band. The guards compose with — but are distinct from — input validation, which
checks *authored values*, and the dependency cascade, which checks *change*: these check the *shape of the workspace
itself*.
:::

:::{rat} A followed link escapes the managed tree
:id: RAT-a_link_escapes_the_tree
:status: ruled
:forced: yes
:follows_from: RAT-non_destructive_core, RAT-decoded_pixel_identity
:justifies: RUL-no_links, RUL-link_named

Following a symbolic link would let a planned read or write reach a target **outside** the managed tree — a pipeline
escape that breaks the no-clobber and "originals never lost" guarantees and the closed-world assumption the content
fingerprint and de-duplication rest on.
:::

:::{rat} Prep is the gatekeeper for links under the destination tree
:id: RAT-prep_gatekeeps_links
:status: ruled
:forced: no
:follows_from: RAT-a_link_escapes_the_tree, RAT-never_behind_prep
:justifies: RUL-who_checks_for_links, RUL-geotag_merge_check_links

The destination tree is read-only for prep yet still scanned by it, so prep is also the gatekeeper for links that
appear there; and the mandatory re-prep after any change to it means geotag and merge only ever consume a handoff prep
built with no forbidden link present. A link put there since prep ran is one the handoff cannot know of, so geotag
and merge also check, themselves, the places they work.
:::

:::{rat} A rebuilt structure could mask a loss
:id: RAT-rebuild_masks_loss
:status: ruled
:forced: yes
:follows_from: RAT-phases_rely_on_the_shape, RAT-non_destructive_core
:justifies: RUL-missing_folder_blocks, RUL-structure_built_once, RUL-only_prep_builds_structure, RUL-missing_folder_named

Since prep creates the structure once and never removes a folder, a missing one is evidence the structure was deleted
or moved out-of-band — not a state any phase produces. Silently rebuilding it could mask a real loss: a deleted folder
may have taken organized media with it. Recovering lost media — from an optional pre-mutation snapshot, say — is the
operator's task.
:::

:::{rat} A write's leftover is neither a photo nor a stray
:id: RAT-write_leftover_is_debris
:status: ruled
:forced: no
:follows_from: RAT-recoverable_core
:justifies: RUL-write_leftovers_quarantined, RUL-write_leftover_in_by_dest_left

A metadata write that was killed leaves a partial copy or a backup beside the photo, named after it. Taken for media
it would be fingerprinted, filed and perhaps kept over the photo it shadows; sent to the strays it would sit among
the user's own files as if they had put it there. It is debris of the pipeline's own making, and may still be the
only whole copy of something, so it goes where nothing is lost and nothing is mistaken: the quarantine. In photos by destination, where prep
moves nothing, it is left where it lies and the user told of it.
:::

:::{rat} The user's backup is the user's
:id: RAT-users_backup_is_theirs
:status: ruled
:forced: no
:follows_from: RAT-recoverable_core
:justifies: RUL-user_backup_is_a_stray

A file named for a photo with `_original` after it is what the user's own tool left when they edited that photo: the photo as the camera made it. No write of cartographer's leaves one. Taken for debris it would go to the quarantine, which is the one place files are ever pruned from.
:::

:::{rat} What is not read is left behind
:id: RAT-unread_is_left_behind
:status: ruled
:forced: no
:follows_from: RAT-recoverable_core
:justifies: RUL-hidden_folder_among_photos_blocks, RUL-hidden_among_photos_stops_merge

Prep reads no hidden folder, so photos in one are never fingerprinted, never handed on, never merged — and the workspace is sealed around them as if it were empty. A hidden entry among the photos is something outside cartographer put there; saying so costs the user a moment, silence can cost the photos. Prep stops on it, where it would otherwise plan around photos it never read; merge stops on it again, before it seals the workspace around what it leaves. Up to then removing it costs nothing.
:::


## Camera groups, derived once

:::{rat} Grouping computed once is never reinvented
:id: RAT-grouping_computed_once
:status: ruled
:forced: yes
:follows_from: RAT-offset_per_camera_destination_day, RAT-camera_groups_generated
:justifies: RUL-prep_derives_camera_group, RUL-geotag_reuses_camera_group

Two derivations of a camera's identity could disagree: a file grouped one way by prep and another way by geotag would
get another camera's clock offset. And the user classes groups by the key they see, so it must be the same key
everywhere it appears. One derivation, by prep, recorded with the file and reused by geotag, rules out both.
:::

:::{rat} Only the user knows a group's class
:id: RAT-class_from_the_user
:status: ruled
:forced: yes
:follows_from: RAT-class_decides_time_model, CHC-ask_only_what_data_cannot_settle
:justifies: RUL-known_when_classified

Geotag treats the two classes differently: a phone keeps network time and is solved file by file, while a camera's clock
drifts and needs an offset for each group and destination. Guessing the class from a make or a model would be wrong for
some devices, and wrong without anyone noticing. Only the user knows, so a group the configuration does not class stays
unknown and geotag asks.
:::

## One filename format

:::{rat} The shutter's time first
:id: RAT-shutter_time_first
:status: ruled
:forced: no
:follows_from: RAT-position_follows_time, RAT-one_source_per_fact
:justifies: RUL-recorded_time_order

`DateTimeOriginal` is the moment the shutter fired. `CreateDate` is when the file was written, the same moment for a
camera's own file but not for a scan or an export; `ModifyDate` is the last edit, a guess at the making when nothing
else is there. Taking them in that order dates a file as near its making as its metadata allows, and every phase reads
the same one. Some cameras fill a field they cannot set with a placeholder such as `0000:00:00 00:00:00`; that is no
time, and stopping at it would leave a file undated whose next field holds its time.
:::

:::{rat} One key, so the names cannot drift apart
:id: RAT-one_format_no_drift
:status: ruled
:forced: yes
:follows_from: RAT-idempotent_reruns, RAT-one_source_per_fact
:justifies: RUL-one_filename_format

With one format key for the whole pipeline, the provisional names prep assigns and the final names geotag assigns are
guaranteed to share the same textual shape and can never drift apart; there is no format divergence to reconcile.
:::

:::{rat} The same shape, a different value, on purpose
:id: RAT-same_shape_different_value
:status: ruled
:forced: yes
:follows_from: RAT-one_format_no_drift, RAT-prep_cannot_know_the_time
:justifies: RUL-prep_name_provisional, RUL-geotag_name_final, RUL-uncorrected_keeps_its_name

Both phases use the same format, but the **value** differs by phase and that difference is intentional. Because the
shape is identical, a file's name changes between phases only when its timestamp is genuinely corrected — or its extension is not in
lowercase, or it is a set-aside JPEG taking its RAW's name; an uncorrected
file's provisional and final names coincide, so geotag plans no needless rename for it.
:::

:::{rat} The first free name makes the two names coincide
:id: RAT-bare_first
:status: ruled
:forced: no
:follows_from: RAT-same_shape_different_value
:justifies: RUL-suffix_choice_by_phase, RUL-uncorrected_keeps_its_name

Bare-first is what makes an uncorrected file's provisional (prep) and final (geotag) names coincide, so geotag plans no
needless rename; the two phases use the identical rule so they never disagree on a name.
:::

:::{rat} The library is append-only
:id: RAT-merge_appends
:status: ruled
:forced: no
:follows_from: RAT-library_is_ground_truth, RAT-names_never_collide
:justifies: RUL-merge_suffix_above_highest

In the library a gap in the numbers is a photo the user deleted; giving its number to a new photo would hand it a name
a backup or an export may still use for the deleted one.
:::

:::{rat} Prep cannot know a photo's true time
:id: RAT-prep_cannot_know_the_time
:status: ruled
:forced: yes
:follows_from: RAT-offset_per_camera_destination_day, RAT-prep_has_no_evidence
:justifies: RUL-prep_name_provisional

Prep runs before anyone knows a photo's true time: the camera's clock offset comes from geotag, by matching against the
tracks or from the user, and the timezone from the destination the user sorts the photo into. All prep has is the time
the camera recorded — enough to put a day's photos in order, not enough for a name to keep.
:::

:::{rat} A name in the time of day where the photo was taken
:id: RAT-name_in_local_time
:status: ruled
:forced: no
:follows_from: CHC-local_folder_library, RAT-destination_is_an_input
:justifies: RUL-geotag_name_final

A name is read by a person looking for a photo, who remembers the time of day where it was taken. A camera's clock may
be off or still on home time, and UTC is nobody's time of day; the corrected time at the destination is the one that
matches the memory.
:::

:::{rat} Outside the inbox, every name is the pipeline's
:id: RAT-misnamed_not_ignored
:status: ruled
:forced: yes
:follows_from: RAT-phases_rely_on_the_shape, RAT-why_did_this_change
:justifies: RUL-misnamed_file_stops_prep

Outside the inbox every name is one the pipeline gave. A name that is not means a file was renamed or put there by
hand, and nothing says which time or which photo it holds; passed over in silence, it would reach the library under a
name that looks trusted. Only the inbox takes files as they come.
:::

:::{rat} The JPG named like its RAW
:id: RAT-redundant_named_like_its_raw
:status: ruled
:forced: no
:follows_from: RAT-raw_is_master, RAT-misnamed_not_ignored
:justifies: RUL-redundant_jpg_timestamp_named

A redundant JPG is the same shot as the RAW kept in the dated folders: named from the same time, the two names show it,
and the JPG's name is checked like any other outside the inbox. With no time to name it from, it is named as any untimed
file is.
:::

:::{rat} A file sent back keeps the name it had
:id: RAT-mark_once
:status: ruled
:forced: yes
:follows_from: RAT-idempotent_reruns, RAT-untimed_set_apart
:justifies: RUL-untimed_mark_once

A file comes in already marked when it has lain in missing metadata before — in this workspace, taken out by hand and
the change accepted, or in another. If it still has no time it goes to missing metadata again, and the name it had
there is the one the user knows it by; marking it again would grow its name on every round and say nothing new. A file
given a time where it lies does not come round at all: prep files it on from there
({need}`RUL-time_given_filed_on`).
:::

:::{rat} One format for a workspace's life
:id: RAT-format_fixed_per_workspace
:status: ruled
:forced: no
:follows_from: RAT-workspace_keeps_its_settings, RAT-non_destructive_core
:justifies: RUL-format_fixed_once_named

Merge never renames a file in the library, so after a change the library holds both formats whatever the workspace
does. Renaming every named file in the workspace would buy consistency for the few weeks a workspace lives, at the cost
of renaming originals in bulk; keeping the format the workspace began with and taking the new one to the next workspace
costs nothing.
:::

:::{rat} Two files never share a name
:id: RAT-names_never_collide
:status: ruled
:forced: yes
:follows_from: RAT-non_destructive_core, RAT-idempotent_reruns
:justifies: RUL-suffix_no_clobber

Photos taken in the same second — a burst, two cameras — get the same timestamp name, and a name given twice would
overwrite an original. The suffix keeps every one; counting the names already planned as taken stops two files of one
run from claiming the same name, and comparing without case keeps them apart on a filesystem that ignores case.
Allocated deterministically, a re-run gives each file the name it gave before.
:::

## The tracks, kept outside the managed folders

:::{rat} Where the tracks live is what keeps them geotag's
:id: RAT-tracks_kept_outside
:status: ruled
:forced: yes
:follows_from: RAT-tracks_are_geotags_evidence, RAT-tracks_never_strays
:justifies: RUL-tracks_outside_managed_folders, RUL-tracks_geotag_only

The shared rule that makes it safe for geotag alone to own the tracks is where they live. Kept outside the managed
folders, prep's normal scan never encounters them, so they can never be taken for files of no media class, or swept
into the inbox and organized.
:::

:::{rat} The tracks are geotag's evidence
:id: RAT-tracks_are_geotags_evidence
:status: ruled
:forced: yes
:follows_from: RAT-prep_has_no_evidence, RAT-surgical_staleness
:justifies: RUL-tracks_geotag_only

The tracks are evidence for a photo's time and place, and only geotag decides those: prep never plans a time or a
position, so it has no use for them. A phase that read them would also have to treat every change to them as a change
to its own records.
:::

:::{rat} A track among the strays could be deleted with them
:id: RAT-tracks_never_strays
:status: ruled
:forced: no
:follows_from: RAT-non_destructive_core, RAT-track_squeezed
:justifies: RUL-track_files_block_prep, RUL-track_file_left_in_place

Parked among the strays, a track could be deleted when the strays are cleared in bulk, and a lost track is evidence no
re-run can recover. Refusing to run leaves it where the user put it until they move it to the tracks' location.
:::

:::{rat} Changed tracks can change the answers
:id: RAT-tracks_change_the_answers
:status: ruled
:forced: yes
:follows_from: RAT-no_mutation_outside_plan, RAT-coordinate_carries_its_method
:justifies: RUL-tracks_in_dependencies, RUL-track_ranking_in_dependencies

The tracks are evidence for the clock offsets and positions geotag proposes, and a track added, corrected or removed can
change them. A decision made against the old tracks, or a plan built from them, could then be wrong while still looking
settled; the tracks' hash in each record turns the change into staleness instead of letting it pass unseen.
:::

## Nothing used once what it came from has changed

:::{rat} One source for each shared fact
:id: RAT-one_source_per_fact
:status: ruled
:forced: yes
:follows_from: RAT-surgical_staleness, RAT-no_mutation_outside_plan
:justifies: INV-no_stale_use

The facts the dependencies are built from — the configuration, the control records, the camera-group derivation's
version, the filename format, the tracks — are each defined once, for every phase, so that a
single change has one authoritative source and a predictable staleness footprint everywhere.
:::

:::{rat} A record of what has changed describes nothing
:id: RAT-stale_record_describes_nothing
:status: ruled
:forced: yes
:follows_from: RAT-no_mutation_outside_plan
:justifies: INV-no_stale_use

A record derived from what has since changed describes a workspace that no longer exists; acted on, it changes
originals by a judgement on facts no longer true, and nothing in the record would show it.
:::

:::{rat} Opposite jobs, so different names
:id: RAT-fingerprint_and_hash_opposite_jobs
:status: ruled
:forced: no
:follows_from: RAT-decoded_pixel_identity
:justifies: DEF-fingerprint, DEF-hash

The two words name a value by the role it plays, not by the algorithm underneath, and the two roles are opposite: one
must be invariant under mutation, the other sensitive to it. They keep different names even though a fingerprint is
itself computed with a hash function.
:::

:::{rat} A file's identity outlives its edits
:id: RAT-identity_survives_edits
:status: ruled
:forced: yes
:follows_from: RAT-decoded_pixel_identity
:justifies: RUL-fingerprint_survives_mutation

A fingerprint is chosen precisely so it stays the same when the pipeline rewrites a photo's metadata or position or
renames the file: a media file's identity must survive those mutations, which is what makes it the identity spine the
transformation log and de-duplication rely on.
:::

:::{rat} A new version may change nothing
:id: RAT-new_version_may_change_nothing
:status: ruled
:forced: yes
:justifies: RUL-engine_change_is_checked, RUL-retaken_fingerprint_same_photo
:follows_from: RAT-fingerprint_same_method, RAT-decoded_pixel_identity

A new ImageMagick usually decodes the same pixels to the same fingerprint, but nothing promises it. Trusted blindly, a
fingerprint from the old version compared with one from the new can call one photo two; discarded blindly, a photo
loses whatever is keyed by its fingerprint. Taking it again settles which: most often the value is the same and nothing
moves; where it is not, the photo is still the one it was, and what was recorded of it must follow, or wait.
:::

:::{rat} Detecting change is a hash's whole purpose
:id: RAT-hash_is_for_change
:status: ruled
:forced: yes
:follows_from: RAT-no_mutation_outside_plan
:justifies: RUL-hash_detects_any_change

A hash is chosen precisely so it changes on any byte change: detecting change is its whole purpose.
:::

:::{rat} A record's every byte can matter
:id: RAT-bytes_are_the_safe_check
:status: ruled
:forced: yes
:follows_from: RAT-hash_is_for_change, RAT-idempotent_reruns
:justifies: RUL-hash_is_the_dependency_check

A record is small and every byte of it can matter — a decision, an offset, a timezone — so the safe check is its exact
bytes: comparing chosen fields would let through a change to a field nobody chose.
:::

:::{rat} Failing to look is no proof that nothing changed
:id: RAT-unknown_is_not_unchanged
:status: ruled
:forced: yes
:follows_from: RAT-no_mutation_outside_plan, RAT-non_destructive_core
:justifies: RUL-unchecked_counts_as_changed

A dependency that cannot be checked gives no assurance either way. Counting it unchanged would let a failure to look
stand for proof that nothing moved: a file deleted since the plan, a record a crash left behind, a plan recording
nothing would all pass. Refusing costs a re-plan; trusting could cost a photo its place or its record.
:::

:::{rat} A hash can stand for a record only if writing is repeatable
:id: RAT-same_content_same_bytes
:status: ruled
:forced: no
:follows_from: RAT-bytes_are_the_safe_check, RAT-idempotent_reruns
:justifies: RUL-records_written_alike

A record is recognised as unchanged by the hash of its bytes. Were the same content written in another order of keys
or another spacing, every record depending on it would be taken for stale and remade, and the user asked again what
they had already answered.
:::

:::{rat} A fingerprint stands for the whole file
:id: RAT-fingerprint_is_the_whole_file
:status: ruled
:forced: no
:follows_from: RAT-decoded_pixel_identity, RAT-non_destructive_core
:justifies: RUL-fingerprint_covers_every_frame, RUL-fingerprint_covers_every_stream, RUL-fingerprint_method_is_the_builds

Two files with one fingerprint are one photo to everything that follows: one is set aside as the other's duplicate, and merge removes a workspace's copy because the library holds "it". A fingerprint of the first frame, or of the streams a tool picks by default, makes different files one. And a fingerprint means something only beside others taken the same way: compared across methods, the same file differs and — worse — different files can agree.
:::


## One loop across the phases

:::{rat} A steady state to return to
:id: RAT-loop_is_steady_state
:status: ruled
:forced: yes
:follows_from: RAT-recoverable_core, RAT-discrete_stages
:justifies: RUL-geotag_gates, RUL-more_dumps_until_merge

The loop is a steady state to return to, not a one-way pipeline: a batch can be imported, sorted, and followed by
another before anything is geotagged. A phase that judged by what ran before would have to forbid that; one that judges
the present state need not.
:::

:::{rat} Bounded by what is true now, not by a flag
:id: RAT-gates_not_history
:status: ruled
:forced: yes
:follows_from: RAT-loop_is_steady_state, RAT-discrete_stages
:justifies: RUL-geotag_gates, RUL-geotag_rerunnable

What bounds geotag's freedom is a small, fixed set of conditions on the workspace, not a "has geotag run before?" flag.
Each gate names a state geotag cannot work correctly from; none says anything about history.
:::

:::{rat} Re-running is safe because nothing settled is redone
:id: RAT-rerun_is_safe
:status: ruled
:forced: yes
:follows_from: RAT-idempotent_reruns, RAT-mark_in_the_file
:justifies: RUL-geotag_rerunnable

Geotag can be re-run freely because a re-run redoes nothing settled: the user's decisions live in geotag's records and
survive their regeneration, what geotag wrote into a file is recognised there, so a corrected time is never corrected
twice and photos added later are corrected beside it, and a name computed from the destination's local time comes out
the same.
:::

:::{rat} The file carries the record of what geotag did
:id: RAT-mark_in_the_file
:status: ruled
:forced: no
:follows_from: RAT-idempotent_reruns, RAT-coordinate_carries_its_method
:justifies: RUL-geotag_rerun_keeps_settled

What geotag did to a photo is marked in the photo itself rather than kept only in the workspace: the mark survives the
workspace, reaches the library, and is read back wherever the photo turns up again, so a photo corrected once is
recognised as corrected whichever workspace it is in.
:::

:::{rat} A time someone else changed is theirs to settle
:id: RAT-changed_time_is_asked
:status: ruled
:forced: no
:follows_from: RAT-rerun_is_safe, CHC-ask_only_what_data_cannot_settle, RAT-every_question_answerable
:justifies: RUL-changed_time_stops_plan, RUL-changed_time_asked, RUL-changed_time_kept_is_true, RUL-kept_time_holds_while_answer_stands, RUL-changed_time_restored, RUL-kept_time_not_clock_evidence, RUL-kept_time_tag_disagreement_told, RUL-kept_time_tag_disagreement_recorded
:uses: DEF-own_values

Geotag decides from what a photo held before it first wrote to it. A time the photo holds that is neither that nor
what geotag wrote was put there since, by someone: a correction made in another tool, or a slip. Geotag cannot tell
which. Writing its own time back would undo a correction without a word; taking the new time as the photo's recorded
time would turn a camera's clock offset onto a time already corrected, or build on the slip. Only the person who made
the change knows, so geotag does neither unasked: it shows the times and asks which the photo keeps — a question like
any other the tool asks, and the owner ruled *"the user should be able to answer all questions in the editor"*, so it is
a decision, answered there or by hand, rather than a stop to be cleared outside the tool. The answer is one of the two
the user has. A slip, or a change to undo: geotag's time, written again as it was decided before. A time to keep: the
owner ruled *"“keep” means this is the true local time - ruled"*. Whoever changed it set it to the time the photo was
taken, there: so it is read by its destination's timezone, the one that reads every local time there, and corrected by
no camera's clock offset — applied to it, a time already put right would be corrected twice, a wrong value written
into an original. Being no reading of the camera's clock, it says nothing of that clock's offset, and is kept out of
the evidence for it. Kept once, it is recorded beside the photo's own values, so every later run reads it the same way
and does not ask again — while the answer stands. The answer is the user's, and so is taking it back: withdrawn, the
kept time is no longer the photo's true time by their word, and which time is right is again theirs to say, so the
question is asked again rather than either time written back unasked. An offset tag beside it that the zone does not give at that time is not followed — the ruling
makes the time local, and the zone says which offset local time there has — but it does not pass in silence: it may be
the mark of a time set in another zone, which the user, told, can still answer otherwise.
:::

:::{rat} An empty inbox means nothing is waiting
:id: RAT-empty_inbox_means_nothing_waits
:status: ruled
:forced: no
:follows_from: RAT-discrete_stages
:justifies: RUL-prep_empties_inbox, RUL-empty_inbox_normal

An empty inbox is the one sign that nothing is waiting to be organized: geotag and merge refuse to run while it holds
something, and the next dump arrives into a clean place, where nothing left from the last one can be taken for part of
it.
:::

:::{rat} Only what geotag treats goes to the library
:id: RAT-only_what_geotag_treats
:status: ruled
:forced: no
:follows_from: RAT-videos_kept_not_corrected, RAT-bands_never_mix
:justifies: RUL-sort_photos_only

Geotag corrects only photos: it reads and writes photo metadata and places photos on the map. A video or any other file
in photos by destination would reach the library beside photos geotag treated, itself untreated; refusing keeps the
destination's set one geotag has wholly treated.
:::

:::{rat} New photos never reach geotag behind prep's back
:id: RAT-never_behind_prep
:status: ruled
:forced: yes
:follows_from: RAT-geotag_reads_the_handoff, RAT-discrete_stages
:justifies: RUL-prep_records_sort, RUL-sort_recorded_by_stat

Geotag depends on prep's handoff, and a photo prep has not recorded is not in it. Re-prepping after every sort, even
after geotag has run, keeps the handoff the whole truth about photos by destination.
:::

:::{rat} A plan on a reading the file no longer holds
:id: RAT-plan_on_current_record
:status: ruled
:forced: yes
:follows_from: RAT-geotag_reads_the_handoff, RAT-non_destructive_core
:justifies: RUL-geotag_plans_on_current_record

Geotag decides from what prep read in each photo — its time above all — and never reads the photo again. A photo
removed since would be planned for nothing; one changed since, its time set in another program say, would have that
change overwritten by a time worked out from values it no longer holds — and execution, which must accept a change to
a photo's metadata alone to resume its own writes, cannot tell the two apart. Its size and modification time, against
prep's record, show it without reading it.
:::

:::{rat} Safe is not frictionless
:id: RAT-rerun_not_frictionless
:status: ruled
:forced: yes
:follows_from: RAT-idempotent_reruns, RAT-surgical_staleness
:justifies: RUL-rerun_does_what_changed

"Freely re-runnable" does not mean "always a no-op". Any change upstream — not only new media — restales exactly what
depends on it, and may raise new questions about the items it touches; a re-run does that work and no more.
:::

:::{rat} Finalize stays apart because geotag is re-run
:id: RAT-finalize_apart
:status: ruled
:forced: no
:follows_from: RAT-rerun_is_safe, RAT-idempotent_reruns
:justifies: RUL-finalize_explicit

Geotag is re-run freely, and assembling the permanent record on each pass would be wasted work. Finalize marks the one
moment the user declares the dump done.
:::

:::{rat} Never a half-geotagged set in the library
:id: RAT-merge_never_half_done
:status: ruled
:forced: yes
:follows_from: RAT-gates_not_history, RAT-finalize_apart
:justifies: RUL-merge_takes_finalized_current, RUL-merge_refuses_changed_since_finalize

Finalize is a point in time, and photos by destination can change after it. Merge checks the finalized set against the
present one rather than trusting finalize was last, so a half-geotagged set cannot reach the library.
:::

:::{rat} A merged workspace is not a clean slate
:id: RAT-workspace_not_recycled
:status: ruled
:forced: no
:follows_from: RAT-consolidated_log, RAT-record_outlives_workspace
:justifies: RUL-merge_is_terminal, RUL-library_takes_many_workspaces

Even with photos by destination empty, a merged workspace keeps its database, its images of it, its journals and its package. Starting afresh keeps each workspace's record about one batch.
:::

:::{rat} Corrections would invalidate development
:id: RAT-development_after_corrections
:status: ruled
:forced: no
:follows_from: CHC-local_folder_library, RAT-discrete_stages
:justifies: RUL-development_after_merge

Distribution copies made before geotag's time and position corrections would be made from uncorrected photos, and the
corrections would invalidate them. Nor is the workspace a place for processing image files at all: that work belongs
to the library. A development folder's presence alone is the signal; nothing guesses whether it really holds output.
:::

:::{rat} A folder's name is read as the user meant it
:id: RAT-development_name_any_case
:status: ruled
:forced: yes
:follows_from: RAT-development_after_corrections
:justifies: RUL-development_subfolder_any_case

The breakout folders are named by people and by the tools they export with, and `JPG` or `Tif` means what `jpg` and
`tif` do; on a filesystem that ignores case they are the same folder. A check that knew only the configured spelling
would let development begun under another one pass unseen, the very case the gate exists to stop.
:::

## Change only what needs changing

:::{rat} Redoing settled work buys no safety
:id: RAT-no_redo_to_be_safe
:status: ruled
:forced: yes
:follows_from: RAT-idempotent_reruns
:justifies: INV-change_only_what_needs

Settled work done again "to be safe" makes nothing safer: a file written with what it already holds gains nothing and
risks a failed write, and reading a library's content again can cost hours.
:::

## Nothing changes that the user did not write down

:::{rat} A user who distrusts opaque mutation can always ask why
:id: RAT-why_did_this_change
:status: ruled
:forced: yes
:follows_from: RAT-consolidated_log, RAT-decision_withdrawable
:justifies: INV-every_change_from_the_record, RUL-cause_locatable, RUL-decision_revisable

For irreplaceable photos, a user who distrusts opaque, automatic change must always be able to answer *why did this
change happen?* — and to change the answer. So the tool proposes and the user decides, the decision stays in a durable
record that the change can be traced back to, and revising the record revises the result.
:::

:::{rat} A time and a name are recomputed, not reverted
:id: RAT-time_name_recomputed
:status: ruled
:forced: yes
:follows_from: RAT-decision_withdrawable, RAT-by_dest_is_the_users
:justifies: RUL-withdrawal_undoes

A file's time and name are not rolled back when a decision is withdrawn but recomputed in place: reverting them would
un-position a file the user has already organized.
:::

:::{rat} A decision is what only the user knows
:id: RAT-decisions_are_the_users
:status: ruled
:forced: yes
:follows_from: RAT-editor_writes_only_decisions, RAT-why_did_this_change
:justifies: RUL-user_writes_decisions

A decision is a fact only the user knows — which timezone a trip was in, which offset a camera had, where a photo with
no position was taken. A phase that overwrote one, even with a better-looking guess, would silently put the tool's guess
in place of the user's knowledge; so the tool proposes in fields of its own and never touches the user's.
:::

:::{rat} The tool lays out, the user fills in
:id: RAT-structure_from_the_tool
:status: ruled
:forced: yes
:follows_from: RAT-camera_groups_generated, RAT-format_editor_split
:justifies: RUL-decision_fields_laid_out

The user edits these records a few times a year, by hand or in the editor. A field they had to add would need its exact
name and place remembered, and one mistyped would be a decision lost or misread; laid out by the tool, every decision is
one value to fill in, its place already right.
:::

:::{rat} Prep has nothing to ask
:id: RAT-prep_needs_no_answers
:status: ruled
:forced: yes
:follows_from: RAT-prep_has_no_evidence, CHC-ask_only_what_data_cannot_settle
:justifies: RUL-prep_takes_no_decision

Prep's work — sorting by type and date, setting duplicates aside, recording what is where — follows from the files and
the configuration with nothing left to judge. The questions only the user can answer are about time and place, which are
geotag's; a prep that asked would hold up the inbox on questions it does not need answered. Its one question, whether
to download the table of countries a host lacks, is about the host, not the photos, and never holds it up.
:::


## The record of what was done, kept beyond the workspace

:::{rat} The workspace is transient; the record must not be
:id: RAT-record_outlives_workspace
:status: ruled
:forced: yes
:follows_from: RAT-consolidated_log, RAT-durable_record
:justifies: RUL-record_whole_each_phase

The decisions drive a run, but their lasting value is as the record of what was done to the archive and why — and the
workspace is transient: it is merged and set aside, or set aside at any phase boundary without ever advancing. Decisions
are kept for the future only if preserved beyond it, in one known place, rather than scattered in per-file sidecars or,
as with tools that change files and forget, not recorded at all. Since a workspace may stop at any phase, the record
must be whole at each.
:::

:::{rat} A record no later phase can silently alter
:id: RAT-records_attributable
:status: ruled
:forced: no
:follows_from: RAT-consolidated_log, RAT-discrete_stages
:justifies: RUL-phase_writes_own_records, RUL-carry_forward_by_copy

With each phase writing only its own records and carrying earlier ones forward by copy, every phase's output stays a
stable record attributable to it, which no later phase can silently change: complete at its boundary, and evident if
tampered with by what came after. That is why the log is three files, one per phase, not one changed in place. And a
phase that copies its predecessor's record, rather than deriving that history again from other sources, keeps one
account of each phase: a second, rebuilt account could disagree with the first.
:::

:::{rat} A name cannot key the log
:id: RAT-names_cannot_key_the_log
:status: ruled
:forced: yes
:follows_from: RAT-decoded_pixel_identity, RAT-identity_survives_edits
:justifies: RUL-log_keyed_by_fingerprint, RUL-no_log_entry_for_other

A photo is renamed up to twice in the workspace — a provisional name, then its final one — and may be renamed again on
its way into the library, so no name identifies it across its journey. Its fingerprint does: it survives every rename,
move and metadata write the pipeline makes. A file of no media class is never fingerprinted, so it has nothing to
key an entry by.
:::

:::{rat} Retention serves the log, nothing more
:id: RAT-retention_serves_the_log
:status: ruled
:forced: yes
:follows_from: RAT-consolidated_log, RAT-multi_session_job
:justifies: RUL-history_retained, RUL-partial_history_shown

A journey spans many runs — prep, re-prep after moves, repeated geotag passes, merge — so a log rebuilt from the last
run alone would silently lose the rest. What is kept exists to serve the log, and resuming and auditing; it is not an
open-ended store of events.
:::

:::{rat} The database holds what the record cannot rebuild
:id: RAT-database_is_record
:status: ruled
:forced: yes
:follows_from: RAT-decisions_reread_cache_only, RAT-decision_withdrawable, CHC-local_folder_library
:justifies: RUL-database_is_record, RUL-one_database, RUL-other_databases_scratch
:uses: DEF-own_values

The database is not only a cache that makes re-runs cheap: it holds what nothing else does — the values a photo held
before geotag first changed it, which let any change be undone, each photo's identity across its moves, the track points
geotag decided by, and the state the last execution left. Discarded with the workspace, that knowledge would be lost;
kept in two places, the two could disagree. The library keeps no database because it is the user's own collection,
organised as they choose, and merge only adds to it.
:::

:::{rat} A database shows only now
:id: RAT-database_shows_only_now
:status: ruled
:forced: no
:follows_from: RAT-database_is_record, RAT-records_attributable
:justifies: RUL-database_image_each_phase, RUL-image_never_working_data, RUL-images_archived

The live database is one file that every phase changes, so at any moment it shows only the latest state: what prep
knew is overwritten by what geotag learned. An image taken at each phase's end keeps the database's state at every
boundary, to be opened later and compared.
:::

:::{rat} An image is regenerable; a photo is not
:id: RAT-image_replaced_not_kept
:status: ruled
:forced: no
:follows_from: RAT-database_shows_only_now
:justifies: RUL-database_image_each_phase, RUL-database_image_whole, RUL-image_capture_atomic, RUL-image_untouched_by_failed_run

Never overwriting guards photos, which cannot be made again. An image can: it is a copy of the live database, and only
the latest end of each phase is worth keeping, so a phase's next successful run replaces its image — whole, so that a
capture interrupted leaves a usable image either way.
:::

:::{rat} Finalize records what geotag left
:id: RAT-finalize_only_records
:status: ruled
:forced: yes
:follows_from: RAT-finalize_apart, RAT-idempotent_reruns
:justifies: RUL-finalize_non_destructive

Finalize is the moment the user declares the workspace done, and the package must record what geotag actually left. Were
finalize to change anything, the package would record a state that existed only inside finalize, and finalizing again
could record another; reading only, it can be run again at any time and records the same.
:::

:::{rat} The why beside the what
:id: RAT-why_beside_what
:status: ruled
:forced: yes
:follows_from: RAT-consolidated_log
:justifies: RUL-log_cites_decisions

A step alone says what happened to a photo — its time moved by three hours — not why. Years later, the decision behind
it is what tells a right correction from a mistake; named beside the step, it is found without searching records that
may be long gone with the workspace.
:::

:::{rat} The time replaced is the one thing the photo no longer holds
:id: RAT-time_replaced_is_gone_from_the_photo
:status: ruled
:forced: yes
:follows_from: RAT-why_beside_what, RAT-consolidated_log
:justifies: RUL-log_records_time_replaced, RUL-log_records_other_times_replaced

Once geotag has written a time, the photo no longer says what its camera recorded: the log is the only place that can.
And two photos written alike may have been found differently — one by the offset its phone recorded, one by assuming
it was taken on the destination's local time. The second is a guess; a reader checking a photo that looks an hour out
must be able to see which it was, and what stood there before. The same holds of every other field the time is
written into — `CreateDate` and its offset, the dates of XMP and IPTC: rewritten, what each held is gone from the
photo too, and may not have been what `DateTimeOriginal` held.
:::

:::{rat} Each phase writes only its own steps
:id: RAT-each_phase_owns_its_steps
:status: ruled
:forced: yes
:follows_from: RAT-records_attributable
:justifies: RUL-log_entry_grows

Each phase knows only its own work, so each appends only its own steps; rewriting an earlier phase's would put words in
its mouth. Kept whole through the latest phase, one log tells a photo's full story, and each earlier log stays the true
record of what its phase saw.
:::

:::{rat} The log is read by people, years on
:id: RAT-log_read_by_people
:status: ruled
:forced: no
:follows_from: RAT-consolidated_log
:justifies: RUL-log_human_readable

The log outlives the tool that wrote it: it is read by a person, years on, perhaps without cartographer at hand. A
stable order lets two logs be compared line by line; names and values as people say them — a time with its timezone, an
offset in hours and minutes — need no program to decode.
:::

:::{rat} Undoing a position is a step too
:id: RAT-reverts_are_steps_too
:status: ruled
:forced: yes
:follows_from: RAT-coordinate_carries_its_method, RAT-consolidated_log
:justifies: RUL-log_records_gps_reverts

Withdrawing a manual position changes the photo as much as applying one: its position becomes the one it would hold
without it — its own, the tracks' or its folder's fallback — or none, the photo then waiting for one. Logged with what
it replaced or restored, every position the photo ever carried can be traced; left out, the log would show a position
the photo no longer has.
:::

:::{rat} The package answers what the workspace could
:id: RAT-package_answers_later
:status: ruled
:forced: yes
:follows_from: RAT-record_outlives_workspace
:justifies: RUL-package_contents

The workspace is transient; the package is what remains of it beside the library. It must answer later what the
workspace could: under which settings, by which decisions, from which plans each photo was changed, and what each phase
saw. Anything left out — a journal, a database image — is a question no one can answer once the workspace is gone. An
earlier package is the one exception: every record it holds is still in the control directory, and so in the later
package itself; holding it too would only nest the earlier package inside the later and repeat its records.
:::

:::{rat} The package can be checked without the tool
:id: RAT-package_checks_itself
:status: ruled
:forced: no
:follows_from: RAT-package_answers_later
:justifies: RUL-package_self_describing

A package moved to long-term storage is parted from the workspace that made it and may sit untouched for years. Naming
its workspace, plan and execution ties it to what it records; listing every item with its hash lets anyone confirm,
without the tool, that nothing in it has decayed or been altered.
:::

:::{rat} A step is traced to the run that made it
:id: RAT-step_traced_to_run
:status: ruled
:forced: no
:follows_from: RAT-consolidated_log
:justifies: RUL-log_step_names_run

A photo's log outlives the workspace by decades. A step that names its run can be matched to that run's plan and
journal in the archival package; one that does not says what happened and not when, or under which decisions.
:::


## Merge: the library kept, the workspace sealed

:::{rat} The library is the user's, and already in order
:id: RAT-library_is_ground_truth
:status: ruled
:forced: yes
:follows_from: CHC-local_folder_library, RAT-non_destructive_core
:justifies: RUL-library_never_altered, RUL-collision_by_content, RUL-collision_same_content, RUL-collision_different_content, RUL-unsettled_collision_blocks

The library is the user's curated collection: its organisation and names are the ground truth, and other tools and
people rely on them. So merge adds to it and changes nothing in it. Where a name is taken, only the content tells a
copy already present from a different photo sharing a name — and where the content cannot be read, nothing does: a
guess either way is a duplicate placed or a photo lost from the workspace, so the photo waits. A name differing from
the photo's only in case takes its place too, whatever the filesystem: on one that ignores case the two names are one
file, and on one that does not, two files differing only in case would collide the day the library moves to one that
does. So a file under such a name holding the photo byte for byte is the photo, already in the library under the name
it was given there.
:::

:::{rat} A library file costs a full read
:id: RAT-library_reads_cost
:status: ruled
:forced: no
:follows_from: RAT-idempotent_reruns, RAT-library_is_ground_truth
:justifies: RUL-library_file_read_once, RUL-library_not_scanned

Fingerprinting a library file means reading and decoding it whole, and the library may sit across a network. Kept in
the workspace, a fingerprint already taken spares that read on the next run, and stays right while the file is
unchanged. Scanning the whole library to place one batch would cost far more than it saves, so merge trusts the library
to be in order and reads only the places its photos go.
:::

:::{rat} An irreversible removal does not trust a kept fingerprint
:id: RAT-removal_reads_the_library_again
:status: ruled
:forced: yes
:follows_from: RAT-safety_not_on_the_plan, RAT-library_reads_cost
:justifies: RUL-library_file_rechecked_before_removal

A kept fingerprint is trusted by size and modification time, and removing a photo because the library already holds
it cannot be undone: that one decision reads the library file again rather than trust what was kept.
:::

:::{rat} One library, many workspaces
:id: RAT-library_shared
:status: ruled
:forced: yes
:follows_from: RAT-lock_and_revalidation, CHC-local_folder_library
:justifies: RUL-library_lock, RUL-library_lock_fail_fast, RUL-library_takes_many_workspaces

Many workspaces merge into one library, each under its own lock. Only a lock on the library itself keeps two of their
merges from writing it at once.
:::

:::{rat} A library has nothing of the tool's to inspect
:id: RAT-library_mark
:status: ruled
:forced: no
:follows_from: RAT-library_is_ground_truth, RAT-non_destructive_core
:justifies: RUL-library_known_by_mark, RUL-library_confirmed_before_lock, RUL-library_mark_made_by_setup, RUL-library_mark_required, RUL-library_creates_only_placements, RUL-library_lock_holds_only_holder

The library is the user's: it has no structure of the tool's to inspect, so one mark, made once and on purpose, is all
that tells it from any other folder. Checking the mark before anything is written there — the lock included — keeps the
tool from writing into a folder that was never made a library. Its lock, too, holds nothing of the library's but who
holds it.
:::

:::{rat} The workspace keeps only what still needs attention
:id: RAT-move_not_copy
:status: ruled
:forced: no
:follows_from: RAT-remainder_worklist
:justifies: RUL-merge_moves

A copy left in the workspace of a photo already in the library is a duplicate that invites confusion and wastes space,
so merge moves rather than copies, and removes a copy whose content the library already holds.
:::

:::{rat} An interrupted or refused merge loses no photo
:id: RAT-merge_loses_no_photo
:status: ruled
:forced: yes
:follows_from: RAT-recoverable_core, RAT-remainder_worklist, RAT-move_not_copy
:justifies: RUL-merge_resumable, RUL-unplaced_photo_stays, RUL-merge_moves

The workspace's copy is removed last, once the library's is verified, so an interruption never loses a photo: running
merge again finishes the work. A photo merge cannot place stays where it is, so what stays behind is exactly what
still needs attention.
:::

:::{rat} Merge is the end, so the package is remade at once
:id: RAT-repackage_automatic
:status: ruled
:forced: no
:follows_from: RAT-package_answers_later, RAT-finalize_apart
:justifies: RUL-merge_repackages, RUL-repackage_rederives_nothing

Merge adds to the record finalize packaged, so the existing package no longer describes the whole journey. Since merge
is the workspace's last act, remaking the package once at its end is what the user always wants.
:::

:::{rat} The last package leaves the workspace, so its name must say which it is
:id: RAT-merge_package_named_by_time
:status: ruled
:forced: no
:follows_from: RAT-repackage_automatic
:justifies: RUL-merge_package_named_by_time

Merge's package is the one the user keeps when the workspace is gone, and the user keeps them together: one folder of
packages, one for each workspace closed. A name every package shares makes each one overwrite the last there, and says
nothing of which workspace it was. The minute it was made tells them apart and orders them as the workspaces were
closed; the local time is the one the user knows the trip and the closing by.
:::

:::{rat} An empty folder means two things; a mark means one
:id: RAT-seal_not_folder_state
:status: ruled
:forced: yes
:follows_from: RAT-gates_not_history, RAT-partial_merge_no_dead_end
:justifies: RUL-seal_is_authority, RUL-seal_on_success_only

Photos by destination is empty both in a workspace just sorted and in one merged and finished, so its state cannot say
which a workspace is. A mark written only when merge succeeds whole can — and a merge that left a photo behind writes
none, so it can be finished by running it again.
:::

:::{rat} Nothing left to merge is a whole merge
:id: RAT-empty_merge_is_whole
:status: ruled
:forced: no
:follows_from: RAT-seal_not_folder_state, RAT-workspace_not_recycled
:justifies: RUL-empty_merge_seals

A merge is whole when it leaves no photo behind, and one with none to merge leaves none. A workspace whose photos the
user took out, or whose dump held only videos, is as finished as one whose photos went to the library; left unsealed,
it would wait for a merge that has nothing to do, and invite the next dump into a workspace whose records describe
this one.
:::

:::{rat} A finished workspace is read, not reprocessed
:id: RAT-sealed_is_final
:status: ruled
:forced: yes
:follows_from: RAT-workspace_not_recycled, RAT-non_destructive_core
:justifies: RUL-sealed_refuses, RUL-sealed_records_readable, RUL-sealed_new_dump_warned, RUL-editor_refuses_sealed, RUL-sealed_no_library_recorded

A second batch processed in a merged workspace would interleave with the first's database, logs and package, and its
record would no longer describe one dump. So nothing that could change it runs; the records stay readable; and a dump
dropped there is pointed out, so the user knows it was not processed.
:::

:::{rat} A dump in a finished workspace is the user's to move
:id: RAT-sealed_dump_moved_by_hand
:status: ruled
:forced: no
:follows_from: RAT-sealed_is_final
:justifies: RUL-sealed_new_dump_left

A dump dropped in a finished workspace is left untouched, for the user to move to a fresh workspace by hand — safer
than any automated move inside a finished workspace.
:::

:::{rat} Pruning the quarantine changes nothing controlled
:id: RAT-prune_harms_nothing
:status: ruled
:forced: no
:follows_from: RAT-no_automatic_deletion, RAT-sealed_is_final
:justifies: RUL-sealed_prune_allowed

The quarantine holds what prep set aside: the spare copies of duplicates, the hidden files a dump brought, the leftovers
of interrupted writes and the JPEG of a RAW the user culled. Not all of it is spare — a leftover may still be the only
whole copy of something — so what makes a prune safe is not what the quarantine holds but that the user chose it: a
prune deletes only the runs the user names, by their plan or their age, or all of them only when told so outright, and
lists every file it would delete before it deletes anything, deleting only when told to. Deleting them, with the
manifests that list them, touches no photo, library file, earlier control record or row of the database but its own
entries in the record of the workspace's state, adding only its own record of what it removed; what each manifest said
is kept in that record, and a duplicate's in the transformation log and the package. It neither reprocesses the
workspace nor adds a batch to it, so the seal's reasons do not reach it, and the space can be reclaimed.
:::

:::{rat} The same picture is not the same file
:id: RAT-same_picture_not_same_file
:status: ruled
:forced: no
:follows_from: RAT-non_destructive_core
:justifies: RUL-same_pixels_other_file_blocks

The fingerprint is of the pixels, and geotag's whole work is in the metadata beside them. A library file with the photo's pixels and other metadata may be the photo before its time and place were corrected — or one the user has since tagged and rated. Removing either copy loses something, and nothing in the files says which matters: the library is never overwritten, so the user settles it.
:::

:::{rat} A library inside a workspace would be prepped
:id: RAT-library_outside_workspaces
:status: ruled
:forced: no
:follows_from: RAT-non_destructive_core
:justifies: RUL-library_outside_every_workspace

A workspace's folders are scanned, moved from and sealed by the phases that run in it. A library that is one, or lies in one, would have its permanent photos taken for a dump by the next prep there.
:::


## Every value the user writes is checked

:::{rat} A current value can still be wrong
:id: RAT-valid_is_not_unchanged
:status: ruled
:forced: yes
:follows_from: RAT-hand_written_fallible, RAT-hash_is_for_change
:justifies: INV-authored_values_checked, RUL-checked_every_run

A hash tells whether a value changed, not whether it makes sense. A value can match its hash and still be
meaningless or dangerous, or be freshly typed and wrong; and a value valid in one run can be edited before the next. So
both checks are needed, every time.
:::

:::{rat} What is typed by hand can be mistyped
:id: RAT-hand_written_fallible
:status: ruled
:forced: yes
:follows_from: RAT-plain_json_record, RAT-why_did_this_change
:justifies: INV-authored_values_checked, RUL-checked_paths, RUL-checked_timezones, RUL-checked_positions, RUL-checked_filename_format, RUL-checked_numbers, RUL-checked_shapes, RUL-date_fallback_checked, RUL-invalid_value_stops, RUL-invalid_value_located, RUL-invalid_value_never_repaired, RUL-unknown_decision_field_refused, RUL-checked_development_subfolder_names

The user writes the configuration and the decisions by hand, so the tool cannot assume they are well formed. A
mistyped timezone or an unsafe path, reported early as a specific problem in a named place, is fixed at its source;
coerced, half applied or let through, it spoils a later operation, and the change it causes can no longer be
explained. Checking keeps every change explainable and the user its author. A field the tool does not read is
let through the same way: a name mistyped, or one from an answer the tool no longer takes, left in the record says
what the tool does not do — so a photo's position decision holding one is refused, the field named.
:::

:::{rat} One moment, one name, in both phases
:id: RAT-format_reads_no_zone
:status: ruled
:forced: yes
:follows_from: RAT-hand_written_fallible, RAT-misnamed_not_ignored
:justifies: RUL-filename_format_zone_free

Prep names a file from the time its camera recorded, which carries no zone; geotag names it from its corrected time,
a moment in its destination's zone. A field that reads the zone — `%z`, `%Z` — is empty in the one and filled in the
other, so one moment gets two names: a file geotag left as it was would be named afresh, and prep's check of a name
would hold a geotag name for a wrong one. Such a format is refused before it names anything.
:::

:::{rat} The library and the workspace lie apart
:id: RAT-library_and_workspace_apart
:status: ruled
:forced: yes
:follows_from: RAT-hand_written_fallible, RAT-library_is_ground_truth, CHC-local_folder_library
:justifies: RUL-library_place_checked, RUL-checked_paths, RUL-library_outside_every_workspace

A library inside the workspace would be merged into itself, the tool walking its own output as input. A workspace
inside the library is no safer: the library's own tools, digiKam among them, watch the library's folders and would take
the workspace's working copies — not yet geotagged, not yet named — for photos of the library, each to appear twice once
merged; and a destination folder named as the workspace would place photos inside it. Kept apart, each is only what it
claims to be.
:::

:::{rat} A folder's name is a place on disk
:id: RAT-folder_names_are_places
:status: ruled
:forced: yes
:follows_from: RAT-configurable_folder_names, RAT-hand_written_fallible
:justifies: RUL-checked_folder_names

Each managed folder's name becomes a folder at the workspace's top level. A name holding a separator would put it inside
another; a hidden one would be passed over as a hidden entry; two roles under one name would pour two folders into one;
and the control records' or the quarantine's name would mix media with the records about them.
:::

:::{rat} A list entry that cannot match sets photos aside unseen
:id: RAT-extension_entries_must_match
:status: ruled
:forced: yes
:follows_from: RAT-hand_written_fallible, RAT-class_decides_handling
:justifies: RUL-checked_extension_lists

A file's extension is matched lowercase and without its dot, so an entry written otherwise matches nothing, and every
file it was meant for is set aside as a stray without a word. An empty class would do the same to the whole class.
Checking the lists turns that silent loss into a named mistake.
:::

:::{rat} A snapshot fails before anything changes, not midway
:id: RAT-snapshot_name_early
:status: ruled
:forced: yes
:follows_from: RAT-hand_written_fallible, RAT-required_means_condition
:justifies: RUL-checked_snapshot_names

A snapshot's name the snapshot tool would refuse is found when the configuration is read, not when the snapshot is
taken, so a bad name never surprises an execution midway.
:::

:::{rat} The user keeps what they wrote
:id: RAT-invalid_decision_shown
:status: ruled
:forced: yes
:follows_from: RAT-decisions_are_the_users, RAT-hand_written_fallible
:justifies: RUL-invalid_decision_kept

Erasing an invalid decision would take away the very thing the user must see to correct it. Kept and marked, it shows
what was written and what is wrong with it.
:::

## Nothing overwritten, nothing left half-done

:::{rat} A plan describes the workspace as it was
:id: RAT-plan_can_be_overtaken
:status: ruled
:forced: yes
:follows_from: RAT-safety_not_on_the_plan
:justifies: RUL-target_free_at_execute

A plan is made from the filesystem at one moment, and the workspace or the library can change before it runs. The
plan's own collision check is the first defence; checking each name as it is written is a second, independent one,
which no plan, however careful, can stand in for.
:::

:::{rat} Safety and resuming rest on the moment of each change
:id: RAT-safe_at_each_change
:status: ruled
:forced: yes
:follows_from: RAT-safety_not_on_the_plan, RAT-recoverable_core
:justifies: RUL-operations_atomic, RUL-split_move_never_lost, RUL-rewrite_in_place_atomic, RUL-cross_fs_all_or_nothing, RUL-failed_operation_clean, RUL-failure_recorded, RUL-failure_never_done

That nothing is overwritten, and that an interrupted run is finished by running it again, hold only if each change is
safe when it happens. A half-done move, a half-written file, or a failure recorded as done would break both where no
plan can see it.
:::

:::{rat} A name differing only in case cannot be taken in one checked step
:id: RAT-case_rename_by_a_third_name
:status: ruled
:forced: yes
:follows_from: RAT-safe_at_each_change
:justifies: RUL-case_rename_rests_under_own_name

On a filesystem that ignores case, a file's name in another case is its own name: a move to it that refuses a taken
name is refused, and one that does not refuse cannot be told from an overwrite. The only way that keeps the check
that every name is free is to go by a third name, in two checked moves. Between the two the file is under that third
name — whole, and under a name only the tool gives, so the next run knows it for a rename half made and finishes it.
:::

:::{rat} A move is not undone to tidy a failure
:id: RAT-move_not_undone
:status: ruled
:forced: no
:follows_from: RAT-safe_at_each_change
:justifies: RUL-move_stands_when_recording_fails

A move that succeeded has left the file whole under its new name. Where the recording that follows it fails, moving
the file back would be a second change no plan records, and one that can fail in its turn, leaving the file where
neither the plan nor the journal says it is. The journal already says the operation failed, and prep plans from the
folders as they are: the next plan finds the file where it lies and records it.
:::

:::{rat} A power cut is an interruption like any other
:id: RAT-power_loss_is_an_interruption
:status: ruled
:forced: yes
:follows_from: RAT-safe_at_each_change, CHC-photos_matter
:justifies: RUL-rewrite_in_place_atomic

A rename can reach the disk before the bytes it names; after a power cut the file is then there and empty. A photo
lost that way is lost as surely as one overwritten, so the new file is made safe on disk before it takes the old
one's place, whatever that costs in speed: the archive outlives every run by decades.
:::

:::{rat} A temporary copy left behind is debris
:id: RAT-temps_are_debris
:status: ruled
:forced: no
:follows_from: RAT-library_shared, RAT-safe_at_each_change
:justifies: RUL-crash_temps_cleared, RUL-temp_name_own

Merge holds the library's lock, so a temporary copy found in a folder it places into was left by an interrupted earlier
merge, never one being written now. It bears no photo's name, so it does no harm either way: clearing it keeps the
library free of litter — hygiene, not safety.
:::

## Nothing changed outside a validated plan

:::{rat} A plan is read before anything moves
:id: RAT-plan_read_before_anything_moves
:status: ruled
:forced: yes
:follows_from: RAT-no_mutation_outside_plan
:justifies: RUL-planning_changes_no_media, RUL-planning_writes_only_its_records

A plan is there to be read before anything happens — by the user, and by the dry run that checks it. Planning that
changed a file would leave the workspace neither as it was nor as the plan intends, before anyone agreed to either; and
planning again, which the user may do as often as they like, would change it again. So planning only reads, and writes
only what reading produced: the plan, the decisions it asks for, what spares the next run reading it all again, the
changes the user accepts and their answer on the table of countries, with the table — and once, the configuration
the plan itself is made under.
:::

:::{rat} What was reviewed is what happens
:id: RAT-what_was_reviewed_happens
:status: ruled
:forced: yes
:follows_from: RAT-no_mutation_outside_plan, RAT-why_did_this_change
:justifies: RUL-execution_only_the_plan

What the user reviewed — the plan, its dry run — is what must happen. An execution that decided afresh would act on a
judgement nobody saw, and a difference between the plan and what was done could not be explained from the record.
Deciding again is planning's work: when the workspace has moved on, the plan is stale and refused, and the user plans
again.
:::

:::{rat} Jobs buy time, not outcomes
:id: RAT-jobs_buy_time
:status: ruled
:forced: yes
:follows_from: RAT-what_was_reviewed_happens, RAT-idempotent_reruns
:justifies: RUL-execution_jobs_change_nothing

Applying a plan in parallel only saves time, and how many jobs suit depends on the machine of the day. If the count
could change which name a photo got, or what a record says, the outcome would turn on how a run happened to be timed —
neither reproducible nor what the user reviewed. So every choice is made before the parallel work starts, each worker
touches only its own files, and the results are gathered in a fixed order.
:::

:::{rat} A plan is the decisions of its code
:id: RAT-plan_is_its_codes
:status: ruled
:forced: no
:follows_from: RAT-what_was_reviewed_happens, RAT-no_mutation_outside_plan
:justifies: RUL-plan_carried_out_by_its_code

A saved plan is the decisions of the code that made it: names, copies, places, a time and a position for each photo,
a target in the library. Carried out by another build, it would apply decisions the running code would not make — a
fault the upgrade fixed among them, and at merge into the library, the one place nothing is re-planned from. A version
number cannot tell builds apart while every local build carries the same one; the code's own fingerprint can. Planning
again is cheap: prep's memo keeps what it read, merge's cache the library's fingerprints, and geotag plans again from
its decision records.
:::

:::{rat} The journal is the run's own account
:id: RAT-journal_is_the_account
:status: ruled
:forced: yes
:follows_from: RAT-no_mutation_outside_plan, RAT-consolidated_log
:justifies: RUL-every_change_journaled

The journal is the history of a run: what it changed, in what order, and how each change ended. The logs are built from
it and the archival package keeps it, so a change missing from it is a change no record explains — the one thing the
record exists to prevent.
:::


## The workspace as the last execution left it

:::{rat} The only hand changes are the expected ones
:id: RAT-workspace_as_last_left
:status: ruled
:forced: no
:follows_from: RAT-no_mutation_outside_plan, CHC-photos_matter
:justifies: RUL-workspace_checked_first, RUL-check_covers_media_folders, RUL-unexpected_change_stops

The owner: *"I wonder if before each run, as a rule, there should be a quick check to see if anything unexpected
happened. The only manual moves in a workspace should be the moves to by-dest. This should also make the processing
safer."* Each phase plans from the files as it finds them, and a scatter of particular checks — a time changed by hand,
a fingerprint changed after the plan, a hidden folder, a stale plan — catches only what one of them happens to look
at: a photo replaced, changed or put in by hand outside the inbox passes the rest, and is planned on as if the tool had
left it there. Once found, a different photo at the path a removed one freed took that photo's history. One comparison
with the state the last execution left closes the gap for every phase alike, before anything is built on what changed.
The inbox is where the user puts things, so it is never compared; the control records are compared by their own
checks, which know what each may hold.
:::

:::{rat} A person sorts, culls and fixes by hand
:id: RAT-expected_hand_work
:status: ruled
:forced: no
:follows_from: RAT-workspace_as_last_left, RAT-piggyback_on_the_destination_sort
:justifies: RUL-sorting_passes, RUL-culling_passes, RUL-moved_back_passes, RUL-hand_time_passes, RUL-maintenance_unchecked

The work a workspace waits on is a person's: sorting photos into destinations, moving them between destinations and
renaming them, throwing out the poor ones, putting back one sorted wrongly, giving a photo with no recorded time one by
hand. Each is expected, so none stops a run. A deletion in missing metadata, the strays or the quarantine is not: those
hold what prep set aside, and the quarantine changes only by prune. The maintenance commands are not runs on the photos
— prune changes the quarantine itself, the library's setup touches no file of the workspace, the editor writes only
the user's answers — so they compare nothing.
:::

:::{rat} The entries tell a moved, changed or copied file
:id: RAT-entries_tell_enough
:status: ruled
:forced: no
:follows_from: RAT-workspace_as_last_left, RAT-decoded_pixel_identity
:justifies: RUL-change_told_by_entries, RUL-copy_passes

A check every run makes has to be quick, so it reads no file: a file's path, size, modification time and identity on its
filesystem are enough. The owner: *"a replaced file would also typically have a different inode."* An untouched file
keeps its size, time and identity, a replacement keeps none of them reliably, and a move keeps them under a new path. A
file of the same size and modification time under a new inode is a copy, or a restore from a snapshot: a replacement
almost never keeps the modification time to the nanosecond, and the fingerprint read again would prove nothing — the
contrast {need}`RAT-decoded_pixel_identity` draws — since it covers the pixels and a time changed by hand passes it.
:::

:::{rat} What a person changed is part of the account
:id: RAT-hand_changes_named
:status: ruled
:forced: yes
:follows_from: RAT-consolidated_log, RAT-durable_record
:justifies: RUL-allowed_changes_named, RUL-accepted_changes_logged

A photo deleted, moved back or given a time by hand is gone or changed by no command, and the record of what was done
would not otherwise say so; a change accepted is one the user chose to keep. The log of the run that finds each names
it, so the account of the workspace stays whole.
:::

:::{rat} Each execution records the state it leaves
:id: RAT-tool_leaves_its_state
:status: ruled
:forced: yes
:follows_from: RAT-workspace_as_last_left, RAT-idempotent_reruns
:justifies: RUL-execution_records_state, RUL-planning_leaves_record, RUL-record_needed, RUL-first_prep_compares_nothing, RUL-prune_removals_no_difference

The tool's own work changes the entries too: prep moves and renames, geotag writes an original through a file renamed
over it — a new inode, size and time, its fingerprint the same — and renames it, merge moves photos out. Unless each
execution records the state it leaves, a failed one included, every run after it would stop on the tool's own work. A
plan changes no file, so it leaves the record as it was. Prep can begin from the files alone, so a first run compares
nothing; geotag and merge build on what prep recorded, and without a record a change since could not be told. A prune
is the one way a user may take from the quarantine, so what it removes is taken out of the record with it.
:::

:::{rat} A run killed outright left its work in writing
:id: RAT-interrupted_run_left_in_writing
:status: ruled
:forced: no
:follows_from: RAT-tool_leaves_its_state, RAT-idempotent_reruns
:justifies: RUL-interrupted_work_passes, RUL-interrupted_work_exact

An execution records the state it leaves at its end, a failed one included — but a run killed outright, by a power
loss or a killed process, never reaches its end, and the next run would list its half-finished work as changes by
hand, to be accepted once by a user who made none of them. The run did leave its work in writing: its plan says where
each file goes, and its journal notes what it did and, for geotag, the state each photo was in after its write. A
change that is exactly what an operation of that run leaves is the tool's own work and passes unasked; the owner ruled
it so (*"both recommended"*). Exactly, because the check exists to catch what no command made: a file anywhere else, or
with another entry, is not that run's work however near it comes, and stops as any other change does. What a killed run
did after its last note — a photo written while the journal was not yet — is not in writing, so it is asked.
:::

:::{rat} Accepted once, by the code of the list
:id: RAT-accept_once_by_code
:status: ruled
:forced: no
:follows_from: RAT-workspace_as_last_left, RAT-durable_record
:justifies: RUL-stop_gives_acceptance_code, RUL-code_accepts_only_its_list, RUL-acceptance_recorded, RUL-accepted_change_not_stopped_again

A change the check did not expect may still be wanted — a photo edited on purpose, a file restored. Writing an
acceptance into a file by hand was rejected — the owner: *"hand accepting these is tedious"* — so the stop prints the
command to run again with a code made from the list as printed. The code accepts that list and no other: a change made
since the list was printed — one more file — is not what the user saw, so the command stops again and lists them anew.
An acceptance is recorded, kept and archived like the other records, so it can be read later why a run went on; and an
accepted change is part of the state from then on, so it stops nothing again.
:::


## The workspace's filesystem

:::{rat} A workspace is local, by a list of the kinds known to be
:id: RAT-workspace_is_local
:status: ruled
:forced: no
:follows_from: RAT-live_lock_never_taken, RAT-one_filesystem_specific_part
:justifies: RUL-workspace_local_filesystem, RUL-local_filesystem_checked_first, RUL-not_local_stops, RUL-not_local_named

The workspace is where the originals move, again and again, under one lock; on some network filesystems that lock
guards the runs of one machine only, and which ones cannot be told from inside a run. The workspace's database is no
safer there: its own locking is known to fail across a network. A workspace has no reason to be shared — it is one
place made for one ingest — so a local one costs nothing, and the question is settled for it rather than left to each
filesystem. The kinds known to be local are listed, not the network ones: a kind the list does not know is refused,
so no new network filesystem slips through, and a local one left off costs a refusal that names it. No setting turns
the check off: it would be the one switch that rests the safety of the originals on a filesystem's goodwill. Asked
before the lock is taken, it is never mistaken for a run in progress.
:::

:::{rat} A missing requirement is named before it fails a change
:id: RAT-filesystem_tried_first
:status: ruled
:forced: no
:follows_from: RAT-one_filesystem_specific_part, RAT-safe_at_each_change
:justifies: RUL-filesystem_requirements_tried, RUL-filesystem_lacking_stops, RUL-filesystem_lacking_named, RUL-filesystem_trial_leaves_nothing, RUL-library_requirements_tried, RUL-library_tried_before_lock, RUL-library_lacking_stops, RUL-library_lacking_named

A filesystem without one of what every change rests on — a FAT or exFAT card, some network shares — fails at the run's
first lock or move, with that call's error and no word of why: a lock it cannot take reads as a run in progress, a move
it cannot refuse is found only once a photo was to be moved. Tried first on files of its own, each costs a few
milliseconds, and the run stops before it has changed anything, naming what is missing. Tried at every run, since a
workspace or a library can be moved, or a different filesystem mounted at its place, between two runs; and removed
after, so that a refused run, a sealed workspace's included, leaves no trace of having asked.
:::

:::{rat} Within a workspace, every move is one rename
:id: RAT-workspace_one_filesystem
:status: ruled
:forced: no
:follows_from: RAT-safe_at_each_change
:justifies: RUL-workspace_one_filesystem, RUL-one_filesystem_checked_every_run, RUL-workspace_moves_one_filesystem

On one filesystem every move a workspace sees is a single rename: nothing to copy, nothing to verify, no temporary copy
to leave behind. A workspace is one place made for one ingest, so nothing needs it spread over volumes; one that is
would turn prep's ordinary moves into copies, slower and less safe. Only the library is a place apart, and only merge
crosses into it. Checking every run, not once, catches a volume mounted into the workspace since the last.
:::


## The decision editor

:::{rat} A save answers what the user saw
:id: RAT-save_what_was_seen
:status: ruled
:forced: no
:follows_from: RAT-decisions_are_the_users, RAT-acceptance_is_of_what_was_shown
:justifies: RUL-save_only_what_was_shown

A decision is the user's answer to a proposal they were shown. A plan run since the editor loaded may have changed the proposal; a save laid over it would record an acceptance of something the user never saw, or drop an answer whose question is gone and report success.
:::

:::{rat} One editing session answers the decisions
:id: RAT-one_editing_session
:status: ruled
:forced: no
:follows_from: RAT-save_what_was_seen
:justifies: RUL-one_editor_at_a_time, RUL-editor_kept_until_stopped

Two editors open on one workspace would each show the decisions as they loaded them, and the first to save would make
the other's next save one over records it never showed — refused, with whatever the user had answered there since. One
editor at a time keeps the answers in one place. An editor cannot tell when its user is done: a page left open is still
the session, and a browser closed tells it nothing. Giving the workspace up between requests would let a second editor
in between two saves of the first, so it is kept until the editor itself is stopped.
:::

:::{rat} A save cut short leaves its earlier records, not its later ones
:id: RAT-save_in_dependency_order
:status: ruled
:forced: no
:follows_from: RAT-save_what_was_seen, RAT-recoverable_core
:justifies: RUL-save_writes_in_order

A save of several records is several writes, and a power cut or a killed editor can fall between two of them. The
drift check is proposed from the times the time decisions settle, and the GPS decisions from both; written in
that order, a save cut short leaves the earlier records with their new answers and the later ones as they were — no
answer stands on an earlier one left unsaved, and saving again finishes the rest. The summary's acceptances and a
camera group's class stand on none of the three, and come after them.
:::

:::{rat} The editor's save, too, keeps what it replaces
:id: RAT-save_keeps_the_replaced
:status: ruled
:forced: no
:follows_from: RAT-superseded_plans_recoverable, RAT-recoverable_core
:justifies: RUL-save_keeps_the_replaced

The decision records hold the user's typed answers. A re-plan already keeps the earlier record; the save is their other
writer, and without a copy an answer lost to a mistaken save or a fault of the editor is gone, recoverable from
nowhere. Kept among the re-plan's copies, every earlier version of a record is in one series, in the order it was
replaced. The configuration is left out: nothing else that rewrites it keeps a copy, and the save's change to it is a
camera group's class or its naming as several bodies, plain to see and to change back. The answer to whether to
download the table of countries replaces nothing: the editor gives it only where none is recorded.
:::

:::{rat} Every question can be answered in the editor, and by hand
:id: RAT-every_question_answerable
:status: ruled
:forced: no
:follows_from: RAT-save_what_was_seen, RAT-editor_writes_only_decisions
:justifies: RUL-every_question_in_editor, RUL-every_question_answerable_by_hand

A question the tool asks and the editor cannot answer sends the user to a text editor, a terminal and the reference to
find the field — the work the editor exists to spare — and a question answered only outside the tool is not one the
tool keeps track of. The owner ruled *"the user should be able to answer all questions in the editor"*, so each
question gets its view as it is built. The editor is the easier way, never the only one: *"the editor is not the only
possibility to answer, I need to keep the option to manually give answers, so the snippet added for a new camera needs
to stay"* — every answer is a field of a record, written there by hand as well, and documented; a camera group's class,
and its naming as several bodies, are the answers kept in the configuration, where geotag's printed lists are pasted
and where the editor writes them; the answer to whether to download the table of countries, though prep asks it, is
answered there too, in the record that keeps it ({need}`RAT-zone_table_answered_anywhere`).
:::
