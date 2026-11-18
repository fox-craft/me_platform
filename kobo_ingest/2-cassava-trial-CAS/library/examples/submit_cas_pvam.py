#!/usr/bin/env python3
"""Load the migrated legacy records into the CAS and pVAM projects that deploy_cas_pvam.py created.

The forms are deployed by the Data Manager (deploy_cas_pvam.py, KOBO_MANAGER_TOKEN). The submissions are sent by
an enumerator account (KOBO_SUBMIT_TOKEN): Kobo refuses a superuser's submissions, and a platform Data Manager is
a Kobo superuser unless the user has had formbuilder:all-forms removed (then `--as manager` works too).
The account needs "Add submissions" on the projects: deploy_cas_pvam.py --collector USER gives it.

From kobo_ingest/ (KOBO_URL, KC_URL, KOBO_SUBMIT_TOKEN in .env):
  D=2-cassava-trial-CAS/data
  ./run.sh 2-cassava-trial-CAS/library/examples/submit_cas_pvam.py --v13 --form CAS --data $D --site ibadan "IITA Ibadan"

Same options as deploy_cas_pvam.py: --v13, --form CAS|PVM, --data DIR, --site CODE "Label", --start N (resume),
--skip-tests, --with-audio, --dry-run (writes the XML to ./deploy_out/ and sends nothing), plus --as manager.
Re-running is safe: the instance ID is derived from the record, so Kobo skips duplicates.
"""
import deploy_cas_pvam

if __name__ == "__main__":
    deploy_cas_pvam.main(mode="submit")
