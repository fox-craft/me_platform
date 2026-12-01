# Form designers: building forms

Forms are built in **FormBuilder** (KoboToolbox) from the **Standardized Survey Vocabulary (SSV) library**, so that
their answers can be added up across projects. This page is the platform view; the SSV track has the full course:
[Form designers' track](ssv/form-designers.md).

## Get access

- Open **FormBuilder** from the app launcher. You sign in with your platform account; there is no separate password.
- It appears only if you have the **FormBuilder access** permission (granted by default to Super admin, Admin, Data
  manager and M&E staff; administrators can grant it to others).
- The **SSV library** is shared with you automatically: in the form builder, **Add from Library**, and the
  collection `SSV v1.3.0` lists the blocks. Your copy in a form is editable; the original is not.

!!! warning "Languages"
    The v1.3.0 blocks name no language. Add them to a form whose default language is also unnamed, such as a new
    project. Do not mix them with v1.2.0 blocks. To translate a form, add all its blocks first, then use **Manage
    translations**. Otherwise FormBuilder can report *"There is an unnamed translation in your form definition"*.

## Build a form

1. **Start a new project** in FormBuilder.
2. **Add the blocks** you need from the library. Every form opens with **ADM** and closes with **CLS**; add **RSP**
   when you interview a person, and the topic blocks the study asks about.
3. **Add the KPI, program and project block** (below).
4. **Trim and fit:** delete questions you do not need, make the four core fields required, replace placeholder lists and
   `[BRACKETED]` words, and add skip logic.
5. **Add study questions** that the library does not have, named with the study's own code (never a module prefix).
6. **Preview each path**, then **Deploy**.
7. **Tell the M&E administrator**, who links the form to the project and assigns enumerators
   ([Forms and data collectors](../dashboard-admin/framework/forms.md)).

!!! danger "The five rules"
    Keep question names exactly as in the library; use the shared answer scales and codes; keep the four core fields;
    one vocabulary version per form. Details: [SSV overview](ssv/overview.md#the-five-rules).

## The KPI, program and project block

Every survey carries the library's block **27 PRG**, which asks, in this order:

1. **Which KPI does this survey report on?** (all institutional KPIs)
2. **Which program is it for?** Only the **programs linked to that KPI** are offered.
3. **Which project is it for?** Only the **projects of that program** are offered.

Labels are readable; the stored answers are the platform's **codes** (KPI code, program code, project code). The
pipeline uses the KPI answer to know which KPI a submission reports on, so it must be filled in.

!!! info "New projects and KPI links"
    The lists are copied into a form when the block is added, so **a new project appears only in forms built after the
    list is refreshed** (IT or the data team refreshes it from the platform). Ask them if your project is missing.

## After deployment

- **Editing a deployed form** creates a new version; web forms already open keep the old one until reloaded.
- **Submissions** are recorded under each enumerator's name.
- Questions that are not in the vocabulary appear in the **drift report** for the data team; study questions are fine,
  a renamed library question is a mistake to fix.

## Practise first

The SSV course has five exercises with answer keys on practice projects, and two example questionnaires.
See [Form designers' track](ssv/form-designers.md).
