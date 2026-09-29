"""KoboToolbox → M&E pipeline.

Operation 1 (dump):    for each project, pull every configured Kobo asset and store
                       the submissions as one me.data_log row per asset, atomically.
Operation 2 (extract): for each ProjectKpi, turn its survey block in the latest dump
                       into KPI outcome rows (a DataFrame), add trends from targets and
                       baselines, and write them all to me.kpi_outcome as UNVERIFIED.
"""
