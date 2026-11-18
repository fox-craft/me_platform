package com.foxcraft.meapi.corev2.repository;

import com.foxcraft.meapi.auth.access.AccessScope;
import com.foxcraft.meapi.corev2.dto.request.OutcomeFilter;
import com.foxcraft.meapi.corev2.dto.request.ProgramKpiFilter;
import com.foxcraft.meapi.corev2.dto.request.ProjectKpiFilter;
import com.foxcraft.meapi.corev2.dto.request.TargetBaselineFilter;
import com.foxcraft.meapi.corev2.model.KpiMeasurement;
import com.foxcraft.meapi.corev2.model.KpiOutcome;
import com.foxcraft.meapi.corev2.model.OutcomeStatus;
import com.foxcraft.meapi.corev2.model.KpiTargetBaseline;
import com.foxcraft.meapi.corev2.model.ProgramKpi;
import com.foxcraft.meapi.corev2.model.ProjectKpi;
import com.foxcraft.meapi.lib.Quarter;
import jakarta.persistence.criteria.CriteriaBuilder;
import jakarta.persistence.criteria.Expression;
import jakarta.persistence.criteria.Predicate;
import jakarta.persistence.criteria.Root;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

public final class CoreV2Specifications {

    private CoreV2Specifications() {
    }

    public static Specification<ProgramKpi> programKpis(ProgramKpiFilter f) {
        return (root, query, cb) -> {
            List<Predicate> p = new ArrayList<>();
            if (f.programId() != null)
                p.add(cb.equal(root.get("program").get("id"), f.programId()));
            if (f.kpiId() != null)
                p.add(cb.equal(root.get("kpi").get("id"), f.kpiId()));
            return cb.and(p.toArray(new Predicate[0]));
        };
    }

    public static Specification<ProjectKpi> projectKpis(ProjectKpiFilter f) {
        return (root, query, cb) -> {
            List<Predicate> p = new ArrayList<>();
            if (f.projectId() != null)
                p.add(cb.equal(root.get("project").get("id"), f.projectId()));
            if (f.programId() != null)
                p.add(cb.equal(root.get("program").get("id"), f.programId()));
            if (f.kpiId() != null)
                p.add(cb.equal(root.get("kpi").get("id"), f.kpiId()));
            if (f.assetUid() != null)
                p.add(cb.equal(root.get("assetUid"), f.assetUid()));
            return cb.and(p.toArray(new Predicate[0]));
        };
    }

    /**
     * Outcomes matching the filter. Disaggregate pairs match by containment:
     * sex:female also returns {"sex": "female", "age_group": "youth"}.
     */
    public static Specification<KpiOutcome> outcomes(OutcomeFilter f) {
        return outcomes(f, false);
    }

    /**
     * With exactDisaggregate the disaggregate must equal the filter's pairs,
     * and no pairs means total rows only ({}), so values are not double counted
     * across breakdowns. Used by the dashboard.
     */
    public static Specification<KpiOutcome> outcomes(OutcomeFilter f, boolean exactDisaggregate) {
        return (root, query, cb) -> {
            List<Predicate> p = new ArrayList<>();
            addDimensions(p, root, cb, f.kpiId(), f.kpiCode(), f.programId(), f.projectId(), f.year(), f.quarter(),
                    f.month(), f.admin0En(), f.region(), f.admin1En());
            List<Map<String, String>> combos = disaggregateCombos(f.disaggregate());
            if (exactDisaggregate) {
                p.add(anyOf(cb, combos.stream().map(c -> disaggregateEquals(root, cb, c)).toList()));
            } else if (has(f.disaggregate())) {
                p.add(anyOf(cb, combos.stream().map(c -> disaggregateContains(root, cb, c)).toList()));
            }
            if (has(f.status()))
                p.add(root.get("status").in(f.status()));
            if (f.onTrack() != null)
                p.add(cb.equal(root.get("onTrack"), f.onTrack()));
            if (has(f.datasetId()))
                p.add(root.get("datasetId").in(f.datasetId()));
            return cb.and(p.toArray(new Predicate[0]));
        };
    }

    /**
     * The outcome filter's shared dimensions (KPI, program, project, admin area, disaggregate
     * matched exactly: none means total rows) for any measurement: outcomes, targets or baselines.
     * withPeriod false leaves out year/quarter/month, e.g. for baselines, which predate the period.
     */
    public static <T extends KpiMeasurement> Specification<T> measurementDimensions(OutcomeFilter f,
            boolean withPeriod) {
        return (root, query, cb) -> {
            List<Predicate> p = new ArrayList<>();
            addDimensions(p, root, cb, f.kpiId(), f.kpiCode(), f.programId(), f.projectId(),
                    withPeriod ? f.year() : null, withPeriod ? f.quarter() : null, withPeriod ? f.month() : null,
                    f.admin0En(), f.region(), f.admin1En());
            p.add(anyOf(cb, disaggregateCombos(f.disaggregate()).stream()
                    .map(c -> disaggregateEquals(root, cb, c)).toList()));
            return cb.and(p.toArray(new Predicate[0]));
        };
    }

    public static Specification<KpiTargetBaseline> targetBaselines(TargetBaselineFilter f) {
        return (root, query, cb) -> {
            List<Predicate> p = new ArrayList<>();
            addDimensions(p, root, cb, one(f.kpiId()), one(f.kpiCode()), one(f.programId()), one(f.projectId()),
                    one(f.year()), one(f.quarter()), one(f.month()), one(f.admin0En()), one(f.region()),
                    one(f.admin1En()));
            Map<String, String> pairs = parseDisaggregate(f.disaggregate());
            if (!pairs.isEmpty())
                p.add(disaggregateContains(root, cb, pairs));
            if (f.type() != null)
                p.add(cb.equal(root.get("type"), f.type()));
            if (Boolean.TRUE.equals(f.institutional())) {
                p.add(cb.isNull(root.get("program")));
                p.add(cb.isNull(root.get("project")));
            }
            return cb.and(p.toArray(new Predicate[0]));
        };
    }

    // ---- access scoping: AND-ed into every read so callers only see their tenant's/program's/project's data ----

    /**
     * Outcome rows the caller may see: by project/program scope, then the role's privacy
     * restrictions (verified only, donor-relevant KPIs only, total rows only).
     */
    public static Specification<KpiOutcome> visibleOutcomes(AccessScope scope) {
        Specification<KpiOutcome> spec = visibleMeasurements(scope);
        return (root, query, cb) -> {
            Predicate p = spec.toPredicate(root, query, cb);
            if (scope.policy().publishedOnly()) {
                p = cb.and(p, cb.equal(root.get("status"), OutcomeStatus.VERIFIED));
            }
            return p;
        };
    }

    /** Breakdown rows only: everything but the total rows ({}). */
    public static <T extends KpiMeasurement> Specification<T> breakdownRows() {
        return (root, query, cb) -> cb.not(disaggregateEquals(root, cb, Map.of()));
    }

    public static <T extends KpiMeasurement> Specification<T> visibleMeasurements(AccessScope scope) {
        return (root, query, cb) -> {
            List<Predicate> p = new ArrayList<>();
            if (!scope.unrestrictedRows()) {
                Predicate projectRows = scope.projectIds() == null
                        ? cb.isNotNull(root.get("project"))
                        : in(cb, root.get("project").get("id"), scope.projectIds());
                Predicate programRows = cb.and(cb.isNull(root.get("project")),
                        scope.programRowIds() == null ? cb.conjunction()
                                : in(cb, root.get("program").get("id"), scope.programRowIds()));
                p.add(cb.or(projectRows, programRows));
            }
            if (scope.policy().donorKpisOnly()) {
                p.add(cb.isTrue(root.get("kpi").<Boolean>get("donorRelevant")));
            }
            Predicate totalsOnly = disaggregateEquals(root, cb, Map.of());
            if (scope.policy().aggregatesOnly()) {
                p.add(totalsOnly);
            } else if (!scope.sensitiveAccess()) {
                // breakdowns of KPIs fed by personal records could single people out
                p.add(cb.or(cb.isFalse(root.get("kpi").<Boolean>get("sensitive")), totalsOnly));
            }
            return cb.and(p.toArray(new Predicate[0]));
        };
    }

    public static Specification<ProjectKpi> visibleProjectKpis(AccessScope scope) {
        return (root, query, cb) -> scope.projectIds() == null ? cb.conjunction()
                : in(cb, root.get("project").get("id"), scope.projectIds());
    }

    public static Specification<ProgramKpi> visibleProgramKpis(AccessScope scope) {
        return (root, query, cb) -> scope.programIds() == null ? cb.conjunction()
                : in(cb, root.get("program").get("id"), scope.programIds());
    }

    /** Programs or projects (by their own id) in the given set; null means all. */
    public static <T> Specification<T> idIn(Set<UUID> ids) {
        return (root, query, cb) -> ids == null ? cb.conjunction() : in(cb, root.get("id"), ids);
    }

    /** Case-insensitive code/name search, as the repositories' ContainingIgnoreCase finders. */
    public static <T> Specification<T> codeOrNameContains(String search) {
        return (root, query, cb) -> {
            if (search == null || search.isBlank())
                return cb.conjunction();
            String pattern = "%" + search.toLowerCase() + "%";
            return cb.or(cb.like(cb.lower(root.get("name")), pattern), cb.like(cb.lower(root.get("code")), pattern));
        };
    }

    private static Predicate in(CriteriaBuilder cb, Expression<?> path, Set<UUID> ids) {
        return ids.isEmpty() ? cb.disjunction() : path.in(ids);
    }

    private static void addDimensions(List<Predicate> p, Root<? extends KpiMeasurement> root, CriteriaBuilder cb,
            List<UUID> kpiId, List<String> kpiCode, List<UUID> programId, List<UUID> projectId, List<Integer> year,
            List<Quarter> quarter, List<Integer> month, List<String> admin0En, List<String> region,
            List<String> admin1En) {
        if (has(kpiId))
            p.add(root.get("kpi").get("id").in(kpiId));
        if (has(kpiCode))
            p.add(lowerIn(cb, root.get("kpi").get("code"), kpiCode));
        if (has(programId))
            p.add(root.get("program").get("id").in(programId));
        if (has(projectId))
            p.add(root.get("project").get("id").in(projectId));
        if (has(year))
            p.add(root.get("period").get("year").in(year));
        if (has(quarter)) {
            // an outcome reported for a month belongs to that month's quarter
            List<Integer> months = quarter.stream()
                    .flatMap(q -> java.util.stream.IntStream.rangeClosed(q.ordinal() * 3 + 1, q.ordinal() * 3 + 3).boxed())
                    .toList();
            p.add(cb.or(root.get("period").get("quarter").in(quarter),
                    cb.and(cb.isNull(root.get("period").get("quarter")), root.get("period").get("month").in(months))));
        }
        if (has(month))
            p.add(root.get("period").get("month").in(month));
        if (has(admin0En))
            p.add(lowerIn(cb, root.get("admin").get("admin0En"), admin0En));
        if (has(region))
            p.add(lowerIn(cb, root.get("admin").get("region"), region));
        if (has(admin1En))
            p.add(lowerIn(cb, root.get("admin").get("admin1En"), admin1En));
    }

    private static boolean has(List<?> values) {
        return values != null && !values.isEmpty();
    }

    private static <V> List<V> one(V value) {
        return value == null ? null : List.of(value);
    }

    private static Predicate lowerIn(CriteriaBuilder cb, Expression<String> path, List<String> values) {
        return cb.lower(path).in(values.stream().map(String::toLowerCase).toList());
    }

    private static Predicate anyOf(CriteriaBuilder cb, List<Predicate> alternatives) {
        return alternatives.size() == 1 ? alternatives.get(0) : cb.or(alternatives.toArray(new Predicate[0]));
    }

    // jsonb comparisons go through Postgres functions: jsonb_contains is what the @> operator calls.

    private static Predicate disaggregateContains(Root<?> root, CriteriaBuilder cb, Map<String, String> pairs) {
        return cb.isTrue(cb.function("jsonb_contains", Boolean.class, root.get("disaggregate"), jsonb(cb, pairs)));
    }

    private static Predicate disaggregateEquals(Root<?> root, CriteriaBuilder cb, Map<String, String> pairs) {
        Expression<String> value = jsonb(cb, pairs);
        return cb.and(
                cb.isTrue(cb.function("jsonb_contains", Boolean.class, root.get("disaggregate"), value)),
                cb.isTrue(cb.function("jsonb_contains", Boolean.class, value, root.get("disaggregate"))));
    }

    private static Expression<String> jsonb(CriteriaBuilder cb, Map<String, String> pairs) {
        List<Expression<?>> args = new ArrayList<>();
        pairs.forEach((k, v) -> {
            args.add(cb.literal(k));
            args.add(cb.literal(v));
        });
        return cb.function("jsonb_build_object", String.class, args.toArray(new Expression<?>[0]));
    }

    /** Parses repeated {@code key:value} query params. */
    public static Map<String, String> parseDisaggregate(List<String> raw) {
        Map<String, String> pairs = new LinkedHashMap<>();
        if (raw == null)
            return pairs;
        for (String item : raw) {
            int i = item.indexOf(':');
            if (i <= 0 || i == item.length() - 1) {
                throw new ResponseStatusException(HttpStatus.BAD_REQUEST,
                        "disaggregate must be key:value, got '" + item + "'");
            }
            pairs.put(item.substring(0, i).trim(), item.substring(i + 1).trim());
        }
        return pairs;
    }

    private static final int MAX_DISAGGREGATE_COMBOS = 200;

    /**
     * The disaggregates the {@code key:value} pairs select: values of one key are alternatives,
     * keys combine, so sex:female, sex:male, age_group:youth gives {female, youth} and
     * {male, youth}. No pairs gives the single empty disaggregate (the total rows).
     */
    public static List<Map<String, String>> disaggregateCombos(List<String> raw) {
        Map<String, Set<String>> valuesByKey = new LinkedHashMap<>();
        if (raw != null) {
            for (String item : raw) {
                parseDisaggregate(List.of(item)).forEach(
                        (k, v) -> valuesByKey.computeIfAbsent(k, x -> new java.util.LinkedHashSet<>()).add(v));
            }
        }
        List<Map<String, String>> combos = new ArrayList<>();
        combos.add(new LinkedHashMap<>());
        for (Map.Entry<String, Set<String>> entry : valuesByKey.entrySet()) {
            List<Map<String, String>> next = new ArrayList<>();
            for (Map<String, String> combo : combos) {
                for (String value : entry.getValue()) {
                    Map<String, String> extended = new LinkedHashMap<>(combo);
                    extended.put(entry.getKey(), value);
                    next.add(extended);
                }
            }
            if (next.size() > MAX_DISAGGREGATE_COMBOS) {
                throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "too many disaggregate combinations");
            }
            combos = next;
        }
        return combos;
    }
}
