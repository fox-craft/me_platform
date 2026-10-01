package com.foxcraft.meapi.corev2.model;

import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.lib.AbstractEntity;
import jakarta.persistence.Column;
import jakarta.persistence.Embedded;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.FetchType;
import jakarta.persistence.Index;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.JoinTable;
import jakarta.persistence.ManyToMany;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.Setter;
import org.hibernate.annotations.SQLDelete;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.LocalDate;
import java.util.HashSet;
import java.util.Set;

/**
 * A unit of project work with a budget. Project progress is the budget-weighted progress of its
 * activities; an activity's earned value (its budget × % done) is the expense its progress
 * justifies, compared against what was actually spent.
 */
@Entity(name = "V2Activity")
@Table(name = "activity", indexes = @Index(name = "ix_activity_project", columnList = "project_id"))
@SQLDelete(sql = "UPDATE activity SET deleted_date = CURRENT_TIMESTAMP, deleted = true WHERE id = ?")
@Getter
@Setter
public class Activity extends AbstractEntity {
    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "project_id")
    private Project project;

    private String code;

    @Column(nullable = false)
    private String name;

    @Column(columnDefinition = "text")
    private String description;

    /** Who leads the activity (free text). */
    private String lead;

    private LocalDate startDate;

    private LocalDate endDate;

    /** The initial (planned) budget, in the project's currency. */
    @Column(precision = 20, scale = 2)
    private BigDecimal budget;

    /** Actual expenses so far. */
    @Column(precision = 20, scale = 2)
    private BigDecimal spent;

    /** % done, 0-100. */
    @Column(precision = 5, scale = 2, nullable = false)
    private BigDecimal progress = BigDecimal.ZERO;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private ActivityStatus status = ActivityStatus.PLANNED;

    /** The platform users working on the activity. */
    @ManyToMany
    @JoinTable(name = "activity_staff", joinColumns = @JoinColumn(name = "activity_id"), inverseJoinColumns = @JoinColumn(name = "user_id"))
    private Set<User> assignedStaff = new HashSet<>();

    @Embedded
    private AdminAreas areas;

    /** The expense the progress justifies: budget × progress / 100. */
    public BigDecimal earnedValue() {
        if (budget == null)
            return null;
        return budget.multiply(progress).divide(BigDecimal.valueOf(100), 2, RoundingMode.HALF_UP);
    }

    /** Earned value − actual spend: negative means spending runs ahead of progress. */
    public BigDecimal costVariance() {
        BigDecimal earned = earnedValue();
        return earned == null || spent == null ? null : earned.subtract(spent);
    }
}
