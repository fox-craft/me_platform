package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.auth.access.AccessPolicy;
import com.foxcraft.meapi.auth.access.AccessScope;
import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.auth.domain.DataScope;
import com.foxcraft.meapi.corev2.mapper.CoreV2Mapper;
import com.foxcraft.meapi.corev2.repository.DataLogGeoRepository;
import com.foxcraft.meapi.corev2.repository.DataLogRepository;
import org.junit.jupiter.api.Test;
import org.springframework.security.access.AccessDeniedException;

import java.util.Set;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyBoolean;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

class DataLogPrivacyTest {
    private final DataLogGeoRepository geometries = mock(DataLogGeoRepository.class);
    private final AccessService access = mock(AccessService.class);
    private final DataLogService logs = new DataLogService(mock(DataLogRepository.class), geometries,
            mock(ProjectService.class), mock(ProgramService.class), mock(CoreV2Mapper.class), access);
    private final UUID project = UUID.randomUUID();

    @Test
    void aggregateOnlyUsersCannotReadIndividualLocationsEvenWithSensitivePermission() {
        scope(true, true);

        assertThatThrownBy(() -> logs.geoJson(null, null, null, true, null))
                .isInstanceOf(AccessDeniedException.class);
        assertThatThrownBy(() -> logs.tile(0, 0, 0, null, null, null, true))
                .isInstanceOf(AccessDeniedException.class);
        verifyNoInteractions(geometries);
    }

    @Test
    void dashboardAccessAloneDoesNotExposeIndividualLocations() {
        scope(false, false);

        assertThatThrownBy(() -> logs.geoJson(null, null, null, true, null))
                .isInstanceOf(AccessDeniedException.class);
        assertThatThrownBy(() -> logs.tile(0, 0, 0, null, null, null, true))
                .isInstanceOf(AccessDeniedException.class);
        verifyNoInteractions(geometries);
    }

    @Test
    void authorizedUsersKeepTheirProjectScopeInBothFormats() {
        scope(false, true);
        byte[] tile = new byte[] { 1, 2 };
        when(geometries.tile(anyInt(), anyInt(), anyInt(), any(), any(), any(), anyBoolean(), any()))
                .thenReturn(tile);
        when(geometries.geoJson(any(), any(), any(), anyBoolean(), any(), any())).thenReturn("geojson");

        assertThat(logs.tile(0, 0, 0, null, null, null, true)).isEqualTo(tile);
        assertThat(logs.geoJson(null, null, null, true, null)).isEqualTo("geojson");
        verify(geometries).tile(0, 0, 0, null, null, null, true, Set.of(project));
        verify(geometries).geoJson(null, null, null, true, null, Set.of(project));
    }

    private void scope(boolean aggregateOnly, boolean sensitive) {
        when(access.scope()).thenReturn(new AccessScope("user@iita.org", UUID.randomUUID(),
                sensitive ? Set.of("dashboard:view", "data:sensitive:view") : Set.of("dashboard:view"),
                new AccessPolicy(DataScope.PROJECT, false, false, aggregateOnly),
                Set.of(), Set.of(project), Set.of(), Set.of()));
    }
}
