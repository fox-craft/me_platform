# Versioning the SSV Question Library

The Standardized Survey Vocabulary (SSV) is released in numbered versions. Each version is a complete set of
Question Library blocks, a vocabulary file and a crosswalk, generated from this repository. KoboToolbox is where a
version is deployed; this repository is the source of truth.

## What a version is

| Version | Blocks | Vocabulary | Crosswalk | Changes |
|---|---|---|---|---|
| 1.2 | `library-blocks/` (23) | `library/vocabulary_v1.2.json` | `crosswalk.csv` | — |
| 1.3 | `library-blocks-v1.3/` (24) | `library/vocabulary_v1.3.json` | `crosswalk_v1.3.csv` | `library-blocks-v1.3/CHANGELOG.md` |
| 1.4 | `library-blocks-v1.4/` (26) | `library/vocabulary_v1.4.json` | `crosswalk_v1.4.csv` | `library-blocks-v1.4/CHANGELOG.md` |

## The version rule

- **Minor (1.x): additions only.** New variables, new choice codes, new modules. Nothing is renamed, removed or
  re-scaled, so every form built on an earlier 1.x stays valid and its data keep their columns.
- **Major (2.0): anything else.** Renames, removals or re-scaling. Each needs alias rows in the crosswalk (old path,
  same canonical variable) and a migration note in the changelog.

## In KoboToolbox

| What | Convention |
|---|---|
| Block name | `SSV v1.4 · 01 ADM` |
| Tags | `ssv`, `ssv-v1.4`, `ssv-adm` (+ `ssv-superseded` once a newer version is loaded) |
| Collection | `SSV v1.4` for the current version; `SSV v1.3 (superseded)`, `SSV v1.2 (superseded)` for earlier ones |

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

The commands below are for the current version, 1.4 (for 1.3 replace `1_4` / `1.4` with `1_3` / `1.3`).

1. Build and validate the blocks: `(cd library && python3 build_blocks_v1_4.py)`, then
   `for f in library-blocks-v1.4/*.xlsx; do xls2xform "$f" /tmp/x.xml; done`.
2. Build the crosswalk and views: `python3 library/build_crosswalk_v1_4.py`,
   `python3 generate_views.py crosswalk_v1.4.csv > views_v1.4.sql && psql "$PG_DSN" -f views_v1.4.sql`.
3. Commit and tag the version's files on their own (not `git add -A` while other work is uncommitted), then
   `git tag -a ssv-v1.4 -m "Standardized Survey Vocabulary v1.4"`.
4. Load into KoboToolbox (from `library/`, owner token as in `KOBO_RUNBOOK.md`):

   ```sh
   export KOBO_URL=https://kf.kobotoolbox.org
   export KOBO_TOKEN=$(cat ~/.kobo/owner_token)
   python3 load_library_version.py status                 # what is there now
   python3 load_library_version.py load 1.4 --dry-run
   python3 load_library_version.py load 1.4               # 26 blocks into "SSV v1.4"
   python3 load_library_version.py supersede 1.3          # "SSV v1.3" -> "SSV v1.3 (superseded)"
   python3 load_library_version.py status
   ```

   `load` skips blocks whose versioned name already exists, so it is safe to re-run. To correct a block already
   loaded, rebuild it and run `load 1.4 --replace --only ADM`: Kobo overwrites the block's content in place, keeping
   its ID, name, tags and collection. Forms that already inserted the old block keep their copy and must be fixed by hand. `adopt` only renames, tags and
   moves blocks: nothing is deleted or re-uploaded.
