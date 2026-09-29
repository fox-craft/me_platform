package com.foxcraft.meapi.auth.domain;

import com.fasterxml.jackson.annotation.JsonIgnore;
import com.foxcraft.meapi.lib.AbstractEntity;

import jakarta.persistence.CascadeType;
import jakarta.persistence.CollectionTable;
import jakarta.persistence.Column;
import jakarta.persistence.ElementCollection;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.FetchType;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.JoinTable;
import jakarta.persistence.ManyToMany;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.OneToMany;
import jakarta.persistence.Table;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.Size;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;
import lombok.ToString;
import org.hibernate.annotations.Fetch;
import org.hibernate.annotations.FetchMode;
import org.hibernate.annotations.NaturalId;

import static com.foxcraft.meapi.auth.domain.Status.ACTIVE;

import java.time.LocalDateTime;
import java.util.HashSet;
import java.util.Optional;
import java.util.Set;
import java.util.TreeSet;
import java.util.UUID;

@Entity
@Table(name = "app_user")
@NoArgsConstructor
@AllArgsConstructor
@Builder
@Getter
@Setter
public class User extends AbstractEntity {
    @NaturalId
    @NotBlank
    @Size(max = 60)
    @Email(message = "Please provide a valid e-mail")
    @NotEmpty(message = "Email field cannot be empty")
    private String email;

    @NotBlank
    @Size(max = 100)
    @ToString.Exclude
    @JsonIgnore
    private String password;

    @Column(name = "status")
    @Enumerated(EnumType.STRING)
    private Status status;

    @Column(name = "first_name", nullable = false)
    private String firstName;
    @Column(name = "last_name", nullable = false)
    private String lastName;

    @ManyToMany(fetch = FetchType.EAGER)
    @JoinTable(name = "app_user_role", joinColumns = @JoinColumn(name = "user_id"), inverseJoinColumns = @JoinColumn(name = "role_id"))
    private Set<Role> roles;

    @Column(name = "last_login")
    private LocalDateTime lastLogin;

    @Column(name = "date_activated")
    private LocalDateTime dateActivated;

    @Column(name = "date_deactivated")
    private LocalDateTime dateDeactivated;

    @Column(name = "set_password")
    private boolean setPassword = true;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "entity_id")
    private AppEntity entity;

    // ---- access overrides: on top of the roles' defaults, set by an admin ----
    // Loaded with the user on every request (JwtAuthenticationFilter); separate selects
    // rather than joins, so the eager sets don't multiply into one cartesian row set.

    @Builder.Default
    @ManyToMany(fetch = FetchType.EAGER)
    @Fetch(FetchMode.SELECT)
    @JoinTable(name = "app_user_permission_grant", joinColumns = @JoinColumn(name = "user_id"), inverseJoinColumns = @JoinColumn(name = "permission_id"))
    private Set<Permission> grantedPermissions = new HashSet<>();

    @Builder.Default
    @ManyToMany(fetch = FetchType.EAGER)
    @Fetch(FetchMode.SELECT)
    @JoinTable(name = "app_user_permission_revoke", joinColumns = @JoinColumn(name = "user_id"), inverseJoinColumns = @JoinColumn(name = "permission_id"))
    private Set<Permission> revokedPermissions = new HashSet<>();

    /** Overrides the widest scope of the user's roles when set. */
    @Enumerated(EnumType.STRING)
    private DataScope dataScope;

    /** Overrides the roles' privacy restrictions when set. */
    private Boolean publishedOnly;
    private Boolean donorKpisOnly;
    private Boolean aggregatesOnly;

    /** "Own program" assignments (corev2 program ids), used by PROGRAM scope. */
    @Builder.Default
    @ElementCollection(fetch = FetchType.EAGER)
    @Fetch(FetchMode.SELECT)
    @CollectionTable(name = "app_user_program", joinColumns = @JoinColumn(name = "user_id"))
    @Column(name = "program_id")
    private Set<UUID> programIds = new HashSet<>();

    /** "Own project" assignments (corev2 project ids), used by PROJECT scope. */
    @Builder.Default
    @ElementCollection(fetch = FetchType.EAGER)
    @Fetch(FetchMode.SELECT)
    @CollectionTable(name = "app_user_project", joinColumns = @JoinColumn(name = "user_id"))
    @Column(name = "project_id")
    private Set<UUID> projectIds = new HashSet<>();

    // ---- sign-in providers: one email, several ways in (password, Google, Entra, OTP) ----

    @Builder.Default
    @OneToMany(mappedBy = "user", cascade = CascadeType.ALL, orphanRemoval = true, fetch = FetchType.EAGER)
    @Fetch(FetchMode.SELECT)
    private Set<UserIdentity> identities = new HashSet<>();

    /** Profile picture, from the SSO provider when not set. */
    private String imageUrl;

    public Optional<UserIdentity> identity(AuthProvider provider) {
        return identities == null ? Optional.empty()
                : identities.stream().filter(i -> i.getProvider() == provider).findFirst();
    }

    public boolean hasProvider(AuthProvider provider) {
        return identity(provider).isPresent();
    }

    /** Adds the provider if the user doesn't have it yet; returns the (existing or new) identity. */
    public UserIdentity addIdentity(AuthProvider provider, String subject, String providerEmail) {
        if (identities == null) {
            identities = new HashSet<>();
        }
        return identity(provider).orElseGet(() -> {
            UserIdentity identity = new UserIdentity(this, provider, subject, providerEmail);
            identities.add(identity);
            return identity;
        });
    }

    public Set<AuthProvider> getAuthProviders() {
        Set<AuthProvider> providers = new TreeSet<>();
        if (identities != null) {
            identities.forEach(i -> providers.add(i.getProvider()));
        }
        return providers;
    }

    public void activate() {
        this.setStatus(ACTIVE);
        this.setDateActivated(LocalDateTime.now());
        this.setSetPassword(false);
    }

    public void deactivate() {
        this.setStatus(Status.DEACTIVATED);
        this.setDateDeactivated(LocalDateTime.now());
    }

    public boolean isEnabled() {
        return ACTIVE.equals(status);
    }
}
