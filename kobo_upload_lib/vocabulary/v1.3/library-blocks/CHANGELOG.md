# Standardized Survey Vocabulary v1.3 — changes from v1.2

**Questions are unchanged.** Names, codes, choice lists, constraints, relevance and cascades are those of v1.2, so the
crosswalk and views are identical and data from v1.2 and v1.3 forms share their columns.

| Change | Detail |
|---|---|
| All 27 blocks are untranslated | `label`, `hint`, `constraint_message` replace `label::English (en)`, `hint::English (en)`, `constraint_message::English (en)`. The text is still English. |
| Version label | Group hints say v1.3.0 and `adm_ssv_version` stamps `'1.3.0'`. |

## Why

Adding a v1.2 block to a new FormBuilder survey made the survey fail to preview or open: *"There is an unnamed
translation in your form definition"*. A new survey has no named language, and KoboToolbox 2.026.37, merging a block
that names one, saves the survey with two languages: the unnamed default and `English (en)`.

## Using the blocks

- Add v1.3 blocks to surveys with **no named language** (a new survey is one). Do not mix v1.2 and v1.3 blocks.
- **Do not add v1.3 blocks to a form whose default language has a name** (for example a form already deployed from
  v1.2 files, whose default is `English (en)`): KoboToolbox 2.026.37 then raises the same error. Keep v1.2 blocks for
  those forms.
- To translate a form, build it first. Then, in Manage translations, name the default language and add the others.
  Insert no more blocks after that.

## Repairing a survey that already shows the error

In a broken survey the unnamed default holds the **question names** as labels for the inserted questions, and their
English text sits under `English (en)`. So deleting `English (en)` makes the survey open, but loses that wording.

- Simplest: delete `English (en)`, delete the inserted v1.2 groups, and insert the v1.3 blocks.
- If the survey holds edits you want to keep: download it as XLSForm, in each text column keep the `English (en)` text,
  remove the unnamed duplicate column, rename `label::English (en)` (and `hint`, `constraint_message`) to the plain
  name, then upload it as a replacement for the form. Check every text column before uploading: questions typed in the
  form builder may have their text in the unnamed column only.
