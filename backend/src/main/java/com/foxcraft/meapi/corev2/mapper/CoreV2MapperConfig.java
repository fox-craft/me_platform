package com.foxcraft.meapi.corev2.mapper;

import com.foxcraft.meapi.lib.AbstractEntity;
import org.mapstruct.InjectionStrategy;
import org.mapstruct.MapperConfig;
import org.mapstruct.Mapping;
import org.mapstruct.MappingInheritanceStrategy;
import org.mapstruct.MappingTarget;
import org.mapstruct.ReportingPolicy;

/**
 * Every method mapping onto an entity inherits the id/audit ignores below.
 * Implementations are named V2*Impl so their beans don't clash with v1 mappers.
 */
@MapperConfig(componentModel = "spring", injectionStrategy = InjectionStrategy.CONSTRUCTOR,
        unmappedTargetPolicy = ReportingPolicy.ERROR, unmappedSourcePolicy = ReportingPolicy.IGNORE,
        mappingInheritanceStrategy = MappingInheritanceStrategy.AUTO_INHERIT_FROM_CONFIG,
        implementationName = "V2<CLASS_NAME>Impl")
public interface CoreV2MapperConfig {

    @Mapping(target = "id", ignore = true)
    @Mapping(target = "createdBy", ignore = true)
    @Mapping(target = "createdDate", ignore = true)
    @Mapping(target = "lastModifiedBy", ignore = true)
    @Mapping(target = "lastModifiedDate", ignore = true)
    @Mapping(target = "deleted", ignore = true)
    @Mapping(target = "deletedDate", ignore = true)
    void toEntity(Object source, @MappingTarget AbstractEntity entity);
}
