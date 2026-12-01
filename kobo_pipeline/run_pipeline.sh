#!/bin/sh
# Every stage runs even when an earlier one reports failures: a project whose dump failed keeps its
# previous dump, and the others must still be computed. Exits non-zero if any stage failed.
set -u
status=0

stage() {
    echo "=================================================="
    echo "   $1"
    echo "=================================================="
    shift
    "$@" || status=$?
}

stage "[1/3] DUMP KOBO SUBMISSIONS" python -m kobo_pipeline dump
stage "[2/3] EXTRACT KPI OUTCOMES FROM DUMPED DATA" python -m kobo_pipeline extract
stage "[3/3] EXTRACT GEOMETRIES AND PROMOTE TO DATA LOG ROW LEVEL" python -m kobo_pipeline.extract_geom

echo "=================================================="
if [ "$status" -eq 0 ]; then
    echo "   PIPELINE EXECUTED SUCCESSFULLY"
else
    echo "   PIPELINE FINISHED WITH FAILURES (exit $status): see the log above"
fi
echo "=================================================="
exit "$status"
