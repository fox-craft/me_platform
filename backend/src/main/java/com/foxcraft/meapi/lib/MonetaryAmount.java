package com.foxcraft.meapi.lib;

import jakarta.persistence.Embeddable;
import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.math.BigDecimal;

@Embeddable
@NoArgsConstructor
@Getter
@AllArgsConstructor
public class MonetaryAmount {
    private CustomCurrency currency;
    private BigDecimal amount;
}
