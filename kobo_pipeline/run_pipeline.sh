#!/bin/sh
set -eu

echo "=================================================="
echo "   [1/3] DUMP KOBO SUBMISSIONS       "
echo "=================================================="
python -m kobo_pipeline dump

echo "=================================================="
echo "   [2/3] EXTRACT KPI OUTCOMES FROM DUMPED DATA  "
echo "=================================================="
python -m kobo_pipeline extract

echo "=================================================="
echo "   [3/3] EXTRACT GEOMETRIES AND PROMOTE TO DATA LOG ROW LEVEL         "
echo "=================================================="
python -m kobo_pipeline.extract_geom

echo "=================================================="
echo "   PIPELINE EXECUTED SUCCESSFULLY                 "
echo "=================================================="
