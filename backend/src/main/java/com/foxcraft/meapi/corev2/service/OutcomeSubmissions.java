package com.foxcraft.meapi.corev2.service;

import java.util.Set;
import java.util.UUID;
import java.util.stream.Collectors;
import com.foxcraft.meapi.corev2.model.DisaggregatorConfig;
import com.foxcraft.meapi.corev2.model.KpiOutcome;
import com.foxcraft.meapi.corev2.model.ProjectKpi;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;

/**
 * Finds the submissions of a data log an outcome was computed from, replaying the Kobo
 * pipeline's selection (kobo_pipeline extract.py / submissions.py) for the outcome's cell: the
 * submissions with a row in the ProjectKpi's block that passes its filters and whose date,
 * admin area and disaggregate answers fall in the outcome's period, area and disaggregate.
 */
final class OutcomeSubmissions {
    private static final List<String> ADMIN_LEVELS = List.of("admin0_en", "region", "admin1_en");

    private OutcomeSubmissions() {
    }

    static List<Map<String, Object>> contributing(List<Map<String, Object>> submissions, ProjectKpi pk,
            KpiOutcome outcome) {
        DisaggregatorConfig config = pk.effectiveDisaggregatorConfig();
        Map<String, String> filters = config == null || config.filterMappings() == null ? Map.of()
                : config.filterMappings();
        Map<String, String> admin = config == null || config.adminMappings() == null ? Map.of()
                : config.adminMappings();
        Map<String, String> disaggregators = config == null || config.disaggregatorMappings() == null ? Map.of()
                : config.disaggregatorMappings();
        Map<String, Object> source = pk.getDataSourceConfig() == null ? Map.of() : pk.getDataSourceConfig();
        String dateQuestion = String.valueOf(source.getOrDefault("dateQuestion", "_submission_time"));
        Map<String, Object> choiceLabels = source.get("choiceLabels") instanceof Map<?, ?> m
                ? castMap(m) : Map.of();
        String block = pk.getBlockKey();

        List<Map<String, Object>> result = new ArrayList<>();
        String kpiQuestion = String.valueOf(source.getOrDefault("kpiQuestion", "kpi"));
        String kpiCode = pk.getKpi().getCode();
        for (Map<String, Object> submission : submissions) {
            // a submission names the KPI it reports on (question "kpi" answered with the KPI code, as the
            // pipeline reads it): one that names another KPI is not this ProjectKpi's
            Object reported = new Row(submission, "").get(kpiQuestion);
            if (reported != null && !String.valueOf(reported).isBlank()
                    && !String.valueOf(reported).trim().equalsIgnoreCase(kpiCode.trim())) {
                continue;
            }
            for (Map<String, Object> row : blockRows(submission, block)) {
                Row reader = new Row(row, block);
                if (!passes(reader, filters) || !inPeriod(reader.get(dateQuestion), outcome)) {
                    continue;
                }
                if (!inArea(reader, admin, choiceLabels, outcome)
                        || !inDisaggregate(reader, disaggregators, choiceLabels, outcome)) {
                    continue;
                }
                result.add(submission);
                break;
            }
        }
        return result;
    }

    /**
     * The dump's submissions among the units an outcome counted (its lineage). An outcome combining
     * several forms lists units of other dumps too; only this dump's are returned.
     */
    static List<Map<String, Object>> counted(List<Map<String, Object>> submissions, List<Map<String, Object>> units,
            UUID datasetId) {
        Set<String> ids = units.stream().filter(u -> String.valueOf(datasetId).equals(String.valueOf(u.get("d"))))
                .map(u -> String.valueOf(u.get("s"))).collect(Collectors.toSet());
        List<Map<String, Object>> result = new ArrayList<>();
        for (int position = 0; position < submissions.size(); position++) {
            if (ids.contains(submissionId(submissions.get(position), position))) {
                result.add(submissions.get(position));
            }
        }
        return result;
    }

    /** As the pipeline's engine.py names a submission. */
    private static String submissionId(Map<String, Object> submission, int position) {
        for (String key : List.of("_id", "_uuid", "meta/instanceID")) {
            Object value = submission.get(key);
            if (value != null && !"".equals(value)) {
                return String.valueOf(value);
            }
        }
        return "#" + position;
    }

    private static boolean passes(Row row, Map<String, String> filters) {
        for (Map.Entry<String, String> filter : filters.entrySet()) {
            Object answer = row.get(filter.getKey());
            if (answer == null || !List.of(String.valueOf(answer).toLowerCase().split("\\s+"))
                    .contains(String.valueOf(filter.getValue()).toLowerCase())) {
                return false;
            }
        }
        return true;
    }

    private static boolean inPeriod(Object date, KpiOutcome outcome) {
        LocalDateTime when = parse(date);
        if (when == null) {
            return false;
        }
        var period = outcome.getPeriod();
        if (period.getYear() != null && when.getYear() != period.getYear()) {
            return false;
        }
        if (period.getQuarter() != null && !period.getQuarter().name().equals("Q" + ((when.getMonthValue() - 1) / 3 + 1))) {
            return false;
        }
        return period.getMonth() == null || when.getMonthValue() == period.getMonth();
    }

    private static LocalDateTime parse(Object value) {
        if (value == null) {
            return null;
        }
        String text = String.valueOf(value).trim();
        try {
            return OffsetDateTime.parse(text).withOffsetSameInstant(ZoneOffset.UTC).toLocalDateTime();
        } catch (RuntimeException ignored) {
            // try the next format
        }
        try {
            return LocalDateTime.parse(text);
        } catch (RuntimeException ignored) {
            // try the next format
        }
        try {
            return LocalDate.parse(text.length() > 10 ? text.substring(0, 10) : text).atStartOfDay();
        } catch (RuntimeException e) {
            return null;
        }
    }

    private static boolean inArea(Row row, Map<String, String> admin, Map<String, Object> labels, KpiOutcome o) {
        var area = o.getAdmin();
        for (String level : ADMIN_LEVELS) {
            String question = admin.get(level);
            if (question == null) {
                continue;
            }
            String wanted = switch (level) {
                case "admin0_en" -> area == null ? null : area.getAdmin0En();
                case "region" -> area == null ? null : area.getRegion();
                default -> area == null ? null : area.getAdmin1En();
            };
            if (!Objects.equals(label(labels, question, row.get(question)), wanted)) {
                return false;
            }
        }
        return true;
    }

    private static boolean inDisaggregate(Row row, Map<String, String> disaggregators, Map<String, Object> labels,
            KpiOutcome o) {
        Map<String, String> wanted = o.getDisaggregate() == null ? Map.of() : o.getDisaggregate();
        for (Map.Entry<String, String> entry : wanted.entrySet()) {
            String question = disaggregators.get(entry.getKey());
            if (question == null || !entry.getValue().equals(label(labels, question, row.get(question)))) {
                return false;
            }
        }
        return true;
    }

    private static String label(Map<String, Object> labels, String question, Object answer) {
        if (answer == null || String.valueOf(answer).isEmpty()) {
            return null;
        }
        String text = String.valueOf(answer);
        if (labels.get(question) instanceof Map<?, ?> byCode) {
            Object mapped = byCode.get(text);
            return mapped == null ? text : String.valueOf(mapped);
        }
        return text;
    }

    // ---- Kobo submission shapes (kobo_pipeline/submissions.py) ----

    /** Groups are "/"-joined keys; repeat groups a list of maps under the group's path. */
    private static boolean isRepeat(Object value) {
        return value instanceof List<?> list && !list.isEmpty() && list.stream().allMatch(Map.class::isInstance);
    }

    private static String name(String path) {
        return path.substring(path.lastIndexOf('/') + 1);
    }

    private static Map<String, Object> scalars(Map<String, Object> object) {
        Map<String, Object> result = new LinkedHashMap<>();
        object.forEach((k, v) -> {
            if (!isRepeat(v)) {
                result.put(k, v);
            }
        });
        return result;
    }

    private static void instances(Map<String, Object> object, String block, Map<String, Object> context,
            List<Map<String, Object>> out) {
        for (Map.Entry<String, Object> entry : object.entrySet()) {
            if (!isRepeat(entry.getValue())) {
                continue;
            }
            for (Object instance : (List<?>) entry.getValue()) {
                Map<String, Object> inst = castMap((Map<?, ?>) instance);
                Map<String, Object> merged = new LinkedHashMap<>(context);
                merged.putAll(scalars(inst));
                if (name(entry.getKey()).equals(block)) {
                    out.add(merged);
                } else {
                    instances(inst, block, merged, out);
                }
            }
        }
    }

    /** The rows one submission contributes to a block: a row per repeat instance, or one for a plain group. */
    static List<Map<String, Object>> blockRows(Map<String, Object> submission, String block) {
        Map<String, Object> top = scalars(submission);
        List<Map<String, Object>> found = new ArrayList<>();
        instances(submission, block, top, found);
        if (!found.isEmpty()) {
            return found;
        }
        for (String path : top.keySet()) {
            String[] parts = path.split("/");
            for (int i = 0; i < parts.length - 1; i++) {
                if (parts[i].equals(block)) {
                    return List.of(top);
                }
            }
        }
        return List.of();
    }

    /** Looks up a question in a flattened row by full path or bare name, preferring the block's. */
    private record Row(Map<String, Object> row, String block) {
        Object get(String key) {
            if (key == null || key.isEmpty()) {
                return null;
            }
            if (row.containsKey(key)) {
                return row.get(key);
            }
            String wanted = name(key);
            String fallback = null;
            for (String path : row.keySet()) {
                if (!name(path).equals(wanted)) {
                    continue;
                }
                String[] parts = path.split("/");
                for (int i = 0; i < parts.length - 1; i++) {
                    if (parts[i].equals(block)) {
                        return row.get(path);
                    }
                }
                if (fallback == null) {
                    fallback = path;
                }
            }
            return fallback == null ? null : row.get(fallback);
        }
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> castMap(Map<?, ?> map) {
        return (Map<String, Object>) map;
    }
}
