package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.corev2.dto.request.OutcomeFilter;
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
import lombok.RequiredArgsConstructor;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;
import java.util.function.Function;
import java.util.stream.Collectors;

/**
 * One value per KPI over the filtered outcomes, combined by the KPI's aggregation method:
 * - SUM, COUNT, DISTINCT_COUNT: sum. Distinct counts can't be re-deduplicated from stored
 *   outcomes, so a person counted by two projects is counted twice.
 * - AVERAGE, WEIGHTED_AVERAGE, PERCENTAGE, RATIO: mean (outcomes carry no weights).
 * - LATEST: mean of the outcomes in the most recent period.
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
                case LATEST -> latestValue(spec, k.getId());
                default -> toDecimal(row.get("avg", Double.class));
            };
            metrics.add(new KpiMetricResponse(k.getId(), k.getCode(), k.getName(), k.getUnit(),
                    k.getAggregationMethod(), value, round(row.get("progress", Double.class)),
                    round(row.get("variance", Double.class)), row.get("count", Long.class)));
        }
        metrics.sort(Comparator.comparing(KpiMetricResponse::kpiCode, CoreV2Codes.NATURAL_ORDER));
        return metrics;
    }

    private BigDecimal latestValue(Specification<KpiOutcome> spec, UUID kpiId) {
        Specification<KpiOutcome> forKpi = spec.and((root, q, cb) -> cb.equal(root.get("kpi").get("id"), kpiId));
        List<KpiOutcome> outcomes = outcomeRepository.findAll(forKpi);
        return outcomes.stream().map(KpiOutcome::getPeriod).max(TrendCalculator.PERIOD_ORDER)
                .map(latest -> outcomes.stream()
                        .filter(o -> Objects.equals(o.getPeriod(), latest) && o.getValue() != null)
                        .mapToDouble(o -> o.getValue().doubleValue()).average())
                .filter(avg -> avg.isPresent())
                .map(avg -> toDecimal(avg.getAsDouble()))
                .orElse(null);
    }

    private static BigDecimal toDecimal(Double value) {
        return value == null ? null : BigDecimal.valueOf(value).setScale(4, RoundingMode.HALF_UP);
    }

    private static Double round(Double value) {
        return value == null ? null : BigDecimal.valueOf(value).setScale(2, RoundingMode.HALF_UP).doubleValue();
    }
}
