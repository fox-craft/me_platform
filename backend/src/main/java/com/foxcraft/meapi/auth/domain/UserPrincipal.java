package com.foxcraft.meapi.auth.domain;

import com.fasterxml.jackson.annotation.JsonIgnore;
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
 * custom UserDetailsService. Spring Security will use the information
 * stored in the UserPrincipal object to perform authentication and authorization.
 * It is rebuilt from the database on every request (JwtAuthenticationFilter), so
 * role and access changes apply immediately.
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
    @JsonIgnore
    private String password;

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
        Set<String> permissions = EffectiveAccess.permissions(user);
        Set<String> roleNames = new TreeSet<>();
        if (user.getRoles() != null) {
            user.getRoles().forEach(role -> roleNames.add(role.getName()));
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
                .password(user.getPassword())
                .entityId(user.getEntity() == null ? null : user.getEntity().getId())
                .roleNames(roleNames)
                .permissions(permissions)
                .policy(EffectiveAccess.policy(user))
                .programIds(user.getProgramIds() == null ? Set.of() : Set.copyOf(user.getProgramIds()))
                .projectIds(user.getProjectIds() == null ? Set.of() : Set.copyOf(user.getProjectIds()))
                .authorities(authorities)
                .build();
    }

    @Override
    public Collection<? extends GrantedAuthority> getAuthorities() {
        return authorities;
    }

    @Override
    public String getPassword() {
        return password;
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
