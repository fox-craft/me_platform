package com.foxcraft.meapi.config;

import org.mapstruct.MapperConfig;
import org.mapstruct.Mapping;
import org.mapstruct.InjectionStrategy;
import org.mapstruct.ReportingPolicy;

import com.foxcraft.meapi.lib.dto.AuditResponse;

@MapperConfig(componentModel = "spring", injectionStrategy = InjectionStrategy.CONSTRUCTOR, unmappedTargetPolicy = ReportingPolicy.ERROR, unmappedSourcePolicy = ReportingPolicy.IGNORE)
public interface MapstructConfig {

    /**
     * Shared Audit Mappings.
     */
    @Mapping(target = "audit.createdDate", source = "createdDate")
    @Mapping(target = "audit.lastModifiedDate", source = "lastModifiedDate")
    @Mapping(target = "audit.createdBy", source = "createdBy")
    @Mapping(target = "audit.lastModifiedBy", source = "lastModifiedBy")
    AuditResponse mapAudit(Object source);
}
