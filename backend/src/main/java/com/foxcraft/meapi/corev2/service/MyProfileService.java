package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.auth.access.AccessScope;
import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.auth.access.PermissionCatalog;
import com.foxcraft.meapi.auth.access.PermissionMatcher;
import com.foxcraft.meapi.auth.domain.AppEntity;
import com.foxcraft.meapi.auth.domain.AppEntityType;
import com.foxcraft.meapi.auth.domain.Role;
import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.auth.domain.UserPrincipal;
import com.foxcraft.meapi.auth.repository.RoleRepository;
import com.foxcraft.meapi.auth.repository.UserRepository;
import com.foxcraft.meapi.auth.service.CurrentUserService;
import com.foxcraft.meapi.corev2.dto.response.MinimalRef;
import com.foxcraft.meapi.corev2.dto.response.MyProfileResponse;
import com.foxcraft.meapi.corev2.dto.response.MyProfileResponse.PermissionInfo;
import com.foxcraft.meapi.corev2.dto.response.MyProfileResponse.Place;
import com.foxcraft.meapi.corev2.dto.response.MyProfileResponse.Reach;
import com.foxcraft.meapi.corev2.dto.response.MyProfileResponse.RoleInfo;
import com.foxcraft.meapi.corev2.repository.ProgramRepository;
import com.foxcraft.meapi.corev2.repository.ProjectRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.List;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;
import java.util.stream.Collectors;

/**
 * The signed-in user's profile page. Roles and permissions are those of the current request (the
 * stored ones plus any the identity provider's token carries), so the page shows what the API
 * actually enforces.
 */
@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class MyProfileService {
    private final CurrentUserService currentUser;
    private final UserRepository users;
    private final RoleRepository roles;
    private final ProgramRepository programs;
    private final ProjectRepository projects;
    private final AccessService access;

    public MyProfileResponse profile() {
        UserPrincipal principal = currentUser.getUserPrincipal();
        if (principal == null) {
            throw new AccessDeniedException("Not signed in");
        }
        User user = users.findById(principal.getId()).orElseThrow(() -> new AccessDeniedException("Unknown user"));
        Placement placement = placement(user.getEntity());
        AccessScope scope = access.scope();

        return new MyProfileResponse(user.getId(), user.getEmail(), user.getFirstName(), user.getLastName(),
                user.getStatus() == null ? null : user.getStatus().name(),
                user.getIdentities() == null ? List.of() : user.getIdentities().stream()
                        .map(i -> i.getProvider().name()).sorted().toList(),
                user.getLastLogin(), user.getDateActivated(),
                placement.tenant(), placement.department(), placement.hierarchy(),
                roleInfos(principal.getRoleNames()),
                principal.getPermissions().contains(PermissionMatcher.ALL),
                permissionInfos(principal.getPermissions()),
                principal.getPolicy(),
                new Reach(scope.programIds() == null ? null : scope.programIds().size(),
                        scope.projectIds() == null ? null : scope.projectIds().size()),
                refs(user.getProgramIds(), true), refs(user.getProjectIds(), false));
    }

    private List<RoleInfo> roleInfos(Collection<String> names) {
        return names.stream().sorted().map(name -> roles.findRoleByName(name)
                .map(r -> new RoleInfo(r.getName(), r.getDisplayName(), r.getDescription(),
                        r.getDataScope() == null ? null : r.getDataScope().name()))
                // a role only the identity provider's token carries has no row here
                .orElseGet(() -> new RoleInfo(name, null, null, null))).toList();
    }

    /** The catalogue entries the user holds, wildcards expanded, grouped by category. */
    static List<PermissionInfo> permissionInfos(Set<String> held) {
        return PermissionCatalog.ENTRIES.stream().filter(e -> PermissionMatcher.has(held, e.code()))
                .map(e -> new PermissionInfo(e.code(), e.category(), e.description()))
                .sorted(Comparator.comparing(PermissionInfo::category).thenComparing(PermissionInfo::code))
                .toList();
    }

    private List<MinimalRef> refs(Collection<UUID> ids, boolean program) {
        if (ids == null || ids.isEmpty()) {
            return List.of();
        }
        List<MinimalRef> found = program
                ? programs.findAllById(ids).stream().map(p -> new MinimalRef(p.getId(), p.getCode(), p.getName())).toList()
                : projects.findAllById(ids).stream().map(p -> new MinimalRef(p.getId(), p.getCode(), p.getName())).toList();
        return found.stream().sorted(Comparator.comparing(MinimalRef::code, Comparator.nullsLast(String::compareTo)))
                .toList();
    }

    /** Where the user's entity sits: the organisation, the unit within it, and the path from the root. */
    record Placement(Place tenant, Place department, List<String> hierarchy) {
    }

    static Placement placement(AppEntity entity) {
        if (entity == null) {
            return new Placement(null, null, List.of());
        }
        List<AppEntity> chain = new ArrayList<>();
        for (AppEntity e = entity; e != null && chain.size() < 12; e = e.getParent()) {
            chain.add(e);
        }
        boolean unit = entity.getType() == AppEntityType.SERVICE_UNIT;
        AppEntity organisation = chain.stream().filter(e -> e.getType() != AppEntityType.SERVICE_UNIT).findFirst()
                .orElse(entity);
        List<String> path = new ArrayList<>(chain.stream().map(AppEntity::getName).filter(Objects::nonNull).toList());
        java.util.Collections.reverse(path);
        return new Placement(place(organisation), unit ? place(entity) : null, path);
    }

    private static Place place(AppEntity e) {
        return new Place(e.getId(), e.getName(), e.getAbbrev(), e.getType() == null ? null : e.getType().name(),
                e.getCountry());
    }
}
