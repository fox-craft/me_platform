package com.foxcraft.meapi.auth.domain;

import com.foxcraft.meapi.auth.access.AccessPolicy;
import com.foxcraft.meapi.auth.access.EffectiveAccess;

import lombok.Builder;
import lombok.Getter;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.userdetails.UserDetails;

import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import java.util.Objects;
import java.util.Set;
import java.util.TreeSet;
import java.util.UUID;

/**
 * This is the custom UserDetails class.
 * This is the class whose instances will be returned from our
 * The signed-in user as the API sees them: the identity comes from the Keycloak token, the
 * access (roles, permissions, scope, tenant) from the database. Rebuilt on every request
 * (auth/sso/KeycloakJwtAuthenticationConverter), so role and access changes apply immediately.
 */
@Getter
@Builder
public class UserPrincipal implements UserDetails {
    private UUID id;
    private boolean enabled;
    private String email;

    private String authKey;
    private String firstName;
    private String lastName;

    /** The user's tenant (AppEntity id). */
    private UUID entityId;
    private Set<String> roleNames;
    /** Effective permission codes, wildcards included ("*", "ns:*"). */
    private Set<String> permissions;
    private AccessPolicy policy;
    private Set<UUID> programIds;
    private Set<UUID> projectIds;

    private Collection<? extends GrantedAuthority> authorities;

    public static UserPrincipal create(User user) {
        return create(user, user.getRoles());
    }

    /**
     * With roles in place of the user's stored ones: the stored roles plus those the Keycloak
     * token carries (e.g. harvested from an organisation's identity provider).
     */
    public static UserPrincipal create(User user, Set<Role> roles) {
        User withRoles = User.builder().roles(roles).grantedPermissions(user.getGrantedPermissions())
                .revokedPermissions(user.getRevokedPermissions()).dataScope(user.getDataScope())
                .publishedOnly(user.getPublishedOnly()).donorKpisOnly(user.getDonorKpisOnly())
                .aggregatesOnly(user.getAggregatesOnly()).build();
        Set<String> permissions = EffectiveAccess.permissions(withRoles);
        Set<String> roleNames = new TreeSet<>();
        if (roles != null) {
            roles.forEach(role -> roleNames.add(role.getName()));
        }

        List<GrantedAuthority> authorities = new ArrayList<>();
        roleNames.forEach(name -> authorities.add(new SimpleGrantedAuthority("ROLE_" + name)));
        permissions.forEach(code -> authorities.add(new SimpleGrantedAuthority(code)));

        return UserPrincipal.builder()
                .id(user.getId())
                .firstName(user.getFirstName())
                .lastName(user.getLastName())
                .enabled(user.isEnabled())
                .email(user.getEmail())
                .entityId(user.getEntity() == null ? null : user.getEntity().getId())
                .roleNames(roleNames)
                .permissions(permissions)
                .policy(EffectiveAccess.policy(withRoles))
                .programIds(user.getProgramIds() == null ? Set.of() : Set.copyOf(user.getProgramIds()))
                .projectIds(user.getProjectIds() == null ? Set.of() : Set.copyOf(user.getProjectIds()))
                .authorities(authorities)
                .build();
    }

    @Override
    public Collection<? extends GrantedAuthority> getAuthorities() {
        return authorities;
    }

    /** Passwords live in Keycloak. */
    @Override
    public String getPassword() {
        return null;
    }

    @Override
    public String getUsername() {
        return email;
    }

    @Override
    public boolean isAccountNonExpired() {
        return true;
    }

    @Override
    public boolean isAccountNonLocked() {
        return true;
    }

    @Override
    public boolean isCredentialsNonExpired() {
        return true;
    }

    @Override
    public boolean isEnabled() {
        return enabled;
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (o == null || getClass() != o.getClass()) return false;
        UserPrincipal that = (UserPrincipal) o;
        return Objects.equals(id, that.id);
    }

    @Override
    public int hashCode() {
        return Objects.hash(id);
    }
}
