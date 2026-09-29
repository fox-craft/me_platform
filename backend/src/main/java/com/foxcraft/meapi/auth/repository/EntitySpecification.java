package com.foxcraft.meapi.auth.repository;

import jakarta.persistence.criteria.Predicate;
import org.springframework.data.jpa.domain.Specification;

import com.foxcraft.meapi.auth.dto.request.EntityFilter;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.UUID;

public class EntitySpecification {

    /** Filters, within the given tenants (null for all). */
    public static <T> Specification<T> filter(EntityFilter filters, Set<UUID> tenantIds) {

        return (root, query, cb) -> {

            List<Predicate> predicates = new ArrayList<>();

            if (filters.entityType() != null)
                predicates.add(cb.equal(root.get("type"), filters.entityType()));
            if (tenantIds != null)
                predicates.add(tenantIds.isEmpty() ? cb.disjunction() : root.get("id").in(tenantIds));

            return cb.and(predicates.toArray(new Predicate[0]));
        };
    }
}
