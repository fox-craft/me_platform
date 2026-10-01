package com.foxcraft.meapi.corev2.model;

import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.lib.AbstractEntity;
import jakarta.persistence.Column;
import jakarta.persistence.Embedded;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.Setter;
import org.hibernate.annotations.NotFound;
import org.hibernate.annotations.NotFoundAction;
import org.hibernate.annotations.SQLDelete;

import java.math.BigDecimal;
import java.util.UUID;

@Entity(name = "V2Program")
@Table(name = "program")
@SQLDelete(sql = "UPDATE program SET deleted_date = CURRENT_TIMESTAMP, deleted = true WHERE id = ?")
@Getter
@Setter
public class Program extends AbstractEntity {
    @Column(nullable = false)
    private String code;

    @Column(nullable = false)
    private String name;

    @Column(columnDefinition = "text")
    private String summary;

    /** The tenant (auth AppEntity) that owns the program; null counts as the root tenant. */
    @Column(name = "owner_entity_id")
    private UUID ownerEntityId;

    /** ISO 4217 code of `budget`, e.g. USD. */
    @Column(length = 3)
    private String currency;

    /** The program runs from the start of startYear to the end of endYear. */
    private Integer startYear;

    private Integer endYear;

    /** The program's total grant value, in `currency`; when null its projects' budgets are summed instead. */
    @Column(precision = 20, scale = 2)
    private BigDecimal budget;

    @Enumerated(EnumType.STRING)
    private ProjectStatus status;

    /** The platform user leading the program; a deleted user reads as none. */
    @ManyToOne
    @JoinColumn(name = "manager_id")
    @NotFound(action = NotFoundAction.IGNORE)
    private User manager;

    /** Where the program works; when empty its projects' areas are used instead. */
    @Embedded
    private AdminAreas areas;
}
