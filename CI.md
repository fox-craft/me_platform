# Continuous integration

The [CI workflow](.github/workflows/ci.yml) runs on pull requests targeting
`main`, pushes to `main`, and manual dispatch. It runs all three jobs on each
event, including documentation-only changes, so reviewers receive consistent
check names. New commits cancel older runs for the same PR or branch.

| Check | Runtime | Validation |
| --- | --- | --- |
| Backend unit tests | Temurin JDK 21 | Compile and run backend tests, excluding `ApiApplicationTests` |
| Frontend checks | Node.js 24 | Clean npm install, ESLint, Next.js route-type generation, TypeScript, Node tests, production build |
| Python tests | Python 3.12 | Install pipeline requirements and run `kobo_pipeline/tests` |

The jobs cache dependencies and use pinned official actions with read-only
repository permissions. They require no repository secrets and do not start
the application, deploy services, or access live Kobo data. The frontend build
downloads its Google font and therefore needs internet access.

## Coverage and remaining checks

`ApiApplicationTests` is a Spring application-context smoke test that needs a
configured database and application environment. It is explicitly excluded;
other backend tests are included regardless of their class-name suffix.
Database-backed API authorization checks remain a separate integration task.

Node's built-in test discovery succeeds with zero tests on the current `main`
branch. Once the frontend session-decoding PR is merged, it automatically
discovers `frontend/tests/session-token.test.mjs`. The workflow does not depend
on the PR-specific `test:auth` npm script. Later tests following Node's naming
conventions are discovered too.

The Python job exercises the active Kobo pipeline. It automatically includes
the empty-outcome and runner regressions when their PRs are merged. It does not
run the separate reference implementation in `data_ingester/app`. Current
pipeline database tests use a simulated adapter; live PostGIS replacement,
Kobo ingestion, HTTPS browser authentication, production Compose routing, and
Ofelia scheduling still require integration verification.

## Review and rollout

Open a PR's **Checks** tab to inspect each job and its logs. Passing checks
provide test/build evidence; the maintainer still reviews the source and
remaining integration behavior before merging.

Merge this CI PR first, then update the existing fix branches with `main` to
trigger checks on them. Opening this PR alone does not add workflows to the
other open PRs or retroactively run their tests. After a workflow exists on a
branch, it can also be started through the repository's **Actions** tab using
**Run workflow**.

The maintainer can configure branch protection or a ruleset to require
`Backend unit tests`, `Frontend checks`, and `Python tests` before merging.
Adding this workflow does not change those repository rules.

## Run the same checks locally

From the repository root, with JDK 21, Node.js 24, and Python 3.12 available:

```sh
cd backend
./mvnw --batch-mode --no-transfer-progress '-Dtest=*,!ApiApplicationTests' test
```

In another terminal, from the repository root:

```sh
cd frontend
npm ci
npm run lint
npx --no-install next typegen
npx --no-install tsc --noEmit
node --test --test-reporter=spec
npm run build
```

For Python, from the repository root:

```sh
python3.12 -m venv .venv-ci
.venv-ci/bin/python -m pip install -r kobo_pipeline/requirements.txt
.venv-ci/bin/python -m pytest kobo_pipeline/tests -q
```
