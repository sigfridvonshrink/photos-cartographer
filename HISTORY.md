# photos-cartographer — why

*What was decided and why, newest first. A record: never corrected forward. Per-commit detail is `git log`.*

## 2026-12-02 — a trip to London run through before 3.2

The build was run on a real trip, prep to merge, before the release. It ran through; two things the owner met on the
way were changed.

- **The editor names countries as people do.** The country picker took its names from the zone database's table,
  whose names are chosen so that related ones sort together: the United Kingdom is "Britain (UK)", under B, and the
  owner found no UK in the list. The picker now shows and sorts each country by its usual English name, the browser's
  own (Unicode CLDR), keeping the table's where the browser has none. Only the shown name changed: the code saved,
  the table and its fingerprint are the zone database's, so no plan went stale. One rule of naming for every country
  was chosen over an exception for the one that was missed.
- **Merge's package is named for the minute it was made**: `photos-35-archive-YYYY-MM-DD-HH-MM.tar.gz`, in the host's
  local time. The package is what is kept when a sealed workspace goes, and the owner keeps them together — *"an
  workspace archival folder where many such archives would be stored"* — where one name shared by all would have each
  overwrite the last. A package of an earlier minute, left by a run that failed before the seal, is kept and carried by
  no later one. Finalize's package keeps its name: merge's supersedes it. A rule, its reason and the build item that
  names the file were added to the corpus.

## 2026-11-21 — the corpus read against itself: seventeen contradictions ruled

The corpus was read without the code, a reader to each phase and one to the shared contract, for rules that cannot
both hold. Seventeen pairs were put to the owner with a side suggested for each, and ruled as suggested. Nearly all were one shape: a rule
stated without exception, and its exception stated elsewhere and never linked. Each general rule now names what it
leaves aside, and the rule that states the exception links it with `excepts`.

- **A move whose recording fails stands.** Moving the file back would be a second change no plan records. A rule of
  its own, with its reason, beside the rule that a failed operation leaves its file as it was.
- **A library place found holding the photo is the photo already there**, at execute as at planning: the rule that a
  taken name blocks, and the rule that execution re-derives nothing, both say so. The exception was declared by a
  build item; it is now the intent's.
- **Finalize records the acceptance it is given**, as a dry run and a plan do.
- **The tracks are a dependency by what of them a decision reaches**, not by every byte under the root.
- **A file prep's own plan files on, or moves to missing metadata, is not misnamed**; one moved there takes its
  untimed name.
- **A duplicate in the first dump is set aside from where it lies**, not moved to the inbox first.
- **Finalize and merge judge a photo's position by the record** — the writes carried out and prep's reading — so
  that neither needs the metadata tool.
- **Prep run between execute and finalize no longer stops merge.** Finalize passed over the rewritten handoff and
  merge then refused it, holding the handoff to the plan's pin. Finalize now records the handoff as it found it, in
  `photos-26-finalized-media.json`, and merge holds the workspace to that. The one change of behaviour.
- **No timezone passes down from or through a country of several.**
- **A run refused for want of a required snapshot writes its summary**; geotag's rule says so as merge's did.
- **Merge refuses a photo finalize did not record or one changed since**; a photo gone is for its plan to account for.
- **A fingerprint a move carried, geotag left or the memo keeps is not taken afresh**, and metadata is reused across a
  recorded move.
- **A database image is left untouched by a run that stops before capturing a new one**; what fails after leaves the
  new image. *Sealed* is defined by the mark, not by success.
- **The control records' place, the quarantine and a top-level version-control directory are not quarantined** as
  hidden entries of a first dump.
- **Prep's own dry-run rule is gone**: it said less than the shared one it refined.
- **An unchanged re-plan of prep writes nothing.** The rule said so of every phase; prep's plan named its run, so no
  two were ever the same and every re-plan set a copy aside. Prep now compares what the plan says — its operations,
  blockers, preconditions, inventory and dependencies — and keeps the saved plan where that is the same. A kept plan
  an execution had begun under is executed again under its id, the earlier journal set aside as it already was for a
  plan executed twice. The second change of behaviour.

The same reading found the build stating things the intent did not. No build item now declares an exception to an
intent rule: a rename of case alone, resting between its two moves under a name of the tool's own, and geotag's
clearing of its own interrupted write, are exceptions the intent states. A photo the user moved to its place in the
library now named is carried forward — the owner: *"add intent rule"* — where before only the build said so. The
distance at which an own position counts as contradicted is the configuration's own, not the anchor's; and three checks
of the configuration have rules: a filename format that varies with the time, one that ends in nothing shaped like a
suffix, and the development subfolders' names.

One word now means one thing. Remaking the package at merge is *repackaging*; *seal* is left to the mark merge
writes. *Hash* is a digest of exact bytes and *fingerprint* a media file's identity, in prose as in the definitions —
the fields named `*_fingerprint` that hold a hash keep their names. photos-22 is the *drift check*; the decoder is the
*image engine*; a quarantine's evidence file is its *manifest*; a phase's copy of the database is its *image*, and the
database a record, not a cache. A *true time*, a *folder fallback* and a *blocked photo* — one photo merge's plan holds
back while it places the rest, against a blocker that stops a command — are defined. Three rules and a rationale took
the new words into their ids.

Reasons that had fallen behind their rules were brought up to them: why no offset comes down the folders, now that a
camera's day is shared across destinations; when a file comes in already carrying the untimed mark; that merge does
remove one copy unasked, the workspace's, of a photo the library holds; that a library place is confirmed by the
bytes merge placed. The headings lost their numbers, which the three levels had never shared.

Every rule now has a build item, as the owner ruled when the leaner corpus was weighed. Sixty-three rules had none:
twelve were realised by an item that did not name them, and fifty-one took forty new items, each written from the code
by a reader that changed nothing, and stating only what it found there. Three invariants keep none — each is carried
by its rules.

Three checks hold what was put right, each failing the build: an exception stated by anything but a rule; a rule no
build item realises; a retired word, from a list kept beside the corpus.

Writing the build items showed four rules the code met only in part, and the owner ruled each for the rule:
`prep plan` prints its summary — *"print at plan"* — where it had only saved it; a merge that does not end whole says
the workspace is not sealed — *"print it"*; every stop on a missing managed folder tells the user to restore it,
prep execute's and `init-library`'s now too — *"add it"*; and a link below the top level stops `prep plan` before
anything is saved — *"stop before saving"* — no plan, no memo, no zone-table answer, where a blocked plan had been
written.

The review's smaller findings were then worked through, a reader to each document set changing only its own files.
Links were made to bear their relation: a rule that upholds an invariant says `upholds`, one that states an exception
says `excepts` and is named by the rule it excepts, a `refines` that narrowed nothing was repointed or dropped where
another reason reached the rule. Enumerations stated twice were made one from the code — prep's stage order, a plan's
contents, the exit statuses, merge's plan fields — and the handoff's file record got a build item of its own. The
order every command checks in is said once: the filesystem, the lock, the seal, one filesystem, the shape, the
workspace. `anti`, the mark of a rule that forbids, was set on every rule that does and taken off those that only
oblige. The check for retired words reads a paragraph at a time, a phrase broken across two lines being still the
phrase. Prep's dry run lost a listing of blockers that no plan could reach.

What the readers could not settle was put to the owner in one list, each with a side suggested, and ruled *"All as
suggested"*.

- **Photos sharing a fingerprint are each merged on their own.** The same picture sorted into two destinations stays
  twice in photos by destination — prep's duplicates stop at its door — and merge knew a photo by its fingerprint
  alone: one copy took the other's final name, one was carried forward on the other's record, and a copy deleted from
  the library by hand still counted as merged, the workspace sealing over a photo in neither place. Merge now joins a
  photo to its rename by its path, by fingerprint only where it is the one photo of that value, and carries a photo
  forward only on a record of its own path and fingerprint; the log names each copy's place.
- **Held as one value, moved together to one value, they merge** under a changed image engine, where each had been
  blocked for a reason that was false. A value that splits in two blocks, which it had not.
- **A merge begun is a state.** From the first photo moved until the seal, prep and geotag stay allowed — a blocked
  photo may need them — and a fresh merge plan carries every photo an earlier plan placed, whether or not the
  finalized set still lists it. Before, prep and geotag run again left those photos out of the next plan, and the
  workspace sealed with no word of where they had gone. Such a photo is only ever checked in the library: nothing at
  its old path in the workspace is its.
- **A failed read of a folder's metadata does not block a file whose record is still valid.**
- **A track point's time is read whatever its precision, on every Python**: the tool reads the form itself, a
  fraction of any length cut to microseconds. A time not in that form is passed over, as one unreadable was. A lowercase
  `z` is read, `24:00:00` is the next day's midnight, and an offset of minutes above 59 or past fourteen hours is
  refused; each point passed over is reported with its file and index, as before.
- **An offset is shared, or taken from what the photos record, where the camera's own GPS gives none** — positions on
  no track measure nothing of the clock.
- **The package leaves out an earlier package; a library file under the photo's name in another case, holding it, is
  the photo already there; finalize and merge stop on a prep log the handoff does not vouch for** — each already so,
  now a rule's.
- **Twelve rules were split out** of nine that carried more than one obligation, **seven ids renamed** to what their
  items now say, and a merge rule moved from geotag's intent to merge's. A definition carries no obligation, so no
  build item `realises` one: each that did now `uses` it.

Three things the building first left open were then closed. **A move an execution was killed before recording is
carried all the same**: where prep and geotag were then run before any new merge plan, the photo was in the library
but out of the sealed record. Merge's journal is now written before the first move, so a later plan knows an execution
of the plan began; with that, the place the plan gave the photo holding it, and no finalized photo carrying its
fingerprint under a path no earlier plan knows — a photo renamed or sorted elsewhere since, still to be merged as
itself — the move is taken as made. A plan no execution began placed nothing. **Finalize, run again, keeps geotag's
steps of a photo no longer in photos by destination**, from the log it replaces; merge no longer looks for them in the
logs set aside. **The merge log's `library_path`, and the fingerprint map's `from` and `library_path`, are always
lists** — they were a string for one photo and a list for several sharing a fingerprint.

## 2026-11-17 — a leaner corpus measured, and dropped (BACKLOG 57)

The corpus is about three quarters the size of the code by words, and the owner asked whether that was overdoing it.
The shape was ruled — keep the rules, the definitions, the reasons that carry a judgement and the tests; keep build
items for the mechanisms that protect the originals and for every record's format; move what is only display out to
the preferences; fold forced reasons that only restate their rule — and every build item, rule and forced reason was
then classified against it before anything was cut.

The corpus proved dense, not padded: nearly every build item states a check that stops a run, a safety mechanism or
a record's fields, and code detail sits as clauses inside them, not as items of its own. Two rulings in review kept
more: naming the cause of a stop, and what to do, stays a rule; every rule keeps a build item. What remained — 15
build items, 189 clauses of function and constant names, 10 report rules, 21 forced reasons — came to about 3% of the
corpus's words, and the owner judged it not worth the churn. The item is closed; walks stay whole.

Two answers from the review stand for when those rules are next touched: the count of photos each destination's
fallback placed is a preference, not a rule, photos-23 and the editor showing the same; merge's end report keeps, as a
rule, each photo left out with why and whether the workspace is sealed, its counts a preference. One slip the review
found was fixed: a build item named the journals by run, where the rest name them by plan.

## 2026-11-17 — tried on live data before 3.1

The build was run on a real workspace, prep to merge, before the release. What that showed was fixed.

- **Prep no longer fingerprints again what geotag has just proved.** A `geotag plan` after `geotag execute` re-preps,
  and prep decoded every photo geotag had written or renamed — two minutes for 150 RAWs. Geotag's journal now records,
  for each photo it left, the path it found it at and the fingerprint it confirmed after the write; prep keeps a
  photo's fingerprint while the photo is as that journal says. A photo changed since, a write not confirmed, a journal
  that cannot be read or another image engine still means a fresh decode; the metadata geotag wrote is read again. The
  owner chose that prep read geotag's record over geotag writing prep's cache: each phase writes only its own.
- **The editor shows where a placed photo is.** photos-23 now records each placed photo's position. Clicking its row
  copies the position in the form the coordinate field takes, and opens the photo on the map there, where a position
  can be set by hand; a photo's own position opens on the map to look at only, geotag keeping it. Every position set
  by hand has a visible way back.
- **Messages that misled now say what they mean**: the stop when prep's plan would quarantine or move media names it
  in plain words, and a decision record not yet written says which command writes it.
- **What the third walk left open was closed**: execute refuses a managed folder lost since its plan, rather than make
  it again by a move into it; a hidden track file at the root of a first dump is tested; a test mark without an id —
  78 of them, silently dropped from the corpus — now fails the build.

## 2026-11-17 — a third walk: the code held to the corpus as it now stands

The whole code was walked against the corpus as settled, in both directions — every rule and build item against the
code, every function against the items — and every high-criticality rule broken on purpose to see its tests fail. The
walk was completed where it had stopped short: build items only spot-checked were traced clause by clause, code left
unswept was swept, and every mutation was run again with clean bytecode, stale compiled files having misled a few.
About 1,050 items were checked and some 610 mutations run.

- **One finding was unsafe:** withdrawing an answer to a contradicted position cleared the photo's own GPS instead of
  giving it back. It now writes the photo's own position back from its pin, and marks a time corrected only where
  geotag wrote it.
- **The code was brought to the rules it broke** — some sixty places. Among them: the console executed a plan made
  again in a terminal without showing it; merge did not check that geotag's records belong to the plan it reads;
  prep's check of the workspace could be skipped, and a deleted configuration was quietly made again; prep recorded
  the ImageMagick of its execution, not its plan's; a hidden track file in the dump was set aside instead of refused; a
  linked track file was read; a decision did not follow a photo through every fingerprint; a set-aside JPEG never
  caught up with a RAW geotag had written; an unforeseen error in prep's execution ended as if the workspace were
  locked.
- **Tests now catch what they claimed to**: some ninety gaps closed with a test or a mark, and every test runs under a
  time limit.
- **The owner's questions:** an offset borrowed from another destination or day holds within the tolerance; a day
  split at a change of the clock passes no offset on, and is held against the same day elsewhere; an answer to a
  contradicted position holds until withdrawn; the distance that calls an own position contradicted is a setting of
  its own; the database image counts as made once captured; geotag checks all three decision records before writing
  any; the case-only rename through the tool's own temporary name, and the quarantine compared whole, are stated as
  they are; the editor settles a date or a folder's fallback below it live; withdrawing a time kept asks again; fields
  nothing reads are dropped; merge keeps each run's summary beside the next.
- **Twenty more preferences** joined the owner's, choices that change nothing that counts.

## 2026-11-17 — the contradictions settled with the spec as the authority

The corpus's contradictions were sorted again: each as its two sides, the side the owner ruled taken, the code
counted only as the cost of a choice. Most were a rule worded wider than the exceptions its own children state, or a
list missing what another ruled node adds; those were reworded. The owner's questions:

- **A day with no GPS of its own is offered the neighbouring day's offset** before the one its photos record.
- **Geotag's execute and finalize stop on the loop's gates** as its plan does — the inbox, photos by date, a
  non-photo or an unrecorded photo in photos by destination; a name the plan gives counts as recorded.
- **"No workspace inside the library"** looks for this workspace at any depth, for others among the library's
  folders only; **the workspace check leaves hidden files aside**.
- **Geotag removes an interrupted write's leftover only where its own journal shows that write begun** and never
  confirmed; any other leftover stops the plan, named, and holds its photo back — the same name is what the user's own
  exiftool leaves, and it may be the only whole copy.
- **The question of the table of countries is answered in the editor too, and by hand** — the owner having said
  *"the user should be able to answer all questions in the editor"*.
- **Tracks kept in the control directory stay out of the archival package.**
- **The owner's preferences.** Choices that change nothing that counts left the rules for a section of their own in
  docs/design/decisions.md: the console's summary before an execution, whether the filesystem checks come before the
  lock, what a report counts as reused, where merge reads in the library.

## 2026-11-16 — the corpus audited against itself

Every node of the corpus was checked, reading the corpus alone, against the nodes it links to and is linked from and
against the whole: some three hundred findings. A first sorting read the code to settle them and took, where two
nodes disagreed, the side the code follows; the owner stopped that — *"I asked you to assess the corpus without
reference to code"* — and the contradictions are being sorted again with the spec as the authority. What did not
choose between two statements was applied. The owner's decisions:

- **An unforeseen error ends with a status of its own**, 4, never 1, which says the workspace was locked.
- **A file whose camera fields are all blank names no camera**, rather than making a camera group of its own.
- **An unknown field in any decision is refused**, in the time and drift decisions as in the GPS ones.
- **Merge compares a photo with every library file at its place**, each case variant of its name, so one the library
  holds byte for byte is never placed again.
- **A country said inside a folder already in another is taken out** — kept, and now stated as the one exception to
  nothing overwriting what the user wrote: the folder lies inside the other country.
- **Deleting a stray by hand stops the next run until accepted**, and the corpus now says so throughout.
- **Merge records a refusal for a library short of room** as it does for a failed required snapshot.
- **The prune of the quarantine rests on being the user's explicit, listed choice**, not on the quarantine holding
  only spare copies — an interrupted write's leftover may be the only whole copy.
- **An offset the photos' own GPS times gave is kept for the day's later photos** while the photos it came from are
  there and no new GPS evidence disagrees — as the rule the owner ruled already said.
- **Choices that change nothing that counts are not rules.** On whether the console's summary before an execution
  belongs in the rules: *"this does not affect the behaviour that counts in the sense that it can happen before or
  after without affecting what matters. Such choices are build choices and should be ruled under a separate heading
  as my preferences."*

Applied with them: definitions for the handoff, the quarantine, the dump, a blocker, a media class, an anchor, a
recorded offset, a photo's own values and the filesystem's requirements; a build item for the workspace lock, which
had none; some hundred missing links between the build and the rules it carries out; an exception linked as one,
not as a refinement; the editor and the workspace's filesystem in sections of their own.

## 2026-11-16 — a second walk of the code against the corpus

The code changed since v3.0.0 — some 9,700 lines, built rule first — was walked against the corpus again, and each
rule it touched broken on purpose to see its tests fail. Ruled *"All as recommended"*:

- **A photo merge placed is confirmed by its bytes.** A merge cut short, ImageMagick upgraded, and the next plan read
  the library's copy as gone, so the workspace could never seal. Execute now journals each placed file's hash; a later
  plan confirms the place by it, whatever ImageMagick reads.
- **A failed prep execute keeps the hand changes it passed.** A RAW deleted before it was otherwise lost from every
  record, and its JPEG was never quarantined.
- **Geotag judges the offsets the photos' own GPS fixed before the guesses**, so a guess never stands on a fix the
  same pass withdraws. **A set-aside JPEG left behind takes its RAW's name.** A run the snapshot stops records no
  tracks as used.
- **The editor** writes no acceptance into a day geotag withholds; its phone "accept" takes effect; it previews the
  offset accepted; it offers no time geotag cannot read; a stale split can be cleared.
- **The console's Accept** on an execute the page never ran opens the confirmation gate; it no longer sends a merge plan
  that cannot be read to be planned again.
- **Merge checks the workspace before it validates**, as the rule says; a record of the wrong shape is unreadable, not
  a traceback. **Prep:** a prune cut short is no change; an inbox source is looked for on disk; one photo in two
  destinations is matched by path. An unreadable answer about the table of countries stops the run; its download
  follows no redirect off HTTPS.
- Six build items caught up with the code; four high-criticality behaviours no test caught a break of now have one;
  the editor's own test suites count in the corpus.

## 2026-11-16 — an inherited fallback applies itself; the editor grouped by what can differ (BACKLOG 56)

- **An inherited folder fallback applies itself.** It used to be a proposal each destination had to accept. The owner:
  *"The idea is not to manually accept it for all children but to manually override if I want for the children."* —
  and *"An inherited fallback applies itself - yes but I should be able to be overriden at child destination level, in
  one go, not to be overriden at image level."* A fallback written for a destination outranks the inherited one and
  passes to the destinations below; emptied, the inherited one returns. There is no "none" to write: the owner wants
  no unlocated photos. The user is told, per destination, how many photos the fallback placed and whose fallback it
  was, and each such photo is recorded with why the tracks missed it.
- **The editor's views are grouped by what can differ**: a level only where its members can carry different answers;
  a level of one folds into its parent; what waits is open and first; destination, then its own decisions, then
  per-camera ones, then single photos. The GPS view is a tree whose destinations open on two buckets, Fallback and
  Placed (Unplaced where no fallback reaches), broken down by why or how. It has no camera level — the owner: *"the
  per camera buckets should be showed only if there are decisions that might be different for different cameras"* —
  but names a camera's day whose photos all fell back though tracks had points that day. In the Time view the cameras
  the photos settle fold into one line.

## 2026-11-16 — dates for scans, zones asked once per place, fingerprints across ImageMagick (BACKLOG 7, 11, 14, 22, 28, 40, 47, 55)

- **A date fallback per destination** for photos with no recorded time — scans above all. The owner: *"date could be
  any of Y, YM, YMD, with missing parts filled as 1; same cascade; what gets written is (a); scanner order ok"*. Set on
  a folder in the time decisions, passed down, used only for a photo with no time of its own; written as 00:00:00
  local on the filled day, no XMP; never placed from the tracks and never clock evidence; named in file-name order. A
  photo no date reaches still stops geotag, now once its question is written, so it can be answered.
- **A timezone is asked at every level** where an answer would reach a destination still waiting, containers and the
  root included; an answer passes down and ends the asking below it — the owner: *"This should not multiply
  choices - once a time zone is set, children destinations should not ask any longer"*.
- **Within a country of several zones, the photos propose the zone**: the one zone whose offset fits every offset the
  destination's phone photos record. BACKLOG 14 — a zone from the positions — is declined: it needs a boundary
  database the tool does not take. The rationales speak of places and countries, not trips.
- **The country table** is the host's; where the host has none, a copy downloaded from IANA once, only on the user's
  word at the first prep plan — refusing keeps a carried copy that may be stale — else that carried copy. The plan
  records which and its hash.
- **A photo whose fingerprint a newer ImageMagick changed is merged** when finalize's record proves it the same file
  and old and new values pair one to one; the pair goes into merge's package, and geotag's sealed records are never
  rewritten.
- **Anchor candidates are found by place** through a grid over the track points: same results, about a hundred times
  faster on years of tracks. **Sub-second times** are read beside CreateDate and ModifyDate too.
- **Rationales split** where they justified forced rules and judgements alike; a duplicate rationale folded into the
  philosophy's; the job-count rule hung on the right parent.

## 2026-11-16 — the filesystems, the library's room, a torn plan, a culled RAW (BACKLOG 18, 27, 48, 54)

- **The workspace must be on a local filesystem** — known by its type against a list of kinds known to be local,
  anything else refused, naming it; no setting overrides it. Every run first tries, on scratch files, what it needs of
  the filesystem — the lock, an atomic rename, a move refusing a taken name, syncing — and stops naming what is
  missing. The library may lie on a network share; merge tries it the same way first. Two machines merging into one
  library at once is the user's to avoid: at worst a photo fails or lands twice, never one overwritten.
- **Merge checks the library's room before moving anything** into another filesystem: the photos still to move and a
  margin on top — the owner: *"I think a safety margin is needed. Configurable, too, default say 5% on top of by-dest
  size?"* — `merge.library_space_margin_percent`, 5 by default. The plan warns of it.
- **A plan that cannot be read** sends the user to plan again, never a traceback. **The editor's save** writes its
  records in the order each depends on the one before — a save cut short keeps a leading part, no answer standing on
  one left unsaved — and keeps each record it replaces as a `-NNN` copy, in one series with a re-plan's. Finalize
  passes over a torn plan so set aside when no execution ran it — no summary names its SHA-256 and every journal is a
  readable plan's — so the way out is one step; one an execution may have run still stops it.
- **A RAW the user culls takes its set-aside JPEG into the quarantine** on the next prep run, noted in the prep log
  with the RAW it went with, and recorded as the run's own change — a RAW moved out of the workspace as well as one
  deleted. A video is never a pair.

## 2026-11-16 — no photo leaves geotag without a position (BACKLOG 21)

The owner: *"I explicitly want* no *unlocated photos. this is the role of the folder fallback."* Ruled as recommended:

- **"Leave unlocated" is gone** — from the decision records, the editor and the by-hand reference; a record still
  holding an unknown field is refused, naming it.
- **Finalize refuses while a photo in photos by destination holds no position**, judged from what each photo holds,
  and merge refuses the same; a photo nothing places waits for a position for it or a fallback for its folder, and
  the editor offers the folder's fallback first.
- **What existed only for unlocated photos is removed**, the clearing of a device's 0,0 among it: a photo holding
  0,0 has no position, so it is placed like any other and the zeros are written over, the log keeping them. This
  supersedes the ruling of 2026-11-15 that cleared the 0,0 of a photo accepted as unlocated.
- **A position for one photo the tracks or the fallback place** can now be given, in the editor from a folded list
  of the destination's placed photos, or by hand as a `chosen_by_user` entry; it is kept while it holds.

## 2026-11-16 — names outside photos by destination, and a second's photos (BACKLOG 43, 45)

Ruled as recommended (*"43 - ok"*, *"45 - ok"*):

- **A JPEG set aside beside its RAW is renamed with it**, to the RAW's new name — a rename only, the one exception to
  geotag changing nothing outside photos by destination. Prep records the pair when it sets the JPEG aside, and
  accepts the JPEG's new name on a later run while its RAW bears it.
- **A video keeps its camera's clock in its name**, final for this tool: it has no destination, so no zone. Sorting
  videos into destinations and geotagging them is BACKLOG 53.
- **Photos of one second are named in the order they were taken** — sub-second time, then the suffix each held — and
  a pair sharing a stem is given one name across its extensions.
- **A filename format holding a zone field is refused**: prep and geotag would read it differently.
- **Names in the hour a clock repeats sort by local time**, as a name is local time; the true order is in the metadata.

## 2026-11-16 — an untimed photo, a photo that cannot be written, what "corrected" means (BACKLOG 22, 25, 46)

- **A photo with no recorded time** still stops geotag. Letting it through untimed, or giving it a time by a
  per-photo decision, were set aside; BACKLOG 22 now holds the idea the owner is considering for scans: a date
  given per destination, as a position is by the folder's fallback.
- **A photo the metadata tool will not write** keeps the tool's own reason beside its failure in the execution
  summary; failing again the same way under the same plan, it is named with the way out — moved back into photos by
  date, a move the workspace check lets pass, then prep and the plan again. Accepting it as it is, and writing a
  sidecar, were ruled out: a photo must not reach the library holding values other than the plan decided.
- **"Corrected" means geotag wrote the time.** A photo already holding its true time is not touched: no mark is
  written to it, since the mark would tell the library of a correction never made, and a re-run decides it from its
  own values the same way.

## 2026-11-16 — a clock changed mid-day, a wrong own position, a midnight mid-shoot, two bodies (BACKLOG 15, 16, 23, 39)

One offset per camera, destination and day fails four ways. Ruled *"rest is ok"*, with the owner on 15 (*"15 can only
be detected using GPS, the photos themselves are not enough. Correct?"* — yes) and on 39:

- **a clock changed during the day** is seen from the camera's GPS — its track matches, its fixes' times — ordered by
  each photo's true time, so a clock set back shows as well as one set forward; the day is proposed split at the
  change, each part anchored by its own photos, and a photo either part could have taken is asked its part.
- **a photo whose own position the day's offset contradicts** is offered the track's position as a review item; a
  photo's own position is replaced only on the user's answer, the old one logged.
- **a day with no anchor** is offered the anchored day next to it, asked once — at the drift check where tracks lie by
  it, accepted in the time decisions where none do (*"Both ok"*; built first asking twice).
- **two bodies in one camera group** — *"this needs a workspace setting, default being that it's just one camera. If the
  setting says multiple cameras, then do the recommended"*: `several_bodies_groups` names them; such a group's GPS
  offset is only ever proposed, never split, never read as wrong positions.

## 2026-11-15 — every question answerable in the editor, and by hand (BACKLOG 52)

The owner: *"the user should be able to answer all questions in the editor"* — and *"the editor is not the only
possibility to answer, I need to keep the option to manually give answers, so the snippet added for a new camera
needs to stay."* An audit of every question the tool asks found the gaps; ruled *"all as recommended in principle"*:

- **a same-day conflict** settles from the editor: its offset is written as the user's own choice.
- **a drift correction** can be typed, as seconds or a photo's true time, not only scrubbed.
- **a photo whose content changed after a write** (photos-25) is accepted in the editor, with its preview.
- **a decision record that does not parse** shows its error.
- **a new camera's class** is answered in the editor, which writes `device_groups` into the configuration under the
  lock, every other setting kept; the snippet to paste by hand stays.
- **a time changed by hand after geotag wrote it** is a question, no longer only a stop: restore geotag's, or keep the
  new one — *"“keep” means this is the true local time - ruled"*: read by the destination's zone, no camera offset ever
  applied to it, never evidence of the camera's clock. (Built first as the photo's own camera time, which would have
  corrected a true time twice; caught before use.)

## 2026-11-15 — a phone's clock and a fix's time checked, nothing assumed silently (BACKLOG 6, 20, 35)

Geotag trusted a phone's clock with nothing checking it, read no camera's GPS fix time, and read phone photos with no
offset tag and files naming no camera by the zone, unasked. Ruled *"otherwise all as recommended"*: a photo's true
time has four sources, strongest first — a track against its own position, its fix's GPS time, its offset tag, the
zone's guess.

- **phones anchored like cameras**, by the same settings: agreeing, nothing; several disagreeing, the anchored offset
  applies for that phone and day; one, a proposal. The user may keep the phone as it records itself.
- **a fix's GPS time** is clock evidence below a track: counted only where the fixes' times all differ and agree (a
  stale fix repeats its time); two or more apply themselves, one is a proposal.
- **untagged phone photos** read as the phone's tagged ones that day show, else settled by its GPS, else the drift
  check, else asked; **files naming no camera**, one question per destination, answered once.
- **a time a daylight-saving change skips or repeats** is answered in the time decisions, per photo, no longer a stop;
  an offset tag that is no offset is named and read as none.
- **every question answerable in the editor and by hand** (*"the user should be able to answer all questions in the
  editor"*; *"the editor is not the only possibility to answer"*) — the new ones are; the existing gaps are item 52.

## 2026-11-15 — every ruling checked against the corpus

The owner asked: *"all rulings I am making, are they transcribed in the corpus?"* An audit of every ruling since the
backlog work began found one ruled and never built — a (0,0) left in a photo accepted as unlocated is now cleared,
the clear logged (*"A-D ok"*; a kept (0,0) shows the photo off Africa in digiKam) — and a few stated only in the build
or without the owner's reason: an accepted proposal counts as the positions' own (*"keep it automatic"*), the track
window has no setting of its own (*"aren't you reusing a config value for a different purpose?"*), geotag's summary
only for an execution, the other time fields logged with what they held. Each is an item now. Track points outside
the window are pruned, but for those an executed plan used (*"as per recommended"*), as BACKLOG 13 ruled.

## 2026-11-15 — every run checks the workspace is as the last one left it (BACKLOG 50)

The owner: *"I wonder if before each run, as a rule, there should be a quick check to see if anything unexpected
happened. The only manual moves in a workspace should be the moves to by-dest."* The protection was a scatter of
particular checks, and prep took its folders as it found them; a photo put by hand where a removed one had been took
the removed one's history.

- **the record** — every execute, prep's, geotag's and merge's, records the state it leaves: each file's path, size,
  modification time, inode and fingerprint, in the media folders, quarantine and strays. Every phase command first
  compares the workspace with it, from file entries alone (*"a replaced file would also typically have a different
  inode"*).
- **what a person does passes** — a dump in the inbox; sorting into photos by destination; culling; a photo moved
  back; a time given in missing metadata, which prep now files on; a copy keeping size and time with new inodes. The
  ones that are not sorting are named in the run's log.
- **anything else stops**, named, until accepted by a code printed with the list — a hash of it, so a list changed
  since accepts nothing (*"hand accepting these is tedious"*); the acceptances are kept and sealed. The console offers
  the same as a button.
- **a run killed outright** — its own half-done work is recognised from its plan and journal and passes; a change it
  would not have left still stops.
- **prep's log** — a fingerprint counts as retaken only where the file is unchanged.
- **found on the way** (BACKLOG 51, ruled *"ok both"*): a prep plan executed again kept no journal of the earlier
  attempt — it is set aside under `-NNN` now; and a JPEG set aside beside a RAW that was given a time keeps its
  name, the two not pairable there.

## 2026-11-15 — the tracks geotag used, kept and sealed with the workspace (BACKLOG 13)

The owner: *"I will have always the gps data used during the process, in the form used during the decisioning, which
would make the workspace truly self-contained."* A sealed workspace named the track behind each position but kept
none of its points; once `gpx_root` changed, the evidence was gone. Ruled *"rest as recommended"*:

- **kept in the record** — `photos-00-ingest.db` holds a catalogue of every track file (path, rank, size, modification
  time, inode, SHA-256, first and last point) and the points of the window; archived at finalize and merge, sealed
  with the workspace. The scratch track memo is gone.
- **read where reached** — the window is what geotag's readers of tracks reach, each by its own setting (*"aren't you
  reusing a config value for a different purpose?"* — so no setting of its own: one smaller than a reader's reach would
  starve it unseen). Tracks of other times no longer restale a plan; a file unchanged in size, time and inode is not
  read again.
- **a track taken out** is named and no longer used — the one reason to take one out is someone else's trip — but its
  points stay, withdrawn, where an executed plan placed or timed photos by it.
- **tracks that cannot be checked stop geotag**, at plan and execute; finalize and merge need none.

Written at plan time, outside the op model, as the memo it replaces was: a file can skip its re-read only if its
points are already kept. Execute records which tracks it used.

## 2026-11-15 — the rest of the gap audit ruled (BACKLOG 2)

The walk of the code against the corpus left forty-one behaviours no item stated. Ruled *"all as recommended"*, four
of them on a second look:

- **a moved photo's position is asked again** (1) — an accepted "unlocated", or a typed position, may have been
  decided because of the destination: its fallback, its tracks (*"it may have been decided partially because of the
  destination"*). So like its zone and offset, nothing of the old destination goes with it; a renamed folder is a move.
- **a development subfolder in any case** (4) — the names mark development begun; matched with case, a `JPG` folder
  was not seen and its copies were geotagged as photos.
- **`geotag plan` stops on a prep log the handoff does not vouch for** (5) — it went on without the mapping that keeps
  a photo's original values across a new fingerprint, and could take geotag's own writes for originals.
- **geotag lowercases the extension in its rename** (34) — prep leaves photos by destination as found, so a `.JPG`
  put there by hand reached the library; geotag renames every photo anyway.
- **records are not taken for empty** — an unreadable journal, earlier pass, prep log or quarantine manifest stops the
  command, named; photos-25 and the photos-26 package keep their earlier copy under `-NNN`; a prune is recorded
  (photos-16); quarantine is counted by reason.
- **merge** stops without ImageMagick, and its plan and dry run exit 2 on blockers like the other phases; the exit
  statuses are stated.
- **the editor** checks a zone by the host's list, as geotag does; a drift cell's offsets are checked confirmed or not;
  `null` is no answer everywhere.
- **dropped** — three fields nothing read, and the four settings kept for BACKLOG 6, which adds what it needs.

The rest is stated as it is. One stated behaviour was wrong when tested: a new photo taking a removed photo's name
was given its log entry; fixed. Prep's exit statuses and the prep fields nothing reads are left for a ruling.

## 2026-11-15 — seven ways a wrong value reached the originals (BACKLOG 24, 26, 36, 37, 38, 42, 44)

Each was a value the tool could write into a photo while looking settled. Ruled *"42 a; 38 a; 24 a; 37 ok; 36 a;
44 a; 26 a"*:

- **a clock reset to its factory date** (42) — a guessed offset (the destination's zone, or the camera's recorded
  offset) that puts every photo of a cell farther than the largest clock error from every other device's photo of the
  destination — phones, cameras settled by their own GPS or by the user — takes no effect, accepted or not; only an
  offset written by hand resolves it. Tracks alone never set it off: under years of tracks, a trip with none of its
  own is far from all of them too. The editor takes the true time of one photo and writes the offset from it.
- **the camera's recorded offset** (36) — where a camera cell's photos all record one `OffsetTimeOriginal`, it is
  proposed ahead of the zone's, a guess like it, accepted or checked against the tracks; photos recording different
  offsets propose none and are listed.
- **a drift confirmation** (37) — it names the tracks it was made against, by fingerprint, and holds only while each is
  there unchanged; otherwise it is asked again, the answer kept as written.
- **a time from the modification field** (38) — a photo whose only time is `ModifyDate` is the editing computer's
  clock: solved like a file naming no camera, never given its camera's offset nor opening its days.
- **a position at (0, 0)** (24) — no position: placed like a photo without one, never an anchor; the write over it is
  logged with what it replaced.
- **a time changed by hand after geotag wrote it** (44) — geotag records every time it writes; a photo holding a time
  that is neither its original nor one geotag wrote stops the plan, named, never written back over.
- **the other time fields** (26) — `CreateDate` with its offset, `XMP:DateCreated` and the IPTC date and time, where
  the photo holds them, are written the corrected time too; none is added. `ModifyDate` stays (the edit time), and the
  sub-second fields stay: an offset is whole seconds, so the fraction holds. Prep reads these fields now
  (`FIELD_SET_VERSION` 3), so a workspace prepped before is prepped again.

## 2026-11-15 — tracks ranked by the device that recorded them (BACKLOG 29)

**The better device is believed first.** The owner records each trip on a phone and a standalone receiver, and the
phone is the more accurate: *"I want the device track to be used when phone track unavailable."* Until now no track
outranked another — where both covered a photo the one a second nearer in time placed it, and where they lay apart the
photo was not placed at all, as if two people had walked. Ruled *"all as recommended"*:

- **by folder** — `gpx_track_precedence` lists folders directly under `gpx_root`, best first; a track ranks as the
  folder it is filed in, one in none below all. A file's `creator` was rejected: whatever the app wrote, and the same
  for a companion's phone with the same app. A listed folder that is not there is warned of.
- **rank before method** — of the tracks that record the photo's time, by a point or between two, the best-ranked
  places it, even by a fill against a lower track's point at the second; a projection past an end counts only where no
  track records the time. Clock offsets are anchored the same way: a lower track only where no higher one recorded.
- **disagreement** — a lower track never stops a photo; tracks of one rank that disagree still do, which keeps the
  guard for a companion's trip filed outside the ranked folders. `RUL-disagreeing_tracks_place_nothing`, held at
  seed for this, is ruled.
- **a measure, not a question** — each position keeps how far each lower track put it, and photos-23 counts, per
  track, the photos it put farther off than tracks may differ: the worse device's error.
- **a dependency** — the ranking enters the tracks' fingerprint, so changing it restales what the tracks decided.

A workspace begun under 3.0.0 needs the setting added (`[]` ranks every track alike, as before).

## 2026-11-14 — v3.0.0

**The conversion is finished: geotag is in the corpus, the original specs are retired, and every rule has a test.**
The specification is now only the corpus (`spec/`): 521 rules and invariants, each stating one obligation, each with
its reason, and each named by a test that fails when it is broken — or, for the three invariants, verified through
the rules that uphold them, which `tools/spec-build` checks. The four original documents, the conversion ledgers and
the clause index are in the repository's history, as they stood at the release `v2.0.0`, and nowhere else. The phase documents' sections are
numbered 1…n, and code, tests and corpus cite items, never sections. Converting geotag, then reviewing it twice
against its own promise — *"geotagging all photos with minimum human input and ensuring that all decisions are
explicit and recorded"* — changed what it does:

- **the clock offset** — the offset a camera's own positions agree on is found whichever day a place was visited, a
  revisit matched to its own day and a tie between visits asked, one click to answer. An accepted proposal names the
  offset it accepted (`accepted_offset_seconds`) and is asked again when the proposal becomes another; the earlier
  answer stays as the user wrote it. An offset the camera's own positions gave is shared across the destinations of
  the same day, and two that disagree are shown against each other. A timezone-derived offset is asked about once, at
  the tracks, where it can be checked. A stay in one place fixes no time and goes through the drift check. A drift
  confirmation holds for the offset it confirmed.
- **the timezone** — the configured default is offered, never applied. A destination is said to be *in* a country,
  chosen once on the way down the tree, and a country of one timezone gives it; a destination has one timezone, and
  one that its photos' own recorded offsets speak against takes effect only on the user's word. `by-dest` is a tree of
  places, not of trips.
- **reading times** — a phone's time is read by the offset recorded with that very field; an offset written inside
  the time's value is read, and before one beside it; an offset that is not an offset is read as none, strictly; a
  time out of range stops with the photo named. The log's `time_written` step records what was replaced, where the
  time was read from, and by which rule.
- **the tracks** — each track file is one device's record: no photo is placed, and no clock anchored, from a point
  of one file taken with a point of another, between them or beyond them. Tracks that disagree about where a photo
  was place nothing and are named. A tracks folder that is configured and not there stops the plan. Every position
  written is marked `matched`, `interpolated` or `extrapolated`. Each threshold now has one purpose and its own
  setting; none is read for two.
- **execution and the record** — execute never writes over a photo edited since the plan, and finalize refuses a
  plan no longer current and a photo changed since execute. Every step of every log names the run that made it —
  merge's did not. A file naming no camera is solved on its own. A new ImageMagick changing a fingerprint keeps the
  photo's pinned own values.

**Safety, from asserting every rule.** Writing a test for each rule that had none, or was only passed through,
found the code short of five of them:

- **Every rewrite is on disk before it replaces the earlier file.** A rename can reach the disk before the bytes it
  names, so a power cut could leave a record — or a photo — empty. Asked whether to narrow the rule to a killed
  process or to sync: *"B. Sync - I don't care if slow, the script promises absolute safety."* The photo's metadata
  write no longer lets exiftool rename over the photo: exiftool writes the new file beside it, geotag syncs it and
  renames it into place.
- **A link among the photos stops geotag.** It checked the top level only; a photo replaced since prep by a link to
  the same file elsewhere was planned and written through, into a file outside the workspace.
- **A disturbed workspace stops prep before it scans**, and geotag before it runs prep for the user. Both used to
  fingerprint every file and write a plan first.
- **Geotag and merge read the configuration before checking the folders it names.** Run on their own, they looked
  for the built-in folder names and refused any workspace whose folders were renamed.
- **The editor reads the seal under the workspace's lock**, not before taking it.

A walk of every function against the corpus then found the code contradicting ruled rules in fourteen more places,
fixed here: a failed prep execute rolls back its database effects instead of committing the half that succeeded;
merge never moves, nor removes as already in the library, a photo written to after the plan, and an error placing
one photo blocks that photo alone where it used to end the run with no summary; the console judges a plan stale by
the workspace's own configuration, not the built-in one, and its editor tab refuses a sealed workspace and takes
the editor's lock; exiftool gets the two attempts the rule gives it; re-executing a plan no longer fails on the
snapshot its first execution took; the seal is checked before the workspace is walked. Code nothing reached is
removed.

The walk also found thirteen matters of safety that no rule covered. Each was ruled and built:

- **A fingerprint covers the whole file.** A multi-page image was fingerprinted by its first page, a video by the
  streams ffmpeg picks by default: two different files could be one to prep, which set one aside as the other's
  duplicate, and to merge, which removed a workspace's copy because the library held "it". Every frame and every
  stream are covered now, the method's version is recorded, and geotag and merge refuse a handoff of another method.
  Single-frame photos keep their fingerprints; every file is fingerprinted again once.
- **The same picture is not the same file.** Merge took a library file with the photo's pixels for the photo, and
  removed the workspace's copy — the one carrying the time and position geotag had written. Only a library file that
  is the photo byte for byte is the photo; the same pixels in other bytes block, both files named, neither removed.
  Asked whether to replace the library's copy where it only lacks geotag's work: *"I changed my mind - if library
  copy is same pixels, stop and let user sort."*
- **A photo prep could not fingerprint stops geotag and merge.** Geotag wrote to it without keeping its own values,
  and merge placed it with no identity.
- **A track is one `<trk>`, and a break is never bridged.** A file holding two devices' tracks was read as one line
  zig-zagging between them, and a recording break was interpolated across.
- **A time a daylight-saving change skips or repeats is never guessed.** 02:30 on a spring-forward night was
  silently written back an hour later.
- **Tracks none of which can be read stop geotag**, where they used to count as no tracks at all.
- **Geotag runs prep itself only where prep's plan touches no media file**; otherwise it stops and leaves the plan.
- **The user's own `_original` backup is a stray**, never quarantined as a write's debris; **a hidden folder holding
  files stops prep**, and any hidden entry among the photos stops merge, where both used to be passed over and left
  in the sealed workspace.
- **A library lies outside every workspace**, not only the one merge runs in; **an earlier merge's place counts only
  inside the library now configured**; **pruning the quarantine by age takes a day or more**; **the editor saves
  only over the records it loaded.**

What the walk found beyond these — records, limits and smaller decisions the corpus does not yet state — is listed
in BACKLOG 2.

Two rules were narrowed to what is true rather than built out: a lock is taken over once the system reports no
running process holds it, never on its owner record, and guards the runs of one machine; and only the snapshot uses
a feature of one particular filesystem, the rule now naming what cartographer does require of one — locks, an atomic
rename, a move that refuses a taken name, syncing to disk.

**Major: a workspace begun under v2.0.0 cannot be continued without edits.** Its configuration lacks the settings
that replaced the shared thresholds (`gpx_extrapolation_*`, `gpx_tracks_agree_max_distance_meters`, `gpx_anchor_*`,
`drift_check_track_window_seconds`, `clock_offset_same_day_max_difference_seconds`) and is refused until they are
added; `photo_anchor_interpolation_max_gap_seconds` and `photo_anchor_extrapolation_max_seconds` are gone. Two
decision fields are removed — `accept_proposed_timezone`, `manual_real_utc` — and an `accept_proposal` without
`accepted_offset_seconds` is a blocker, so earlier answers are asked again. The plan and the journal carry new fields
(`placement`, `left_unlocated`, `media_after`). Replace a deployed `photos-config-defaults.json` with this release's.
The library itself needs nothing.

**The user guides are redone against this version** — the README, the quick start, concepts, the editor guide and
the decision-file reference: how a timezone and a clock offset are settled, what applies itself and what is asked,
what stops a run and what to do about it, and what a 2.0.0 workspace needs. Redoing them found the editor telling the
user wrong things, fixed with them: a refused load showed an empty editor instead of its reason; the console
reloaded the Edit tab over unsaved edits; a time at a daylight-saving change was explained nowhere; a zone the
photos contradict offered a button that resolved nothing; and a country written as anything but text ended the plan
in an error rather than a blocker.

**Not yet caught up:** the walkthrough and its screenshots show v2.0.0; it is marked obsolete until it is retaken
(BACKLOG 49).

## 2026-11-13 — v2.0.0

**The specification becomes a checked corpus, and every rule in it is now met by the code.** The four specs are
converted, one section at a time, into one Sphinx project of sphinx-needs items (`spec/`): what cartographer
guarantees (`intent/`), why (`rationale/`), how this build does it (`build/`), and the tests as items of their own.
`tools/spec-build` fails on any broken link, any rule without a rationale, and any required rule no test verifies;
`tools/spec-ledger` checks that every sentence of a converted spec is accounted for, word for word. The shared
contract, prep and merge are converted and ruled; geotag is under way. Checking each section against the code found
defects, fixed in the same pass:

- **prep** — a file in the dump that is a GPS track (`.gpx`, `.kml`, `.kmz`, `.igc`, …) stops prep instead of being
  sorted as a stray, and a `gpx_root` inside the workspace is refused. A file named outside the filename format and
  sitting outside the inbox stops prep, named; the format is fixed once a workspace's files carry it. A file's recorded
  time is taken from the first field holding a valid time, EXIF before XMP in a stated order. A move the user made is
  recognised even when the file's database row is stale. A fingerprint that failed is never reused. A plan goes stale
  when a file appears. A hidden file at the workspace's top level is now left alone.
- **geotag** — a time geotag corrected is recognised on a re-run and never corrected twice, and a camera's offset for a
  day is kept for photos arriving later. A burst's `-001` no longer flips to `-002` and back on every run. Every photo's
  own values are pinned before geotag first writes to it, so any decision can be withdrawn. A decision file that does
  not parse stops geotag, kept as written, instead of being regenerated over. A track is parsed only when its bytes are
  new. A photo in photos by destination with no recorded time stops geotag before it plans anything.
- **finalize and the record** — the archival package is the control directory, archived with its manifest. Each log
  is checked to carry the one before it unchanged, records every move and rename with where it came from, every
  position write with what it replaced, and the exact decision behind each step. Finalize records each photo's size and
  modification time, and merge refuses a photo changed since.
- **merge** — the workspace is snapshotted, and the library beside it where it can be, never the library alone. A
  library inside the workspace, or holding it, is refused. Merge stops on a prep log the handoff does not vouch for. A
  library file whose name differs only in case is settled by its content, so a case-insensitive library never gets a
  second copy. A re-plan or a resumed execute goes by what the library holds, not by the journal, so a photo moved just
  before a crash is never stranded or wrongly counted. A copy across filesystems is checked byte for byte against the
  photo — the content fingerprint cannot see damage to the metadata geotag wrote — and the library folder is flushed
  to disk before the workspace's copy is removed. A blocked photo's summary entry says why it stayed.
- **every phase** — the workspace lock is taken before anything is read, and only prep creates the control directory;
  the decision editor's save takes the lock and the editor refuses a sealed workspace. The configuration is read
  through one loader: a missing setting, a setting cartographer does not know, a NaN, a blank path or a misspelt
  device class stops the run, named. A workspace must lie on one filesystem. A plan is carried out only by the code
  that made it. Under another ImageMagick version a fingerprint is taken again and compared, never assumed changed.

**Major: a workspace begun under v1.5.x cannot be continued.** Its configuration still carries settings this version
removes (`merge.placement_policy`, `merge.collision_policy`, `manual_segment_template_count`) and is refused; its
database is of an older schema and is not migrated; its handoff's metadata fields are of an older version; and its
saved plans record no code fingerprint. Finish an open workspace with v1.5.2 — merge it into the library — or start
it again under v2.0.0. Replace a deployed `photos-config-defaults.json` with this release's too: one from v1.5.x
would seed a new workspace with the removed settings. The library itself needs nothing: merge reads it as before.

## 2026-11-10 — §0–§10 of the shared contract ruled; every rule justified

Asked whether to convert every spec first and rule at the end, or rule now: *"What do you think is best: convert
everything and then rule? or rule now and then convert the rest?"* — rule the shared contract's §0–§10 now, then each
phase spec right after converting it, `philosophy.md` last and BACKLOG item 7 at the very end: *"ok"*. Each topic was
checked against the code first; most turned up a defect.

- **§0, the pipeline** — `DEF-workspace` said merge empties the workspace, `DEF-merge` that merge always seals. The
  rewording carried rules into definitions: *"yes but isn't 2 again compound ("and then")?"* Both definitions now only
  define, the rules living in their own items: *"yes"*.
- **§1, the lock** — the decision editor saved without the workspace lock, so a geotag run could overwrite a save; its
  save now takes the lock, its display stays unlocked: *"1 b"*. Geotag and merge left a `.photos-ingest/` behind in any
  folder they were run in; only prep now creates it, and geotag locks before it reads: *"2 ok but is it compound? / 3
  ok"*, then *"ok and split off “geotag and merge stop where there is no control directory” as its own build item"*.
- **§2, the snapshot** — merge snapshotted only the library, so rolling a merge back lost the photos it had moved out of
  the workspace: *"the fix: in principle OK but what happens if the library is not snapshottable and the workspace
  is?"* Merge now snapshots the workspace, the library beside it where it can, and never the library alone: *"agree"*.
- **Every rule a rationale.** *"this reminds me - Ideally every rule should have a rationale"*. `tools/spec-build` now
  fails on a rule or invariant justified by no rationale, directly or through the item it refines or upholds, the gaps
  of the day on a list that only shrinks: *"yes"*, *"ok"*.
- **§3, the configuration** — geotag and merge classed extensions by the built-in lists, not the workspace's; one
  loader now serves every phase. A setting missing from the file silently took the program's default; now it stops the
  run, named: *"2 a; 1, 3, 4 ok;"*, *"yes"*. An unknown setting — a class of the user's own, a misspelt key — was
  ignored; it now stops the run too: *"1 fix workspace/.photos-ingest/photos-00-config.json please / rest is ok"*. *"is
  the config block in the code also up to date?"* — the dead `manual_segment_template_count` went: *"yes. then do 4a"*.
- **§4, the control records** — the quarantine's manifests stay beside the duplicates they explain; the control
  directory's list gained the locks, archives, kept decisions and backups: *"1 a; 2 ok; 3 backlog now."* (a file of no
  media class outside the inbox, BACKLOG item 9). The handoff's old byte-hash check went: *"2 - ignore how the tool
  behaved before, this is about now, and there are no workspaces dating from that period. / 6 - yes they will need
  tests / 7 - one rule = one obligation, add to item 7 / rest ok"*. A hidden file at the top level — a `.directory`, a
  `.DS_Store` — stopped every phase; it is now left alone, and one shared check names every misplaced top-level entry:
  *"1 a; 2 agree; 3 ok"*.
- **§5, camera groups** — geotag recorded the camera-group key version and the metadata field-set version but never
  compared them; a handoff or plan of another version now stops it: *"yes. 1 with FIELD_SET_VERSION."* Files with no
  camera identity sharing one group went to the backlog (item 10).
- **§6, the filename format** — geotag renamed a burst's `-001` to `-002` and back on every run; a name already carrying
  its timestamp now keeps its suffix. Names outside the format had been taken as ordinary dumps: *"2 disagree; files
  named outside the format and which sit outside the dump must abort processing, they should not be silently ignored.
  the only place where non-conforming filenames are allowed is in the dump folder"*. A misnamed file outside the inbox
  now stops prep, named; a redundant JPG gets its timestamp name. On a changed format: *"3 actually IMO it should
  trigger renaming all existing sorted files to new pattern. We should discuss this, maybe there are other options"* —
  merge never renames the library, so renaming would buy consistency only for a workspace's short life; the format is
  fixed once files are named in it: *"2 d - the migration is OK, name format does not change / 3 B / 2 a and b are
  OK"*, then *"all"*.
- **§7, the tracks** — a test now shows prep never reads them: *"yes"*. **§8, the dependency cascade** — a RAW's
  fingerprint is now tested against geotag's writes, and the build items cite items by link, not by the old contract's
  section numbers: *"yes"*.
- **§9, the loop** — a photo's metadata edited after finalize reached the library unseen; finalize now records each
  photo's size and modification time, and merge refuses one that differs: *"3a, rest ok"*.
- **§10, change only what needs changing** — geotag parsed every track on every run; it now parses only bytes it has
  not parsed before, keeping the rest in a scratch memo: *"1 a. Literally no difference if tracks not changed and much
  faster / rest ok"*. Merge's plan now says how many library fingerprints it reused.
- **The rationales still missing** for rules ruled before this round — the stale lock, the suffix, the tracks, the
  decisions, the log and the package — were drafted in one pass: *"ok all"*. No rule or invariant of the shared contract
  is without one; for the phase specs, every converted rule gets its rationale in the same pass: *"go with the first"*.

## 2026-11-09 — §13–§15's remaining seed items ruled; one obligation per item

The library's place and mark, its lock, the checked values and the moment of each change, put in seven topics, each
checked against the code first, then — at the owner's word — the whole corpus restructured so that every item states one
obligation.

- **The library's place and its mark**: *"ok"*. **The library's lock** — a merge refused by a locked library is now
  checked to leave the library unchanged: *"agree"*.
- **Every value the user writes is checked** — a decision artifact that did not parse was taken as absent, geotag
  regenerating fresh proposals over it, the user's decisions surviving only in a `-NNN` backup; it now stops geotag,
  kept as written: *"ruled"*.
- **The specific checks** — a yes-or-no decision read with `bool()` took the string `"false"` as yes; a broken decision
  crashed geotag; half a position was ignored; the configuration took NaN, Infinity, a blank path and a misspelt
  device class. Each is now a located blocker: *"ok all"*.
- **Every name checked free as it is written** — the old spec allowed an alternative name a plan had recorded; no plan
  records one, so a taken name only blocks: *"ruled"*.
- **Atomic operations, and the workspace on one filesystem** — what an interruption leaves when a move is a link then
  an unlink: *"1 - ok"*. The build item claimed a cross-filesystem copy was always fingerprinted, which only merge does;
  prep crossed filesystems only into a volume mounted inside the workspace: *"2 - a workspace must never span multiple
  volumes and this should be checked at each script invocation - this is much better and closer to my intentions"*.
  Every phase now stops on a workspace with a folder on another device, and only merge may copy across filesystems.
- **One obligation per item.** The new rule was drafted with four SHALLs: *"RUL-workspace_one_filesystem - this includes
  subsidiary SHALL - I thought our convention is that no such subsidiary stuff would exist, so things are easy to check
  and reference?"* Split, it was ruled: *"yes, ruled; also take the opportunity to ensure that no multiple subsidiary
  SHALLs exist elsewhere in the corpus"*. 134 items stated more than one SHALL; each was split where the second was an
  obligation of its own — about 45 intent and 40 build items — or reworded into one sentence where it restated the first.
  `tools/spec-build` now refuses an item with more than one SHALL, and an option continued onto a second line, which
  sphinx-needs had been dropping silently. Whether the pieces of a ruled item needed ruling again: *"q1 - no, if the
  breakups are mechanical, I'm fine with my previous rulings."* The ledger still named the original items:
  *"shouldn't thins be fixed?"* — 87 sentences now name the item their content went to.
- **A failed operation** — the build item counted geotag's fingerprint hold-back, which changes the file, as a failure,
  and named no failed rename: *"1 ok"*. The rule's proposed wording carried three obligations under one SHALL: *"2 the
  proposed looks like multiple hidden SHALLs - take a look?"* Split into the file left as it was, the failure recorded,
  and never recorded as done, the two-step move its exception: *"1 ok"*. The same can hide in the items reworded into
  one SHALL; reading them all for it waits for the end of the conversion (BACKLOG item 7): *"maybe we can do this at
  the very end after the full conversion to sphinx-needs? I am worried that we are piling too much work in one strand
  and doing it now might break other links, too."*

## 2026-11-03 — §13.4–§13.7's seed items: the database, merge and the seal

The 36 items proposed for the database, merge and the seal were put in 14 topics, one per message, each checked
against the code first. Of the proposal's five findings: `init-library` writing the config in a sealed workspace,
*"1 yes"*; the manual-position ledger, *"2 look into whether it can go"*; the dropped promise to update a package
already copied away, *"3 keep it dropped"*; the database's table list and merge listing the library's top folder,
*"4 ok"*, *"5 ok"* — *"and let's go one by one through the 24"* (they were 36).

- **The manual-position ledger went.** Every plan decides from the original values, so a withdrawn pin is undone by
  the ordinary path; the ledger's revert was always overwritten in the same run. A fix for a pinned photo with no
  resolved time was written and dropped: a plan with such a photo never executes. The log now records a cleared
  position, and what each position write replaced, from the plan. Asked which item 2 was meant: *"what do you mean if
  item 2 goes ahead - which item 2?"* — then *"1 ok, and 2 (topic 1) looks good"*.
- **One database, in the workspace**: ruled with that. **The database is part of the record**: *"yes"*. **Each phase
  writes only its own part**: *"ruled"*. **Each phase's image of the database**: *"ruled"*. **Merge never alters the
  library**: *"ruled"*.
- **Merge reads the library only where it places a photo, and each file once** — merge's planning wrote its library
  cache while "planning changes nothing": *"well, maybe Planning changes nothing should be rephrased - planning changes
  nothing except fingerprint caches?"*; a cached fingerprint ignored the ImageMagick version: *"And cache miss - yes,
  fix it"*. Asked again about the four items: *"sorry, I also meant the four are ruled. I only said what i wanted
  different"*. Told that items not objected to would count as ruled: *"From now on, items you don't object to count as
  ruled - no. I still want to rule explicitly"*.
- **A taken place is settled by content** — merge decodes the library file again before deleting the workspace's copy
  of a photo already there, against the read-once rule: *"Keep the second read, this is too sensitive (irreversible) to
  rely on cache"*; *"and topic 7 is ruled"*.
- **Merge moves, and resumes**, with the build item rewritten for the same-filesystem rename: *"yes"*.
- **Merge records where every photo landed** — merge refused to re-plan after a partial run, and its advice was to
  delete its summary, losing the moved photos from the log: *"The question is what happens if for any reason I need to
  replan"*. A re-plan now carries forward what earlier runs moved, each place fingerprinted again: *"Go, and the two
  are ruled, too"*.
- **Merge remakes the package** — *"so that package no longer covers the whole journey" ?*; then: *"\"so that package\"
  can be also read as \"so the package\". \"that\" is unclear and confuses the reader. needs to be clarified, maybe
  \"so the existing package\", or \"so the previous package\""*. "The existing package" it is. The merge spec still
  promised to add merge's records to a package already copied to storage: *"both ruled; that line to be dropped;"*.
- **The seal**: *"yes"*.
- **A sealed workspace is never processed again** — every refusing command still writes its owner record into the
  workspace lock, which it holds while checking the seal; worded as the one thing it changes: *"ruled including your
  recommendation"*.
- **Pruning the quarantine is still allowed** — prune deletes each quarantine folder's manifest too, and the rationale
  said it touched no record; of keeping the code and saying that the manifest's content lives on in the transformation
  log (A), or keeping the manifests (B): *"both ruled and A"*.
- **A new dump in a sealed workspace is pointed out and left** — a dump copied in as a folder went unnoticed, the
  editor never looked, and prep disagreed with geotag and merge on hidden files; one check for all: *"go and rule"*.

## 2026-11-02 — §13's seed items, one by one: the log made to keep what it claims

The owner: *"let's discuss the seed items in turn"*. Each item was checked against the code before it was put; where the
code fell short, the fix was proposed with it.

- **Finalize only reads and records** — it writes only its own four files: *"yes"*.
- **The package describes itself** — the manifest named the workspace by its folder alone, and the old workspace's
  folder was called `workspace`; proposed the id of the prep run that created it, from the guard, the name kept
  beside it: *"ok"*.
- **A photo's entry grows one phase at a time** — finalize built geotag's steps from the latest plan only, matched by
  path: a photo positioned and renamed in an earlier pass lost those steps. Proposed rebuilding them from every
  executed pass, matched by fingerprint: *"yes"*.
- **The log is keyed by fingerprint and carries the chain of names** — only the extension fix recorded where a photo
  came from; proposed a `from` on every move and rename, so the first step holds the path in the dump: *"yes"*.
- **A step names its decision** — the offset pointer missed per-day cells and drift confirmations, and a manual
  position named none; proposed all three: *"yes"*.
- **A manual position's reversal is logged** — a withdrawal and a new position in the same pass logged only the
  revert; proposed both, the revert first: *"yes."*
- **The log reads as it stands** — offsets were bare seconds; of `-01:55:00` and *camera clock 1 h 55 min ahead of
  UTC*: *"second"*.
- **History is kept across runs** — an earlier pass's pointer led to a record since edited; proposed the record's hash:
  *"ok"*. Testing it showed the hash alone cannot find a version edited in place, as a decision saved from the editor
  is; proposed that each execution keep the records it ran against, in `executed/<plan id>/`: *"do it"*.
- **A history too thin is never shown as whole** — prep marked it, finalize never checked; proposed marking partial a
  photo carrying geotag's mark that no pass here first corrected, and naming any pass whose plan is gone, neither
  stopping finalize: *"do it"*.
- **The log's keying and retention rationale, and its format**: *"yes"*.
- **The transformation log, the whole record at every phase, why each phase keeps its own** — the rationale claimed
  each record *"evident if tampered with by what came after"*, with nothing checking it. Offered keeping the claim,
  weakening it, or checking that each copy carries the earlier log unchanged: *"1 build"*. That `BLD-phase_logs` omit
  the kept plans, journals and executed records: *"2 ok"*. Building the check found finalize and merge each starting
  from an empty record when the earlier log could not be read, and geotag's note able to overwrite one of prep's; both
  fixed. The check then forbade a later phase changing `final_path`, which only prep wrote and later phases left stale:
  *"so then prep_path makes sense? and then geotag_final_path and maybe library_path?"* — proposed `geotag_path`
  beside the other two. *"then I rule all 5 (including the library_path/geotag_path/prep_path). And you van build"*.

## 2026-11-01 — a fixed time is a suffix on the device's own value

`time_only` replaced the field's whole value, so a phone's own `GPSProcessingMethod` — `fused`, `GPS` — was lost when
geotag fixed its time. The owner: *"why not add a suffix like "_to" maybe to the original content? Maybe make this a rule
and instead of time_only we use _to everywhere, as an addon (suffix)?"* Asked whether positions should carry it too:
*"not sure we need the suffix because if the GPS was set, the time must have also been fixed. This also maintains
compatibility with what I have in my library. So the suffix would mean time fixed and gps kept or not yet set."* Asked
whether a field length limit restricts the tag: none in practice — EXIF bounds the value only by the segment holding
it, and a JPEG's whole EXIF block must fit in 64 KB; values to 1,000 characters round-tripped through exiftool in a
JPEG and an ARW, and exiv2 read `fused+carto-time` back from both. Of the suffixes offered: *"+carto-time is ok"*. The
bare position markers stay as they were; the suffix is appended once to whatever the field holds.

## 2026-11-01 — the package is the control folder, archived; the log's key named for what it holds

Proposed §13.1–§13.3a as intent §12 continued. The contract called the package "a single, portable bundle"; finalize
wrote only a manifest listing files left in place. The owner: *"finalize should archive the entire control folder and its
manifest and add it to the control folder."* Finalize now lists every control-directory file but the transient ones —
locks, temporary files, SQLite's rollback journals, the plan memo, which the contract keeps out as scratch, and earlier
archives — and archives them with the manifest into `photos-26-archive.tar.gz`; merge's re-seal, re-making the same
package, does the same into `photos-35-archive.tar.gz`. The drift record, missing from the manifest: *"yes"*; the
journals, needed to rebuild the history but not in the package: *"yes"* — both are now among the archived files. The
log's key field `content_sha256`, which holds the decoded-content fingerprint and not a SHA-256: *"fix please"* — prep
now writes `content_fingerprint`, as geotag already did; logs written before keep the old name.

## 2026-11-01 — finalize copies prep's log; what it reads is not specified

Answered: the intent states the result, not the sources, except that an earlier record is copied forward rather than
derived again — one account per phase, which a history rebuilt from the journals could contradict. The journals stay,
for resuming and auditing, and go into the archival package. The owner: *"agree"*.

## 2026-11-01 — the shared contract §13.0–§13.0a, the per-phase record: two points ruled

Proposed as intent §12, its rationale and build. Ownership stated by number band, the contract's per-phase file lists
being incomplete (prep's and merge's plans, merge's re-sealed manifest missing): *"ok"*. "Whole at the end of every
phase", tested only from geotag's side: *"please"* — a prep-only workspace's record now has a test of its own. On the
contract's finalize reading prep's journals as well as its log, which the code does not: *"only if there's a need - the
code seems to not need to read the journals, but I am not sure i can exclude them. Do we actually need to specify what
finalize uses? If yes, why?"*

## 2026-11-01 — the shared contract §12, authored decisions: ruled

Proposed as intent §11, its rationale and build; with the original-values ledger the code keeps the batch's last two
rules — a wrong decision fixed in the record, a withdrawn one undone. The owner: *"all ruled"*.

## 2026-11-01 — every photo's own values kept, so a decision can always be revised

Converting the shared contract §12 found the marker rule had made a clock offset a one-way door: once executed, a
photo's time counted as correct and geotag never revisited it, so a corrected offset reached nothing, and a bucket of
corrected photos copied its old record forward, its effective offset left beside a decision that no longer said it.
Proposed: pin each photo's own camera time before geotag first writes it. The owner: *"yes, but in the same vein, maybe
also store the pre-GPS and pre-GPSProcessingMethod so we have the complete original values just in case?"* — the
original-values ledger pins the capture time and its tag, the offset tag, the position and `GPSProcessingMethod`, once,
before the first write; later plans decide from them and write only what differs. Geotag's mark now governs only a
photo with nothing pinned. Asked whether geotag should refuse to plan while a record contradicts its decision: *"how do
you suggest this is solved? The solution should fix the root cause and, if not possible, at least fix it well, not just
refuse to run."* The root cause was a derived value copied forward; it is now derived from the decision on every run.
The two §12 rules with no test of their own — prep takes no decision, every change's cause can be found: *"yes, they
should if feasible"* — both have one.

## 2026-11-01 — decisions kept, and files changed only where they differ, in every phase

Shown the re-run rule of intent §9 whole, which the new §10 rules overlapped twice, the owner: *"why not just mandate "A
decision the user made SHALL be kept while its target is unchanged" covering everything? and Written only where it
differs could also be made globally applicable?"* Both are §10 rules for every phase and run; the re-run rule keeps only
what is geotag's own — recognising what an earlier run wrote.

## 2026-11-01 — the shared contract §11, idempotency: three points ruled

Proposed as intent §10, its rationale and build. A no-op run giving "the same plan", where each new plan carries a fresh
id: written as the same operations, fingerprints and names — *"yes"*. Why settled work is not redone "to be safe":
*"can't remember where "to be safe" comes from but I agree with gains nothing and risks a failed write, and might cost
hours."* The invariant verified only through its four rules: *"ok"*. Whether the reuse rule should repeat that a
decision is kept while its target is unchanged, which the re-run rule of intent §9 also says, waits on reading that
rule whole.

## 2026-11-01 — geotag always writes the corrected time and name; the phone check to the backlog

Three switches in the default configuration — `write_corrected_metadata_times`, `write_corrected_offset_tags` and
`write_corrected_filename_times` — let geotag skip writing the corrected time, its offset tag, or the timestamp name. No
spec named them; they came with the repository's 2026-06-08 restructure. With the time switched off geotag still wrote
its position markers, so a re-run would have taken an uncorrected time for a corrected one. The owner, recalling them: *"I
think I remember, it should be a per camera setting and I think that it should be set for real phones - they take their
time from the network and therefore the time is trustworthy."* That trust is the device classification: a phone's time
is resolved from its own offset tag, or the destination's timezone, with no offset and no question; the switches were
global and decided only what was written. On removing them: *"YES"*. Four phone settings nothing reads —
`phone_gpx_agreement_tolerance_seconds`, `phone_gpx_conflict_threshold_seconds`, `phone_gpx_max_distance_meters`,
`dst_conflict_tolerance_seconds` — suggest a check of a phone's time against the tracks: *"I want it, it needs to go to
backlog."* It is item 6; the settings stay for it. An existing workspace's configuration keeps the three switch keys,
now ignored.

## 2026-11-01 — a camera's offset for a day is kept for later photos

Once every photo of a camera on a day was corrected, its offset question went away, and photos of that camera and day
arriving later were asked it again. The owner: *"earlier answer kept, because if the same camera same day then its offset
is obviously the same."* The bucket keeps its resolved decision and its drift confirmation through runs where it has
nothing to correct; an offset found from the camera's own GPS stays when later photos bring no anchor; a bucket's days
are counted over all the camera's photos there, so its key holds.

## 2026-11-01 — geotag's marker: a corrected time is never corrected twice

The contract said geotag recognises its own GPS "via the `GPSProcessingMethod` marker"; the code did not read the
marker at all. Once prep had read a file again, any position counted as the device's own, and the camera's offset was
applied to a time geotag had already corrected. An offset re-derived from the camera's own GPS came out the same, but
a manual or validated offset moved the photo a second time: a test now shows the old code renaming a photo from 14:30
to 14:40 on a re-run. The owner: *"If a photo is reprocessed, its GPSProcessingMethod should be interpreted as "no GPS".
In other words, GPSProcessingMethod should cause the script to ignore its position until its position is (re)calculated,
at which time its position should be overwritten with the recalculated position. In addition, GPSProcessingMethod being
there should mean that the photo has the right datetime already (so (re)processing should not update it). And if it
does not have GPSProcessingMethod but has GPS, then it's datetime is anyway used as is AFAICR. This should also, I
think, cover new photos - if they have GPS and no GPSProcessingMethod, it's OK, if they don't have GPS then their
datetime must be fixed."* Phones write the field themselves; asked which values count: *"only geotag’s own values"*. A
camera with its own GPS has its time corrected from that GPS, which "used as is" did not cover; asked whether to keep
correcting it: *"yes"*. Such a photo, and one accepted as unlocated, had its time corrected with nothing written to say
so; offered a new marker value or a record kept in the workspace: *"New marker value please. And I think it can go in
GPSProcessingMethod, too"* — it is `time_only`. A photo geotag once placed and now places nowhere has geotag's old
position cleared, so it is never read back as its own. A write the file already holds is no longer planned, so a re-run
with nothing changed writes nothing.

The §10 items had all been marked ruled; only those ruled on keep it — the gates, development, the automatic re-prep
and the re-run recognition — as the earlier batches did.

## 2026-11-01 — the shared contract §10, the operator loop: five points ruled

Proposed as intent §9, its rationale and build. The empty inbox as a fifth gate on geotag, which the code applied and
the contract did not list: *"yes"*. Development barred from photos by destination at every point up to and including
merge, where the contract said only "before geotag is settled": *"Yes. The script does not admit someone processing
image files."* — his reason joins the rationale. Geotag's plan running prep itself when the only unrecorded change is a
sort: *"yes, the idea is that if plan knows that after it there should be a re-prep, then why bother the user."* The
four loop rules exercised only in passing — re-runnable until merge, a re-run does what changed, more dumps until
merge, merge ends the workspace: *"yes they should get 4 tests"*. The decision editor, which had no sealed check and
could still change a merged workspace's decisions: *"it should."* — it now refuses to open a sealed workspace, and a
save reaching it through the console writes nothing. How a re-run recognises what geotag already wrote stays open.

## 2026-11-01 — two more track formats

`.fit` is also the extension of FITS astronomy images, which would then block prep: *"I don't use FITS"*. Asked whether
zipped KML and IGC flight logs should block like the other track formats: *"add kmz and .igc"* — they do.

## 2026-11-01 — a prep plan goes stale when a file appears; every track format blocks

Before this, a file added between prep's plan and its execute went unnoticed: execute checked only the files the plan
had found, the newcomer stayed in the dump, and only geotag's plan and merge refused afterwards. Asked whether only the
dump should count or every place prep scans: *"every place prep scans"* — the plan now records everything its scan
found, and execute refuses a plan when a file has appeared since, or when the scan would now block. Asked whether
geotag's execute and finalize, which do not check the dump, should refuse too: *"leave them as they are"*. Asked whether
track formats other than GPX should block like it: *"forgot about these - yes, and add nmea, too."* — `.kml`, `.fit`,
`.tcx` and `.nmea` now block prep wherever it scans; geotag still reads only GPX. A new plan reuses the refused plan's
fingerprints; metadata is read a folder at a time, so a known file that shares a folder with a new one is read again.

## 2026-11-01 — the shared contract §8–§9, the tracks and the dependency cascade: four points ruled

Proposed as intent §7 and §8, their rationale and build. The tracks' fingerprint recorded as a dependency always and in
all four geotag records, where the contract said "when GPX is used" and named three: *"agree"*. "No record is used once
what it came from has changed" stated for every phase, where the contract said "both phases": *"agree"*. A `gpx_root`
configured inside the managed folders, which prep skipped and nothing refused: *"should refuse"* — configuration
validation now refuses it in every phase, and the skip is gone. A track file found in the dump, which prep moved to the
strays like any non-media file: *"tracks in the dump: this is a serious problem because it opens the possibility that
tracks are bulk deleted by the user. tracks in the dump should always cause the script to refuse to run."* — a track
file anywhere prep inventories now blocks the plan and is left where it is. With it, on new files in the dump: *"Also, I
don't remember if this is the case but new files in the dump showing up should stale it and they should be incorporated
by a new prep (avoiding metadata re-read for matching files)"*. On the stale comment in prep's skip, which gave the
default track location as `.photos-ingest/gpx/`: *"fix it"* — it went with the skip; the same claim in `AGENTS.md` is
corrected.

## 2026-11-01 — the shared contract §6–§7, camera groups and the filename format: three points ruled

Proposed as intent §5 and §6, their rationale and build. The old key name `geotag_filename_timestamp_format`, which no
code reads, sent to history rather than kept as an alias rule: *"yes"*. Which free name each phase takes — prep and
geotag the first free, merge the one above the highest used — tested for merge's half only: *"yes"*, prep's and
geotag's half get their own test — each now fills a gap below a higher suffix. The §1 two-phase passage, marked history
in the sample but never written here, now beside the old key name: *"ok"*.

## 2026-11-01 — what the shared contract recorded of its own past

Two passages of the shared contract are history, not specification, and leave it for here as they were written. From §1:
*"Most of this contract was written for the two-phase (prep + geotag) pipeline and continues to govern it; where a fact
applies only to merge, that is called out explicitly (e.g. Sections 5, 10, 13, the library facts in Section 15)."* From
§7.1: *"The geotag specification historically referred to this key as `geotag_filename_timestamp_format`. It is the
**same** key as `filename_timestamp_format` defined here; the phase-neutral name is authoritative because the key is
shared, and any remaining phase-specific name is an alias for it."* No code reads the old name.

## 2026-11-01 — the shared contract §5, the control directory: four points ruled

Proposed as intent §4, its rationale and build. The numbering block disagreed with the listing and the code (geotag
"21–25; 25 = complete log", where both say 26; merge's 30 missing; three files the code writes not listed): *"fix
numbering block to match code"* — both now match the code. The new invariant, a disturbed workspace never processed
silently: *"yes"*. The two rules with no clause of their own — prep alone builds the structure, once; prep checks the
whole tree for links, geotag and merge the top level — verified only in passing: *"they need their own tests"* — four
new tests, and the existing root-link tests of geotag and merge, now verify them. The printed plan path and the dry-run
summary's contents, output in a spec that carries none: *"move to design decisions"* — they are in
`docs/design/decisions.md`; the spec keeps the fixed place and that a dry run reports on the real plan.

## 2026-10-31 — the shared contract §4, the configuration: four points ruled

Proposed as intent §3, its rationale and build. The owner, on whether any configuration edit should restale merge's plan
too, or only a change to the folder names or the extensions: *"any edit also restale merge’s plan"* — merge already
carried and checked the whole-file hash, untested; a test now asserts it. On the control directory, listed as a config
area though no key sets it: *"the location is fixed - make it explicitly fixed in the corpus."* On "no setting that
governs a run comes from outside the workspace", generalised from *"not an ambient in-code global"*: *"agree"*. On
linking the shared rationale into the philosophy batch by batch or at the end: *"done one pass at the end"*.

## 2026-10-31 — the method tag carries the traceability into the library

Asked whether the guide's *"via the traceability the multi-session reality forces"* should stay, the link to the
consolidated log having been dropped: *"By "traceability the multi-session reality forces" I meant that every decision
must be traced, and by incorporating the precision, I allow it even in the final library."* The tag follows from the
consolidated log again, beside the total-coverage cascade, and his meaning is in its text.

## 2026-10-31 — the per-coordinate method tag: kept for later refinement

Proposed: the tag lets a re-run with a newly found track replace a rough pin only by a more precise one, so it follows
from the recoverable core; and a rule for it, for the gap audit. The owner: *"yes, you get it, but I think the stale gpx
point makes it not needed, at least not for that reason. However, I still want to be able to know, at a later date, how
that GPS position was assigned - maybe I want to refine it by image/place recognition for example."* On the rule:
*"I don't think that is a gap. The algorithm should do it by its own, and you are right that stale gpx will
regenerate positions"*. The tag now follows from the total-coverage cascade alone, the link to the consolidated log
dropped, and the owner's reason is in its text; no rule, no audit item.

## 2026-10-31 — the philosophy's links: two ruled, one reopened

On the per-(camera group, destination, day) offset following from clock drift alone: *"1 ok"*. On the total-coverage
cascade, drawn from 100% placement alone though its text says it *"fights F3"* (the sentence is in the guide's first
upload, `23882e5`; no earlier draft survives): *"if GPS had full coverage, there would have been no need for cascade,
and if there was no need for 100% coverage, the incomplete GPS would be enough. So the cascade follows from *both*"* —
it now follows from 100% placement and from partial GPX coverage. On the per-coordinate method tag, linked to the
total-coverage cascade and the consolidated log: *"total coverage by itself does NOT justify adding the precision.
Imagine I find a new track that I misplaced. If I am to apply it, I will need the precision for each photo which will
allow me to know if I should replace or not."* Its links are open until the owner confirms the reading.

## 2026-10-31 — the philosophy in the corpus; the remaining kinds and the gates ruled

The owner, on the proposals (ASM, EXM, non-goals as anti rules, summaries in the ledger only, `choice_kind`, `forced`,
`follows_from`, the F/P numbers as aliases, the direction and root gates, `needflow`, the corpus owning the tables):
*"All yes"*. Built:
- **`rationale/philosophy.md`**: 3 `FCT`, 4 `CHC`, and 33 rationale items — each table row of the guide's entailment
  one item, under a node for each consequence the guide's diagram names (non-destructive core, recoverable core,
  format + editor split, minimal cascading asks, total-coverage cascade, multi-session job, durable record), whose
  text is that node's mechanism list or the section's own introduction. The links follow the diagram's edges. Three
  links are readings, for the owner to confirm: the per-(camera group, destination, day) offset follows from F2 alone (the
  diagram routes no edge to it); the total-coverage cascade from P4 alone, as drawn, though its text says it *"fights
  F3"*; the per-coordinate method tag also from the consolidated log, which its text names. Linux and open-source are
  one item, as the guide's note is one.
- **The guide** keeps its framing, the test of fit and *"Using this document"*, names the roots by id, and points to
  the corpus for the rest; both diagrams are gone from it, the corpus's `needflow` drawing the graph from the links.
- **The ledger** reads a frozen copy of the guide (`spec/conversion/sources/`), not a commit: CI checks out shallow,
  and a squash merge would lose the commit. The same will serve each old spec once it is converted and removed.
- **The gates** were proved by breaking the corpus: an intent item naming a build item, a rule naming a rationale, a
  rule with `follows_from`, a fact nothing follows from, and a forced rationale whose chain loops without a root each
  failed the build.

## 2026-10-31 — the granularity ruled; the philosophy to enter the corpus as facts and choices

On the granularity — one item per obligation a test can pass or fail on its own, a refinement or an exception its
own item (`RUL-stale_lock_recovered` refined by `RUL-stale_takeover_conservative`): *"Also the granularity is ok"*.
On the philosophy's home — `docs/who-is-this-for.md`'s root layer as corpus items, its facts and choices as two new
kinds, `FCT` and `CHC`, each entailment a rationale that follows from them: *"FCT and CHC yes. Anything else?"* Proposed
in answer, not yet ruled: `ASM` (an assumption a user can break, geotag §7.0a) and `EXM` (a worked example, prep §21,
merge §13) as kinds; the non-goals as `anti` rules; the summaries mapped in the ledger to the items they restate;
`choice_kind` on `CHC`, `forced` on `RAT`, a `follows_from` link and the F/P numbers as aliases; gate checks on link
direction, on roots nothing follows from and on forced rationale tracing to no root; the philosophy graph generated
by `needflow`; and the corpus, not the user guide, owning the F/P tables.

## 2026-10-31 — the sample reviewed: the style ruled, the phases defined

The owner, on the sample's five questions: the intent rewritten in SHALL form, naming no tool or file, the rationale kept
verbatim — *"yes"*; *only the snapshot depends on the filesystem*, made a rule from what the old spec gave as
reasoning — *"is a rule"* (`RUL-filesystem_agnostic`, the first item `ruled`); the build items carried over from the
old text and checked against the code by the gap audit — *"OK"*. On the old §1 being dropped as structure: *"the phases
and philosophy still need to exist somewhere IMO"* — so the phases, the workspace and the library are now definitions
(`DEF-prep`, `DEF-geotag`, `DEF-merge`, `DEF-workspace`, `DEF-library`), and the command names a build item; the
philosophy's home is open (`docs/who-is-this-for.md`'s root layer, proposed as rationale). On the granularity: *"where
should I look for a good example?"*

## 2026-10-31 — the corpus scaffold, and the shared contract §1–§3 as a sample

The owner: *"please get started then"*. Built, item 1's first step:
- **Three levels, one Sphinx project**: `spec/intent/`, `spec/rationale/`, `spec/build/`, each to hold the four
  documents; sphinx-needs 9.1 (heating runs 8.5; 9.1 wants a `type` in every field schema). Kinds `DEF` `INV` `RUL`
  `RAT` `BLD` `TST`; links `uses` `refines` `excepts` `upholds` `realises` `justifies` `verifies`; fields `status`,
  `criticality`, `anti`, `verify` (`required` · `incidental` · `none` with `omit_reason`), `aliases`.
- **The tests as items, from pytest's own collection**, not from comment markers: `--spec-marks` in `conftest.py`
  dumps every mark; `spec/_ext/corpus.py` writes the `tst` items before the build reads. A parametrized test is one
  item. `add_need` was not used: it is deprecated in 9.1, and a deprecation warning would fail the gate.
- **Aliases for the move**: each item lists the clause ids it replaces, resolved when the tests page is written, so
  the suite's marks keep their clause ids and `tools/spec-coverage` keeps gating the clauses not yet converted. Only the
  marks of converted tests gain `test="TST-…"`.
- **The gate** is `tools/spec-build` (`spec/build/` being the build level): warnings fail it — proved by a must-verify
  item with no test and by a test naming a missing item, both exit 1 — and `spec/needs.json` comes out byte-identical
  build to build.
- **The ledger**: each converted sentence of an old spec, verbatim, with where it went (`tools/spec-ledger`); a
  missing sentence fails it. `defer:<part>` holds a sentence whose items belong to a part not yet converted.

The sample, every item `seed`: §2 (the lock) and §3 (the snapshots) as 16 intent items, 5 rationale, 5 build, 10
tests linked; §1 (purpose and status) is document structure and scope narration, dropped with reasons, but for one
line of history and the merge phase's definition, deferred to merge. Two items have no clause behind them: the rule
that only the snapshot may depend on a filesystem (from a sentence the old spec gave as reasoning) and that merge
snapshots the library.

## 2026-10-31 — BACKLOG and HISTORY; the spec to become a sphinx-needs corpus

The owner: *"Move cartographer to sphinx-needs from the current manual requirements setup. And build the same
backlog/history (readme is there already I think)."* — the house's shape: `README.md` what it is, `BACKLOG.md` what is
open, `HISTORY.md` why. The release history moved here from `AGENTS.md` word for word, under each tag's date.

On the corpus, two placements were offered — the clauses beside the specs, or inline in them — and the owner: *"We need to
discuss this, I'm not my happy with either"*, then:

> *"regarding my prose. I am not very happy with it because I think that in reality it combines narration with specs,
> and not only that but the specs are really two levels i think: generic and build. in addition, I am sure the build
> has some stuff not specced, and there may be stuff specced not built or incorrectly built. What i want is to have a
> real spec - I don't really care about keeping the specs as they are today if the result is a more disciplined spec
> like the heating one. the only thing I would want is to have the narrative (justifications for choices) parts in the
> current spec also captured and tagged, even if they are not strictly specs."*

So the target is the house heating corpus's shape (`~/projects/house/subsystems/heating/`, `spec/conf.py`): intent and
build apart, the justifications as tagged items, every item `seed` until ruled. On the points raised after it:
- the gate — *"I agree"*: warnings fail the build, in CI and pre-push; `needs.json` committed; published to GitHub
  Pages;
- the ids and kinds — *"only if it covers our needs completely, if not then extend. I don't really want to lose
  anything in the current specs, but I also want it as a maintainable, structured corpus."*;
- the documents — *"like today but ensure they are still making one corpus. What I mean is that links between them
  should still work and be tracked. I think this makes them easier to maintain, too."*;
- the disclosure — *"we can keep the specs as today, and describe the sphinx-needs adoption as ai-aided or something
  like that"*;
- the tests — *"isn't (b) more precise and less prone to drift?"* (heating's `# @test` comment markers, against
  keeping `@pytest.mark.spec`). Not more precise, and more prone to drift: a comment can be separated from its test by
  an edit and a stray comma drops it, while a mark is part of the function; but its explicit, stable id is an advantage
  the existing mark lacks. The owner: *"updated (a) then."* — the existing mark, extended with an explicit test id.

## 2026-09-30 — v1.5.2

bug fix: **GPX track-point times with fractional seconds now parse** (#301). A `<time>`
is read as a full `xsd:dateTime` — fractional seconds optional, `Z` or a numeric offset — so Garmin's
`…:SS.000Z` loads alongside `…:SSZ`. Previously a `Z`-suffixed time went through a strict
whole-seconds format, every point of such a file was rejected, and the GPX set reported as `empty`.
`geotag plan` also prints the GPX load warnings now (at most 10, then a remainder count): the parser
recorded one per rejected point but nothing surfaced them, which is why a fully rejected file read as
silently empty (geotag §15). Patch only; no CLI or workspace break — a track that previously loaded
empty now yields points, so its GPX fingerprint changes and existing geotag plans restale; re-run
`geotag plan`.

## 2026-08-09 — v1.5.1

bug fix: **a planned GPS write now lands a readable fix.** EXIF stores latitude and
longitude as unsigned magnitudes with the hemisphere in the separate `GPSLatitudeRef`/`GPSLongitudeRef`
fields, but the plan's `metadata_gps_write` carried the coordinates alone — so every geotagged photo
read as having NO location to exiv2/digiKam, PIL, and Lightroom (exiftool's lenient composite still
showed a number, which masked it), and because `exiftool -n` stores a negative coordinate as its
magnitude, a southern or western position would have been written into the opposite hemisphere. GPS
writes now emit all four tags together, derived from the coordinate's sign, and a manual-override
revert restores or clears the refs alongside the coordinates (geotag §28.1 — new). Note for an
affected workspace: a re-plan alone does not repair it — the coordinate-only files now read as native
GPS (`has_native_gps` keys on coordinate presence), so `classify_gps` returns `preserve_native` and
plans no write; recover from the pre-execute snapshot, then re-plan and re-execute. Patch only; no CLI
or workspace break, and plans restale normally on the changed operation fingerprint.

## 2026-08-08 — v1.5.0

**a plan no longer throws its decode work away.** Cache rows are written by `execute`
only (planning never mutates the cache — `plan` opens it read-only), so a plan that was never executed
discarded every fingerprint it computed and the next plan re-decoded the whole workspace: hours on a
real library whenever the operator re-plans first (a config edit, a corrected folder, an interrupted
run). Planning now keeps those observations in a **decode memo** in its own database
(`.photos-ingest/photos-00-plan-memo.db`, prep §10.3 — new), consulted only where the cache misses and
always outranked by it. Entries are laid *under* the cache and split back into their file and metadata
parts, so both freshness gates apply the same size/mtime/engine/field-set tests they apply to a cache
row — there is no memo-specific reuse path; move recognition still runs against executed state alone;
and a missing or corrupt memo degrades to re-decoding rather than failing a plan. A 39-file re-plan
drops from 4.5s to 0.2s with an identical plan. Alongside it, the §17.4 re-hash report accounts for
memo reuse and names the cause when a re-plan re-hashes with nothing carried over, and the dead
`camera_time_and_timezone_policy.enabled` config flag (seeded and validated, never read) is gone from
the seed template. Additive; no CLI or workspace break — existing workspaces gain a memo on their next
plan, and configs carrying the removed flag are unaffected.

## 2026-06-24 — v1.4.0

every phase command closes its output with a single `Next: …` line stating the operator's
next action for the state it produced: the next command on success (prep `plan` → `dry-run`/`execute`;
a complete geotag plan → `geotag execute`; geotag `finalize` → `merge init-library`/`plan`; merge
`execute` → a sealed workspace), or the corrective action when it stops on a blocker, a stale plan,
decisions still needing the editor, or an unmet precondition. Emitted from the shared phase `run()`, so
the CLI and the console show identical guidance (`reporting.emit_next_step`). The hints are an
affordance, not part of the behavioural contract — the specs stay silent on output wording (see
`docs/design/decisions.md`). Additive; no CLI or workspace break.

## 2026-06-24 — v1.3.1

bug fix: the unknown-camera-group config snippet emitted its `device_groups` arrays in
the wrong order (`phones` before `fixed_clock_cameras`), but the seeded config stores them sorted
(`fixed_clock_cameras` first), so a first-run whole-block paste-over dropped the comma between the two
arrays and produced invalid config. The snippet now follows the config file's own `device_groups` key
order (geotag §16). Patch only.

## 2026-06-23 — v1.3.0

**geotag auto-re-preps a clean by-dest move** (§13.1.1: after sorting into
`6-photos-by-dest`, go straight to geotag — when `0-sources` is empty it runs the real `prep plan` +
`execute` for you before locking; a non-empty `0-sources` is still the hard gate) and **always-on
re-hash diagnostics** (prep §17.4: when any media is re-fingerprinted, a per-reason summary —
`moved-unmatched`/`mtime-changed`/`engine-changed`/… — splits expected new hashes from unexpected
previously-cached ones, with a first-N sample + `performance_and_cache.rehash_summary` in the run
report). Plus a screenshot-driven docs overhaul (`docs/walkthrough.md` + the hero GIF + a USP reframe)
and a large **internal maintainability refactor** — the geotag pure-calc layer extracted to
`_geotag_calc.py`, prep models to `_prep_models.py` (façade re-exports keep the import/patch surface),
and `WorkspacePrepWorkflow.plan()` decomposed into ordered `_plan_*` steps over a `_PlanState` carrier
— all behaviour-unchanged, gated by the new `tools/plan-differential` harness. Additive/internal; no
CLI or workspace break.

## 2026-06-22 — v1.2.0

the **operational web console** (`photos-cartographer console`): run *and monitor* every
one of the eleven phase commands from a browser over the cwd workspace, with the decision editor folded
in as the 4th tab — built on the shared **reporting event/sink seam** (`cartographer/reporting.py`),
with execute behind a per-phase confirm gate and precondition/staleness-aware action enablement. Plus
the **`-j`/jobs** control, **spec-clause coverage tooling** (`tools/spec-coverage` + the clause index),
and assorted prep/console robustness fixes (Stop/interrupt, stale-lock probe, nothing-to-do fast-stop,
first-run config notice). Additive; the CLI and existing workspaces are unchanged.

## 2026-06-20 — v1.1.1

docs fix: correct the destination model in `docs/concepts.md` (an intermediate folder
may hold photos *and* sub-destinations; only folders with no direct media are `container` nodes).
Docs-only; the binary is unchanged from v1.1.0 (docs are not bundled).

## 2026-06-19 — v1.1.0

**media extensions are now workspace config** (`media_extensions`, seeded then
authoritative); folder-set and media-extension changes get field-scoped config fingerprints so they
surgically restale the geotag/merge plans. Prep `plan` now **warns on dump files exiftool sees as
media** (`image/*`/`video/*`) that aren't listed, suggesting a config add. Added user guides under
`docs/`. Renames: package `photos_pipeline` → `cartographer`, `workflows/` → `spec/`, and the
config-override env var `PHOTOS_PIPELINE_CONFIG` → `PHOTOS_CARTOGRAPHER_CONFIG` (the only
deploy-facing break; the CLI is unchanged and existing workspaces keep working).

## 2026-06-19 — v1.0.1

flatten `ingest/` into the repo root (`photos_pipeline/`, `tests/`, `workflows/`);
README destination-folder-format update. No behavioral change.

## 2026-06-19 — v1.0.0

first release: the unified `photos-cartographer` executable (renamed from `photos-ingest`).
