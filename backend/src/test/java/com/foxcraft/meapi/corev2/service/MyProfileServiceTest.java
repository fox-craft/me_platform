package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.auth.access.PermissionCatalog;
import com.foxcraft.meapi.auth.domain.AppEntity;
import com.foxcraft.meapi.auth.domain.AppEntityType;
import com.foxcraft.meapi.corev2.dto.response.MyProfileResponse.PermissionInfo;
import com.foxcraft.meapi.corev2.service.MyProfileService.Placement;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Set;

import static org.assertj.core.api.Assertions.assertThat;

class MyProfileServiceTest {

    private static AppEntity entity(String name, AppEntityType type, AppEntity parent) {
        AppEntity e = new AppEntity();
        e.setName(name);
        e.setType(type);
        e.setParent(parent);
        return e;
    }

    @Test
    void aUserInAServiceUnitHasTheUnitAsDepartmentAndTheOrganisationAboveAsTenant() {
        AppEntity iita = entity("Amilen", AppEntityType.PARENT, null);
        AppEntity cdo = entity("Capacity Development Office", AppEntityType.SERVICE_UNIT, iita);

        Placement placement = MyProfileService.placement(cdo);

        assertThat(placement.tenant().name()).isEqualTo("Amilen");
        assertThat(placement.department().name()).isEqualTo("Capacity Development Office");
        assertThat(placement.hierarchy()).containsExactly("Amilen", "Capacity Development Office");
    }

    @Test
    void aUserDirectlyInAnOrganisationHasNoDepartment() {
        AppEntity iita = entity("Amilen", AppEntityType.PARENT, null);
        AppEntity partner = entity("Partner Co", AppEntityType.PARTNER, iita);

        Placement placement = MyProfileService.placement(partner);

        assertThat(placement.tenant().name()).isEqualTo("Partner Co");
        assertThat(placement.department()).isNull();
        assertThat(placement.hierarchy()).containsExactly("Amilen", "Partner Co");
    }

    @Test
    void aUserWithoutAnEntityHasNoPlacement() {
        Placement placement = MyProfileService.placement(null);
        assertThat(placement.tenant()).isNull();
        assertThat(placement.department()).isNull();
        assertThat(placement.hierarchy()).isEmpty();
    }

    @Test
    void permissionsExpandWildcardsAgainstTheCatalogue() {
        List<PermissionInfo> all = MyProfileService.permissionInfos(Set.of("*"));
        assertThat(all).hasSameSizeAs(PermissionCatalog.ENTRIES);

        List<PermissionInfo> forms = MyProfileService.permissionInfos(Set.of("forms:*", "dashboard:view"));
        assertThat(forms).extracting(PermissionInfo::code)
                .contains("forms:view", "forms:link", "forms:collect", "dashboard:view")
                .doesNotContain("formbuilder:access", "users:view");
        assertThat(forms).extracting(PermissionInfo::category).isSorted();
    }
}
