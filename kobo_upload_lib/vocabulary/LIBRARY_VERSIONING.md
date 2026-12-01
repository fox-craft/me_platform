# Versioning the SSV Question Library

The Standardized Survey Vocabulary (SSV) is released in numbered versions. Each version is a complete set of
Question Library blocks, a vocabulary file and a crosswalk, generated from this repository. KoboToolbox is where a
version is deployed; this repository is the source of truth.

## What a version is

| Version | Blocks | Vocabulary | Crosswalk | Changes |
|---|---|---|---|---|
| **1.3.0** (current Library) | `vocabulary/v1.3/library-blocks/` (27, untranslated) | `vocabulary/v1.3/vocabulary.json` | `vocabulary/v1.3/crosswalk.csv` | `vocabulary/v1.3/library-blocks/CHANGELOG.md` |
| 1.2.0 (source of 1.3.0; the version of the project forms) | `vocabulary/v1.2/library-blocks/` (27) | `vocabulary/v1.2/vocabulary.json` | `vocabulary/v1.2/crosswalk.csv` | `vocabulary/v1.2/library-blocks/CHANGELOG.md` |
| pilot 1.3 (never released) | `vocabulary/pilot/library-blocks-v1.3/` (24) | `vocabulary/pilot/vocabulary/pilot/vocabulary_v1.3.json` | `vocabulary/pilot/crosswalk_v1.3.csv` | `vocabulary/pilot/library-blocks-v1.3/CHANGELOG.md` |
| pilot 1.2 (never released) | `library-blocks/` (23) | `library/vocabulary_v1.2-pilot.json` | `crosswalk.csv` | — |

## The version rule

- **Minor (1.x): additions only.** New variables, new choice codes, new modules. Nothing is renamed, removed or
  re-scaled, so every form built on an earlier 1.x stays valid and its data keep their columns.
- **Major (2.0): anything else.** Renames, removals or re-scaling. Each needs alias rows in the crosswalk (old path,
  same canonical variable) and a migration note in the changelog.

**1.3.0** has the questions of 1.2.0 in untranslated blocks (`label`, not `label::English (en)`), because
KoboToolbox 2.026.37 cannot add a block with a named language to a new survey. It is derived from 1.2.0:
`(cd library && ../.venv/bin/python build_release_v1_3.py)`, then load it with `load 1.3.0` and mark the old one with
`supersede 1.2.0`. It is unrelated to the unreleased pilot 1.3 (`SSV v1.3` is not `SSV v1.3.0`).

## In KoboToolbox

| What | Convention |
|---|---|
| Block name | `SSV v1.2.0 · 01 ADM` |
| Tags | `ssv`, `ssv-v1.2.0`, `ssv-adm` (+ `ssv-superseded` once a newer version is loaded) |
| Collection | `SSV v1.2.0` for the current version; `SSV v1.3 (superseded)`, `SSV v1.2 (superseded)` for earlier ones |

- Load a **full set** for every version, so a form is built from one coherent set.
- **Keep superseded versions** while forms built from them are in the field. Delete a superseded collection only
  when no deployed form still uses it. Deleting a Library block never changes a form built from it (Kobo copies
  the questions into the form), but designers revising an old form need the matching blocks.
- Inserting a block copies it; updating the Library does not update forms. To move a form to a newer version,
  delete its old group, insert the new block and redeploy. Earlier submissions stay with the earlier form version.

## In the data

From v1.3, the ADM block stamps every submission with `adm/adm_ssv_version` (a calculate, e.g. `'1.3'`), exposed as
`adm_ssv_version` in `ssv.v_adm`. Records without it were collected with forms built from v1.2 or earlier.

## Releasing a version

The commands below are for the current version, 1.2.0: folders and scripts are named `v1.2` / `1_2`, and it is uploaded to Kobo as `1.2.0`.

1. Build and validate the blocks: `(cd library && python3 build_blocks_v1_2.py)`, then
   `for f in vocabulary/v1.2/library-blocks/*.xlsx; do xls2xform "$f" /tmp/x.xml; done`.
2. Build the crosswalk and views: `python3 library/build_crosswalk_v1_2.py`,
   `python3 generate_views.py vocabulary/v1.2/crosswalk.csv > vocabulary/v1.2/views.sql && psql "$PG_DSN" -f vocabulary/v1.2/views.sql`.
3. Commit and tag the version's files on their own (not `git add -A` while other work is uncommitted), then
   `git tag -a ssv-v1.2.0 -m "Standardized Survey Vocabulary v1.2"`.
4. Load into KoboToolbox (from `library/`, owner token as in `KOBO_RUNBOOK.md`):

   ```sh
   export KOBO_URL=https://kf.kobotoolbox.org
   export KOBO_TOKEN=$(cat ~/.kobo/owner_token)
   python3 load_library_version.py status                 # what is there now
   python3 load_library_version.py load 1.2.0 --dry-run
   python3 load_library_version.py load 1.2.0               # 27 blocks into "SSV v1.2.0"
   python3 load_library_version.py supersede 1.3          # "SSV v1.3" -> "SSV v1.3 (superseded)"
   python3 load_library_version.py status
   ```

   `load` skips blocks whose versioned name already exists, so it is safe to re-run. To correct a block already
   loaded, rebuild it and run `load 1.2.0 --replace --only ADM`: Kobo overwrites the block's content in place, keeping
   its ID, name, tags and collection. Forms that already inserted the old block keep their copy and must be fixed by hand. `adopt` only renames, tags and
   moves blocks: nothing is deleted or re-uploaded.
