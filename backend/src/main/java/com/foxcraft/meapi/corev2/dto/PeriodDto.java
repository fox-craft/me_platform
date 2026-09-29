package com.foxcraft.meapi.corev2.dto;

import com.foxcraft.meapi.lib.Quarter;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotNull;

public record PeriodDto(
        @NotNull @Min(1900) @Max(2200) Integer year,
        Quarter quarter,
        @Min(1) @Max(12) Integer month) {
}
