package com.foxcraft.meapi.corev2.mapping;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.TreeSet;

/**
 * Checks a ProjectKpi's mapping document when it is saved. The rules, and the document's shape, are
 * those of the pipeline's kobo_pipeline/mapping.py, which reads it: keep the two in step.
 */
public final class MappingValidator {
    private static final Set<String> MEASURES = Set.of("count", "distinct_count", "sum", "average",
            "weighted_average", "percentage", "ratio", "latest");
    private static final Set<String> OWN_VALUE_MEASURES = Set.of("sum", "average", "weighted_average", "percentage",
            "ratio");
    private static final Set<String> OPERATORS = Set.of("eq", "ne", "in", "contains", "gt", "gte", "lt", "lte",
            "between", "blank", "filled");
    private static final int MAX_DIMENSIONS = 8;
    private static final int MAX_COMBINATIONS = 20;

    private MappingValidator() {
    }

    /** What is wrong with a mapping, as a message for the person saving it. */
    public static class InvalidMappingException extends RuntimeException {
        public InvalidMappingException(String message) {
            super(message);
        }
    }

    public static void validate(Map<String, Object> mapping) {
        require(mapping.get("schemaVersion") instanceof Number n && n.intValue() == 2, "schemaVersion must be 2");
        Map<?, ?> unit = object(mapping.get("unit"), "unit");
        String level = oneOf(unit.get("level"), Set.of("submission", "repeat"), "unit.level");
        String unitPath = level.equals("repeat") ? text(unit.get("path"), "unit.path (the repeat)") : null;

        if (!isEmpty(mapping.get("filters"))) {
            filters(mapping.get("filters"), 0);
        }

        Map<?, ?> measure = object(mapping.get("measure"), "measure");
        String type = oneOf(measure.get("type"), MEASURES, "measure.type");
        String value = optional(measure.get("field"), "measure.field");
        String weight = optional(measure.get("weightField"), "measure.weightField");
        String denominator = optional(measure.get("denominatorField"), "measure.denominatorField");
        if (type.equals("count") || type.equals("distinct_count")) {
            require(value == null, type + " takes no value field");
        } else {
            require(value != null, type + " needs measure.field");
        }
        require(!type.equals("ratio") || denominator != null, "ratio needs measure.denominatorField");
        require(!type.equals("weighted_average") || weight != null, "weighted_average needs measure.weightField");
        if (OWN_VALUE_MEASURES.contains(type)) {
            ownValue(value, unitPath, "the value");
            ownValue(weight, unitPath, "the weight");
            ownValue(denominator, unitPath, "the denominator");
        }
        if (type.equals("distinct_count")) {
            oneOf(measure.get("scope"), Set.of("submission", "quarter", "year", "project"),
                    "measure.scope (what 'distinct' covers)");
            List<?> keys = list(measure.get("identity"), "distinct_count needs measure.identity");
            require(!keys.isEmpty(), "distinct_count needs measure.identity");
            for (Object key : keys) {
                List<?> fields = list(object(key, "an identity key").get("fields"), "each identity key lists its fields");
                require(!fields.isEmpty(), "each identity key lists its fields");
                for (Object field : fields) {
                    Map<?, ?> f = object(field, "an identity field");
                    text(f.get("field"), "an identity field");
                    oneOf(f.get("clean") == null ? "text" : f.get("clean"),
                            Set.of("text", "code", "phone", "id_or_phone"), "an identity field's clean");
                }
            }
            if (measure.get("onMissing") != null) {
                oneOf(measure.get("onMissing"), Set.of("exclude", "count_each", "fail"), "measure.onMissing");
            }
        }

        if (mapping.get("period") != null) {
            Map<?, ?> period = object(mapping.get("period"), "period");
            optional(period.get("date"), "period.date");
            if (period.get("grain") != null) {
                oneOf(period.get("grain"), Set.of("year", "quarter", "month"), "period.grain");
            }
        }
        if (mapping.get("geography") != null) {
            Map<?, ?> geography = object(mapping.get("geography"), "geography");
            for (String key : List.of("country", "admin1", "region", "defaultCountry")) {
                optional(geography.get(key), "geography." + key);
            }
            if (geography.get("labels") != null) {
                Map<?, ?> labels = object(geography.get("labels"), "geography.labels");
                for (Map.Entry<?, ?> areaLevel : labels.entrySet()) {
                    require(Set.of("country", "admin1", "region").contains(String.valueOf(areaLevel.getKey())),
                            "geography.labels: '" + areaLevel.getKey() + "' is not country, admin1 or region");
                    Map<?, ?> byCode = object(areaLevel.getValue(), "geography.labels." + areaLevel.getKey()
                            + " (an object of code: name)");
                    byCode.forEach((code, name) -> require(name instanceof String,
                            "geography.labels." + areaLevel.getKey() + ": the name of '" + code + "' must be text"));
                }
            }
        }
        dimensions(mapping);
    }

    private static void dimensions(Map<String, Object> mapping) {
        List<?> dimensions = mapping.get("dimensions") == null ? List.of()
                : list(mapping.get("dimensions"), "dimensions is a list");
        require(dimensions.size() <= MAX_DIMENSIONS, "at most " + MAX_DIMENSIONS + " dimensions");
        Set<String> names = new HashSet<>();
        for (Object item : dimensions) {
            Map<?, ?> d = object(item, "a dimension");
            String name = text(d.get("name"), "a dimension's name");
            require(name.matches("[a-z0-9_]+"), "dimension name '" + name + "': use lower case letters, digits and _");
            require(names.add(name), "dimension names must be unique");
            if (isEmpty(d.get("fields"))) {
                text(d.get("field"), "dimension " + name + "'s field");
            } else {
                list(d.get("fields"), "dimension " + name + "'s fields is a list")
                        .forEach(f -> text(f, "dimension " + name + "'s field"));
            }
            if (d.get("type") != null) {
                oneOf(d.get("type"), Set.of("person", "record"), "dimension " + name + "'s type");
            }
            if (d.get("missing") != null) {
                oneOf(d.get("missing"), Set.of("unknown", "omit"), "dimension " + name + "'s missing");
            }
            if (d.get("multiple") != null) {
                oneOf(d.get("multiple"), Set.of("single", "split"), "dimension " + name + "'s multiple");
            }
            if (d.get("values") != null) {
                object(d.get("values"), "dimension " + name + "'s values");
            }
            if (d.get("bands") != null) {
                for (Object b : list(d.get("bands"), "dimension " + name + "'s bands is a list")) {
                    Map<?, ?> band = object(b, "a band");
                    require(band.get("min") instanceof Number && band.get("max") instanceof Number,
                            "dimension " + name + ": each band needs a numeric min and max");
                    require(((Number) band.get("min")).doubleValue() <= ((Number) band.get("max")).doubleValue(),
                            "dimension " + name + ": a band's min is above its max");
                    text(band.get("label"), "a band's label");
                }
            }
        }
        if (mapping.get("combinations") == null) {
            return;
        }
        Set<List<?>> combinations = new HashSet<>();
        for (Object item : list(mapping.get("combinations"), "combinations is a list")) {
            List<?> combo = list(item, "a combination is a list");
            require(!combo.isEmpty() && names.containsAll(combo) && new HashSet<>(combo).size() == combo.size(),
                    "combination " + combo + " must list different, defined dimensions");
            combinations.add(combo.stream().map(String::valueOf).sorted().toList());
        }
        require(combinations.size() <= MAX_COMBINATIONS, "at most " + MAX_COMBINATIONS + " combinations");
    }

    /**
     * A "latest value" KPI shows its latest period only. A distinct count puts each identity in the
     * period it was first seen, so unless a period is a whole window the latest one holds just the
     * newcomers. The mapping must be valid.
     */
    public static void validateForLatest(Map<String, Object> mapping) {
        Map<?, ?> measure = (Map<?, ?>) mapping.get("measure");
        if (!"distinct_count".equals(measure.get("type"))) {
            return;
        }
        Map<?, ?> period = mapping.get("period") instanceof Map<?, ?> p ? p : Map.of();
        Object grain = or(period.get("grain"), "quarter");
        Object scope = measure.get("scope");
        require(("quarter".equals(scope) || "year".equals(scope)) && grain.equals(scope),
                "this KPI shows its latest period only: count distinct per quarter with quarterly periods, "
                        + "or per year with yearly periods");
    }

    /**
     * What two sources of one indicator must share for the pipeline to pool them (their question
     * paths may differ). Both mappings must be valid.
     */
    public static String signature(Map<String, Object> mapping) {
        Map<?, ?> measure = (Map<?, ?>) mapping.get("measure");
        String type = String.valueOf(measure.get("type"));
        List<String> identity = new ArrayList<>();
        if (type.equals("distinct_count")) {
            identity.add(String.valueOf(measure.get("scope")));
            identity.add(String.valueOf(or(measure.get("onMissing"), "exclude")));
            for (Object key : (List<?>) measure.get("identity")) {
                identity.add(((List<?>) ((Map<?, ?>) key).get("fields")).stream()
                        .map(f -> String.valueOf(or(((Map<?, ?>) f).get("clean"), "text"))).toList().toString());
            }
        }
        Map<?, ?> period = mapping.get("period") instanceof Map<?, ?> p ? p : Map.of();
        Map<?, ?> geography = mapping.get("geography") instanceof Map<?, ?> g ? g : Map.of();
        Set<String> dimensions = new TreeSet<>();
        List<String> names = new ArrayList<>();
        if (mapping.get("dimensions") instanceof List<?> list) {
            for (Object item : list) {
                Map<?, ?> d = (Map<?, ?>) item;
                names.add(String.valueOf(d.get("name")));
                dimensions.add(d.get("name") + ":" + or(d.get("type"), "person") + ":"
                        + or(d.get("multiple"), "single") + ":" + or(d.get("missing"), "unknown"));
            }
        }
        Set<String> combinations = new TreeSet<>();
        if (mapping.get("combinations") instanceof List<?> list) {
            list.forEach(c -> combinations.add(((List<?>) c).stream().map(String::valueOf).sorted().toList().toString()));
        } else {
            names.forEach(n -> combinations.add(Collections.singletonList(n).toString()));
        }
        return String.join("|", type, identity.toString(), String.valueOf(or(period.get("grain"), "quarter")),
                dimensions.toString(), combinations.toString(),
                String.valueOf(!isEmpty(geography.get("country"))), String.valueOf(!isEmpty(geography.get("admin1"))));
    }

    private static void filters(Object group, int depth) {
        require(depth < 4, "filters are nested too deeply");
        require(group instanceof Map<?, ?> m && m.size() == 1 && (m.containsKey("all") || m.containsKey("any")),
                "a filter group is {\"all\": [...]} or {\"any\": [...]}");
        for (Object item : list(((Map<?, ?>) group).values().iterator().next(), "a filter group holds a list")) {
            Map<?, ?> condition = object(item, "a filter condition");
            if (condition.containsKey("all") || condition.containsKey("any")) {
                filters(condition, depth + 1);
            } else if (condition.containsKey("repeat")) {
                text(condition.get("repeat"), "a condition's repeat");
                filters(condition.get("where"), depth + 1);
            } else {
                text(condition.get("field"), "a condition's field");
                String op = oneOf(condition.get("op"), OPERATORS, "a condition's op");
                Object value = condition.get("value");
                if (op.equals("in")) {
                    require(value instanceof List<?> l && !l.isEmpty(), "'in' needs a list of values");
                } else if (op.equals("between")) {
                    require(value instanceof List<?> l && l.size() == 2, "'between' needs [from, to]");
                } else if (!op.equals("blank") && !op.equals("filled")) {
                    require(!isEmpty(value) && !(value instanceof List) && !(value instanceof Map),
                            "'" + op + "' needs a value");
                }
            }
        }
    }

    private static void ownValue(String path, String unitPath, String what) {
        if (path != null && unitPath != null && path.contains("/")) {
            require(path.startsWith(unitPath + "/"), what + " '" + path + "' is not inside the repeat '" + unitPath
                    + "': it would be repeated for every entry. Count the whole submission instead.");
        }
    }

    private static Object or(Object value, Object fallback) {
        return value == null ? fallback : value;
    }

    private static boolean isEmpty(Object value) {
        return value == null || "".equals(value) || (value instanceof List<?> l && l.isEmpty())
                || (value instanceof Map<?, ?> m && m.isEmpty());
    }

    private static void require(boolean condition, String message) {
        if (!condition) {
            throw new InvalidMappingException(message);
        }
    }

    private static Map<?, ?> object(Object value, String what) {
        require(value instanceof Map, what + " must be an object");
        return (Map<?, ?>) value;
    }

    private static List<?> list(Object value, String message) {
        require(value instanceof List, message);
        return (List<?>) value;
    }

    private static String text(Object value, String what) {
        require(value instanceof String s && !s.isBlank(), what + " is required");
        return ((String) value).strip();
    }

    private static String optional(Object value, String what) {
        return isEmpty(value) ? null : text(value, what);
    }

    private static String oneOf(Object value, Set<String> allowed, String what) {
        require(allowed.contains(Objects.toString(value, null) == null ? "" : value.toString()),
                what + " must be one of " + new TreeSet<>(allowed) + ", got " + value);
        return value.toString();
    }
}
