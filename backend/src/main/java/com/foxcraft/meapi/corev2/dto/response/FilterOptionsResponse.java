package com.foxcraft.meapi.corev2.dto.response;

import java.util.List;
import java.util.Map;

/**
 * What the outcomes the caller can see can be filtered by: the years, admin areas and
 * disaggregates that occur in them.
 *
 * @param areas         distinct country / region / admin1 combinations, so the lower levels can
 *                      be narrowed to the chosen countries
 * @param disaggregates values per disaggregate key, e.g. sex -> [female, male]
 */
public record FilterOptionsResponse(List<Integer> years, List<Area> areas, Map<String, List<String>> disaggregates) {

    public record Area(String admin0En, String region, String admin1En) {
    }
}
