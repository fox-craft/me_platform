package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.auth.access.AccessPolicy;
import com.foxcraft.meapi.auth.access.AccessScope;
import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.auth.domain.DataScope;
import com.foxcraft.meapi.corev2.dto.request.OutcomeFilter;
import com.foxcraft.meapi.corev2.dto.response.SubmissionProgramCount;
import com.foxcraft.meapi.corev2.repository.SubmissionGeoRepository;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.security.access.AccessDeniedException;

import java.util.List;
import java.util.Set;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

/** The map legend's counts follow the same filter and access rules as the map's points. */
class SubmissionLegendTest {
    private final SubmissionGeoRepository repository = mock(SubmissionGeoRepository.class);
    private final AccessService access = mock(AccessService.class);
    private final SubmissionService service = new SubmissionService(repository, access);

    private static AccessScope scope(AccessPolicy policy, Set<UUID> projects) {
        return new AccessScope("user@example.org", null, Set.of("dashboard:map:view"), policy, null, projects, null, null);
    }

    @Test
    void theCountsUseTheMapsFilterAndTheCallersProjects() {
        UUID visible = UUID.randomUUID();
        UUID program = UUID.randomUUID();
        when(access.scope()).thenReturn(scope(new AccessPolicy(DataScope.PROJECT, false, true, false), Set.of(visible)));
        List<SubmissionProgramCount> counts = List.of(new SubmissionProgramCount(program, "NUTHE", 3),
                new SubmissionProgramCount(null, null, 1));
        when(repository.programCounts(any())).thenReturn(counts);

        OutcomeFilter filter = new OutcomeFilter(null, null, List.of(program), null, List.of(2026), null, null,
                List.of("Nigeria"), null, null, null, null, null, null);
        assertThat(service.programCounts(filter)).isEqualTo(counts);

        ArgumentCaptor<SubmissionGeoRepository.Filter> used = ArgumentCaptor.forClass(SubmissionGeoRepository.Filter.class);
        verify(repository).programCounts(used.capture());
        assertThat(used.getValue().programIds()).containsExactly(program);
        assertThat(used.getValue().years()).containsExactly(2026);
        assertThat(used.getValue().admin0En()).containsExactly("Nigeria");
        assertThat(used.getValue().visibleProjects()).containsExactly(visible);
        assertThat(used.getValue().donorKpisOnly()).isTrue();
    }

    @Test
    void roleLimitedToTotalsGetNoCountsBecauseTheyGetNoPoints() {
        when(access.scope()).thenReturn(scope(new AccessPolicy(DataScope.TENANT, false, false, true), null));
        assertThatThrownBy(() -> service.programCounts(OutcomeFilter.NONE)).isInstanceOf(AccessDeniedException.class);
        verifyNoInteractions(repository);
    }
}
