package com.foxcraft.meapi.corev2.model;

import com.foxcraft.meapi.auth.domain.User;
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
import lombok.Setter;

/**
 * A user assigned to fill in a project form as a data collector (enumerator). KPI gives each
 * one a data collector of their own: its token, inside the links, authenticates their
 * submissions (KPI doesn't accept the browser's SSO session for submissions), and KPI records
 * the collector's name with each submission. kpiCollectorUid and the links are set by
 * KoboCollectorProvisioner once KPI has created it.
 */
@Entity
@Table(name = "form_collector", uniqueConstraints = @UniqueConstraint(columnNames = { "form_id", "user_id" }))
@Getter
@Setter
public class FormCollector extends AbstractEntity {
    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "form_id")
    private ProjectForm form;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "user_id")
    private User user;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private CollectorStatus status = CollectorStatus.PENDING;

    /** The KPI data collector's uid. */
    private String kpiCollectorUid;

    /** The personal Enketo web form link (works offline once opened). */
    @Column(columnDefinition = "text")
    private String enketoUrl;

    /** The KoboCollect server URL (the token authenticates; no username or password). */
    @Column(columnDefinition = "text")
    private String collectUrl;

    @Column(columnDefinition = "text")
    private String lastError;

    /** The Enketo link last emailed to the collector; a different current link means they need a new email. */
    @Column(columnDefinition = "text")
    private String emailedEnketoUrl;

    private java.time.LocalDateTime linkEmailedAt;
}
