package com.foxcraft.meapi.corev2.repository;

import com.foxcraft.meapi.auth.access.AccessScope;
import com.foxcraft.meapi.corev2.dto.request.OutcomeFilter;
import com.foxcraft.meapi.corev2.dto.request.ProgramKpiFilter;
import com.foxcraft.meapi.corev2.dto.request.ProjectKpiFilter;
import com.foxcraft.meapi.corev2.dto.request.TargetBaselineFilter;
import com.foxcraft.meapi.corev2.model.KpiMeasurement;
import com.foxcraft.meapi.corev2.model.KpiOutcome;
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
            Map<String, String> pairs = parseDisaggregate(f.disaggregate());
            if (exactDisaggregate) {
                p.add(disaggregateEquals(root, cb, pairs));
            } else if (!pairs.isEmpty()) {
                p.add(disaggregateContains(root, cb, pairs));
            }
            if (f.status() != null)
                p.add(cb.equal(root.get("status"), f.status()));
            if (f.onTrack() != null)
                p.add(cb.equal(root.get("onTrack"), f.onTrack()));
            if (f.datasetId() != null)
                p.add(cb.equal(root.get("datasetId"), f.datasetId()));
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
            p.add(disaggregateEquals(root, cb, parseDisaggregate(f.disaggregate())));
            return cb.and(p.toArray(new Predicate[0]));
        };
    }

    public static Specification<KpiTargetBaseline> targetBaselines(TargetBaselineFilter f) {
        return (root, query, cb) -> {
            List<Predicate> p = new ArrayList<>();
            addDimensions(p, root, cb, f.kpiId(), f.kpiCode(), f.programId(), f.projectId(), f.year(), f.quarter(),
                    f.month(), f.admin0En(), f.region(), f.admin1En());
            Map<String, String> pairs = parseDisaggregate(f.disaggregate());
            if (!pairs.isEmpty())
                p.add(disaggregateContains(root, cb, pairs));
            if (f.type() != null)
                p.add(cb.equal(root.get("type"), f.type()));
            return cb.and(p.toArray(new Predicate[0]));
        };
    }

    // ---- access scoping: AND-ed into every read so callers only see their tenant's/program's/project's data ----

    /**
     * Outcome rows the caller may see: by project/program scope, then the role's privacy
     * restrictions (approved only, donor-relevant KPIs only, total rows only).
     */
    public static Specification<KpiOutcome> visibleOutcomes(AccessScope scope) {
        Specification<KpiOutcome> spec = visibleMeasurements(scope);
        return (root, query, cb) -> {
            Predicate p = spec.toPredicate(root, query, cb);
            if (scope.policy().publishedOnly()) {
                p = cb.and(p, cb.isNotNull(root.get("approvedDate")));
            }
            return p;
        };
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
            UUID kpiId, String kpiCode, UUID programId, UUID projectId, Integer year, Quarter quarter,
            Integer month, String admin0En, String region, String admin1En) {
        if (kpiId != null)
            p.add(cb.equal(root.get("kpi").get("id"), kpiId));
        if (kpiCode != null)
            p.add(cb.equal(cb.lower(root.get("kpi").get("code")), kpiCode.toLowerCase()));
        if (programId != null)
            p.add(cb.equal(root.get("program").get("id"), programId));
        if (projectId != null)
            p.add(cb.equal(root.get("project").get("id"), projectId));
        if (year != null)
            p.add(cb.equal(root.get("period").get("year"), year));
        if (quarter != null)
            p.add(cb.equal(root.get("period").get("quarter"), quarter));
        if (month != null)
            p.add(cb.equal(root.get("period").get("month"), month));
        if (admin0En != null)
            p.add(cb.equal(cb.lower(root.get("admin").get("admin0En")), admin0En.toLowerCase()));
        if (region != null)
            p.add(cb.equal(cb.lower(root.get("admin").get("region")), region.toLowerCase()));
        if (admin1En != null)
            p.add(cb.equal(cb.lower(root.get("admin").get("admin1En")), admin1En.toLowerCase()));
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
}
