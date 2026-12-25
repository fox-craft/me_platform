# SSV overview

*Synthesised from the generated overview; the full documents are linked at the end.*

## What the SSV is

Amilen's projects ask many of the same things: who the respondent is, whether they were trained, whether they use a
tool, what changed for them. Before the SSV, each questionnaire asked these in its own words and stored the answers
under its own names and codes, so combining two projects meant weeks of matching columns and recoding answers by hand.

The SSV was built from 21 such questionnaires. Where they asked the same thing it keeps one version of the question.
It is three things in practice:

1. **A vocabulary:** the list of concepts, their names, definitions and answer scales.
2. **A Question Library** in KoboToolbox: ready-made **blocks** of questions that form designers drag into their forms.
3. **A warehouse mapping** (the *crosswalk*): tells the database which form question is which concept, so KPIs can be
   computed across projects.

## How it works

A question keeps the **same name** from the Library block a designer inserts to the KPI that counts its answer. That
shared name is what lets the warehouse add up data from different projects without cleaning.

```mermaid
flowchart LR
    B[Library blocks] --> F[Form built by designer]
    F --> K[KoboToolbox<br/>collects records]
    K --> W[Warehouse<br/>copies records unchanged]
    W --> V[Crosswalk → one column<br/>per concept]
    V --> I[KPI views → dashboard indicators]
    W -.-> D[Drift report:<br/>questions the crosswalk does not know]
```

## The building blocks

The vocabulary is divided into **modules**. Each covers one topic, has a three-letter code and a name prefix, and is
one block in the library.

| Purpose | Modules |
|---|---|
| Every form | ADM administration and metadata (enumerator, consent, location, version stamp) · CLS closing |
| Who answers | RSP respondent · PRO professional profile · HHD household |
| Exposure and adoption | TEC technology · KNO knowledge · EXP exposure · USE usage and adoption · PER perceptions |
| Results | OUT outcomes · CMP comparison · ECO economics · NDS needs |
| Farm, food, environment | FRM farm · PLT plot · FSN food security · RES resilience · ENV environment · GEN gender |
| Special studies | ELI expert elicitation · NET networks · MON monitoring |
| Measurements and events | TRL trial measurements · EVT events and participants · INV innovations |
| Platform | **PRG** KPI, program and project (the survey's own classification) |

## Three kinds of record

| Record | One record is | Blocks |
|---|---|---|
| **Interview** | one person's answers | ADM, RSP, topics, CLS |
| **Field measurement** | one visit to a trial plot, no respondent | ADM, TRL, CLS |
| **Event report** | one event with its participants listed inside | ADM, EVT, INV, CLS |

A form with no respondent declares the core fields it leaves out on purpose (consent, sex, respondent ID) in a
calculate named `ssv_exempt`, so the warehouse knows the gap is deliberate.

## The five rules

1. **Every question name starts with its module prefix** (`adm_consent`, `rsp_sex`, `use_ever_own`). Never rename a
   question taken from the library; reword the label if you must.
2. **Suffixes mark companion questions:** `_oth` other-specify, `_txt` typed notes, `_rec` audio recording, `_n` a count,
   `_m` / `_f` the male and female parts of a count.
3. **Answers use the shared scales and codes** (S1 Yes/No up to S40 Innovation readiness). Labels may be translated;
   codes never change, and scale options are never removed or reordered.
4. **Four core fields in every form:** `adm_consent`, `adm_adm1` (region), `rsp_sex` and a respondent ID
   (`rsp_program_id` or `rsp_roster_id`), all required. Without them a record drops out of the KPIs or their breakdowns.
5. **One vocabulary version per form.** Every record is stamped with it in `adm_ssv_version`.

Number questions also accept three reserved codes: **−97** not applicable, **−98** refused, **−99** don't know.

## The full documents

- [SSV Overview and How to Use It](../../assets/ssv/0-Overview/00_SSV_Overview_and_How_to_Use_It.pdf)
  ([HTML](../../assets/ssv/0-Overview/html/00_SSV_Overview_and_How_to_Use_It.html))
- [Library Blocks Overview](../../assets/ssv/0-Overview/01_SSV_Library_Blocks_Overview.pdf)
  ([HTML](../../assets/ssv/0-Overview/html/01_SSV_Library_Blocks_Overview.html))
