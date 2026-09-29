#!/bin/bash
set -e  # Exit immediately if a command exits with a non-zero status

echo "=================================================="
echo "   [1/3] DUMP KOBO SUBMISSIONS       "
echo "=================================================="
python /app/dump.py

echo "=================================================="
echo "   [2/3] EXTRACT KPI OUTCOMES FROM DUMPED DATA  "
echo "=================================================="
python /app/extract.py

echo "=================================================="
echo "   [3/3] EXTRACT GEOMETRIES AND PROMOTE TO DATA LOG ROW LEVEL         "
echo "=================================================="
python /app/extract_geom.py

echo "=================================================="
echo "   PIPELINE EXECUTED SUCCESSFULLY                 "
echo "=================================================="