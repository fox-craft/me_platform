package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.auth.access.AccessScope;
import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.corev2.dto.request.OutcomeFilter;
import com.foxcraft.meapi.corev2.dto.response.FilterOptionsResponse;
import com.foxcraft.meapi.corev2.dto.response.KpiMetricResponse;
import com.foxcraft.meapi.corev2.model.Kpi;
import com.foxcraft.meapi.corev2.model.KpiOutcome;
import com.foxcraft.meapi.corev2.repository.CoreV2Specifications;
import com.foxcraft.meapi.corev2.repository.KpiOutcomeRepository;
import com.foxcraft.meapi.corev2.repository.KpiRepository;
import jakarta.persistence.EntityManager;
import jakarta.persistence.Tuple;
import jakarta.persistence.criteria.CriteriaBuilder;
import jakarta.persistence.criteria.CriteriaQuery;
import jakarta.persistence.criteria.Join;
import jakarta.persistence.criteria.Root;
import jakarta.persistence.criteria.Selection;
import lombok.RequiredArgsConstructor;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import com.foxcraft.meapi.corev2.model.AggregationMethod;
import java.util.Map;
import java.util.Objects;
import java.util.TreeMap;
import java.util.TreeSet;
import java.util.UUID;
import java.util.function.Function;
import java.util.stream.Collectors;

/**
 * One value per KPI over the filtered outcomes, combined by the KPI's aggregation method:
 * - SUM, COUNT, DISTINCT_COUNT: sum. Distinct counts can't be re-deduplicated from stored
 *   outcomes, so a person counted by two projects is counted twice.
 * - AVERAGE, WEIGHTED_AVERAGE, PERCENTAGE, RATIO and LATEST: as TrendService#aggregate combines
 *   rows (numerators over denominators where the rows have them; LATEST takes the most recent
 *   period and adds its rows, or averages them for a KPI measured in %).
 * Only total rows are aggregated unless the filter names a disaggregate, which then must
 * match exactly, so breakdown rows never add to totals.
 * Only outcomes within the caller's access scope are aggregated.
 */
@Service("v2DashboardService")
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class DashboardService {
    private final EntityManager entityManager;
    private final KpiRepository kpiRepository;
    private final KpiOutcomeRepository outcomeRepository;
    private final AccessService access;

    public List<KpiMetricResponse> metrics(OutcomeFilter filter) {
        Specification<KpiOutcome> spec = CoreV2Specifications.outcomes(filter, true)
                .and(CoreV2Specifications.visibleOutcomes(access.scope()));

        CriteriaBuilder cb = entityManager.getCriteriaBuilder();
        CriteriaQuery<Tuple> query = cb.createTupleQuery();
        Root<KpiOutcome> root = query.from(KpiOutcome.class);
        Join<KpiOutcome, Kpi> kpi = root.join("kpi");
        query.select(cb.tuple(
                kpi.get("id").alias("kpiId"),
                cb.sum(root.<BigDecimal>get("value")).alias("sum"),
                cb.avg(root.<BigDecimal>get("value")).alias("avg"),
                cb.avg(root.get("trend").<Double>get("progress")).alias("progress"),
                cb.avg(root.get("trend").<Double>get("variance")).alias("variance"),
                cb.count(root).alias("count")))
                .where(spec.toPredicate(root, query, cb))
                .groupBy(kpi.get("id"));
        List<Tuple> rows = entityManager.createQuery(query).getResultList();

        Map<UUID, Kpi> kpis = kpiRepository.findAllById(rows.stream().map(r -> r.get("kpiId", UUID.class)).toList())
                .stream().collect(Collectors.toMap(Kpi::getId, Function.identity()));

        List<KpiMetricResponse> metrics = new ArrayList<>();
        for (Tuple row : rows) {
            Kpi k = kpis.get(row.get("kpiId", UUID.class));
            BigDecimal value = switch (k.getAggregationMethod()) {
                case SUM, COUNT, DISTINCT_COUNT -> row.get("sum", BigDecimal.class);
                default -> combinedValue(spec, k);
            };
            metrics.add(new KpiMetricResponse(k.getId(), k.getCode(), k.getName(), k.getUnit(),
                    k.getAggregationMethod(), value, round(row.get("progress", Double.class)),
                    round(row.get("variance", Double.class)), row.get("count", Long.class)));
        }
        metrics.sort(Comparator.comparing(KpiMetricResponse::kpiCode, CoreV2Codes.NATURAL_ORDER));
        return metrics;
    }

    /**
     * What the caller's outcomes (within the filter's programs/projects) can be filtered by.
     * Roles limited to aggregates get no admin1 areas, and with the usual row rules no
     * disaggregates (nor those of sensitive KPIs without data:sensitive:view).
     */
    public FilterOptionsResponse filterOptions(OutcomeFilter filter) {
        AccessScope scope = access.scope();
        OutcomeFilter within = new OutcomeFilter(null, null, filter.programId(), filter.projectId(), null, null, null,
                null, null, null, null, null, null, null);
        Specification<KpiOutcome> spec = CoreV2Specifications.outcomes(within)
                .and(CoreV2Specifications.visibleOutcomes(scope));
        boolean aggregatesOnly = scope.policy().aggregatesOnly();

        List<Integer> years = distinct(spec, root -> List.of(root.get("period").get("year"))).stream()
                .map(t -> t.get(0, Integer.class)).filter(Objects::nonNull)
                .sorted(Comparator.reverseOrder()).toList();

        List<FilterOptionsResponse.Area> areas = distinct(spec, root -> List.of(root.get("admin").get("admin0En"),
                root.get("admin").get("region"), root.get("admin").get("admin1En"))).stream()
                .map(t -> new FilterOptionsResponse.Area(t.get(0, String.class), t.get(1, String.class),
                        aggregatesOnly ? null : t.get(2, String.class)))
                .filter(a -> a.admin0En() != null || a.region() != null || a.admin1En() != null)
                .distinct().toList();

        Map<String, TreeSet<String>> values = new TreeMap<>();
        for (Tuple row : distinct(spec.and(CoreV2Specifications.breakdownRows()),
                root -> List.of(root.get("disaggregate")))) {
            if (row.get(0) instanceof Map<?, ?> disaggregate) {
                disaggregate.forEach((k, v) -> values.computeIfAbsent(String.valueOf(k), x -> new TreeSet<>())
                        .add(String.valueOf(v)));
            }
        }
        Map<String, List<String>> disaggregates = new TreeMap<>();
        values.forEach((k, v) -> disaggregates.put(k, List.copyOf(v)));
        return new FilterOptionsResponse(years, areas, disaggregates);
    }

    /** The distinct combinations of some columns over the outcomes matching the spec. */
    private List<Tuple> distinct(Specification<KpiOutcome> spec,
            Function<Root<KpiOutcome>, List<Selection<?>>> columns) {
        CriteriaBuilder cb = entityManager.getCriteriaBuilder();
        CriteriaQuery<Tuple> query = cb.createTupleQuery();
        Root<KpiOutcome> root = query.from(KpiOutcome.class);
        query.select(cb.tuple(columns.apply(root).toArray(new Selection<?>[0]))).distinct(true)
                .where(spec.toPredicate(root, query, cb));
        return entityManager.createQuery(query).getResultList();
    }

    /** One KPI's value for the methods that can't be a plain sum. */
    private BigDecimal combinedValue(Specification<KpiOutcome> spec, Kpi kpi) {
        Specification<KpiOutcome> forKpi = spec.and((root, q, cb) -> cb.equal(root.get("kpi").get("id"), kpi.getId()));
        List<KpiOutcome> outcomes = outcomeRepository.findAll(forKpi).stream()
                .filter(o -> o.getValue() != null).toList();
        if (kpi.getAggregationMethod() == AggregationMethod.LATEST) {
            var latest = outcomes.stream().map(KpiOutcome::getPeriod).max(TrendCalculator.PERIOD_ORDER).orElse(null);
            outcomes = outcomes.stream().filter(o -> Objects.equals(o.getPeriod(), latest)).toList();
        }
        // every row at one position: the latest period is already chosen, the rest have no time order
        List<TrendService.PeriodSum> rows = outcomes.stream().map(o -> {
            boolean ratio = o.getNumerator() != null && o.getDenominator() != null;
            return new TrendService.PeriodSum(0, null, null, o.getValue(), 1, o.getNumerator(), o.getDenominator(),
                    ratio ? 1 : 0);
        }).toList();
        return TrendService.aggregate(kpi.getAggregationMethod(), TrendService.measuredInPercent(kpi.getUnit()), rows);
    }

    private static BigDecimal toDecimal(Double value) {
        return value == null ? null : BigDecimal.valueOf(value).setScale(4, RoundingMode.HALF_UP);
    }

    private static Double round(Double value) {
        return value == null ? null : BigDecimal.valueOf(value).setScale(2, RoundingMode.HALF_UP).doubleValue();
    }
}
