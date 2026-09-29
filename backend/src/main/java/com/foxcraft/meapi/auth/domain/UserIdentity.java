package com.foxcraft.meapi.auth.domain;

import com.foxcraft.meapi.lib.AbstractEntity;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.FetchType;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import jakarta.persistence.UniqueConstraint;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.LocalDateTime;

/**
 * One way a user signs in. subject is the provider's stable user id (Google "sub",
 * Entra "oid"); it is null for PASSWORD and for SSO providers an admin invited the
 * user with but that haven't been used yet (filled on the first sign-in).
 */
@Entity
@Table(name = "app_user_identity", uniqueConstraints = @UniqueConstraint(columnNames = { "provider", "subject" }))
@NoArgsConstructor
@Getter
@Setter
public class UserIdentity extends AbstractEntity {
    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "user_id")
    private User user;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private AuthProvider provider;

    private String subject;

    /** The email the provider reported, for audit. */
    private String email;

    private LocalDateTime linkedDate;

    private LocalDateTime lastLoginDate;

    public UserIdentity(User user, AuthProvider provider, String subject, String email) {
        this.user = user;
        this.provider = provider;
        this.subject = subject;
        this.email = email;
        this.linkedDate = subject == null && provider != AuthProvider.PASSWORD ? null : LocalDateTime.now();
    }
}
