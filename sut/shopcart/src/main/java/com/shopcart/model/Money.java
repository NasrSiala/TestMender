package com.shopcart.model;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.Objects;

/** Montant en euros, toujours à 2 décimales, arrondi HALF_EVEN. */
public final class Money implements Comparable<Money> {

    public static final int SCALE = 2;
    public static final RoundingMode ROUNDING = RoundingMode.HALF_EVEN;

    private final BigDecimal amount;

    private Money(BigDecimal amount) {
        this.amount = amount.setScale(SCALE, ROUNDING);
    }

    public static Money of(String value) {
        if (value == null || value.isBlank()) {
            throw new IllegalArgumentException("montant vide");
        }
        return new Money(new BigDecimal(value.trim()));
    }

    public static Money zero() {
        return new Money(BigDecimal.ZERO);
    }

    public BigDecimal amount() {
        return amount;
    }

    public Money plus(Money other) {
        require(other);
        return new Money(amount.add(other.amount));
    }

    public Money minus(Money other) {
        require(other);
        return new Money(amount.subtract(other.amount));
    }

    public Money times(int factor) {
        if (factor < 0) {
            throw new IllegalArgumentException("facteur négatif");
        }
        return new Money(amount.multiply(BigDecimal.valueOf(factor)));
    }

    /** Pourcentage entier de 0 à 100, arrondi selon {@link #ROUNDING}. */
    public Money percent(int percent) {
        if (percent < 0 || percent > 100) {
            throw new IllegalArgumentException("pourcentage hors de 0..100");
        }
        BigDecimal rate = BigDecimal.valueOf(percent).movePointLeft(2);
        return new Money(amount.multiply(rate));
    }

    public boolean isZero() {
        return amount.signum() == 0;
    }

    public boolean isNegative() {
        return amount.signum() < 0;
    }

    @Override
    public int compareTo(Money other) {
        require(other);
        return amount.compareTo(other.amount);
    }

    @Override
    public boolean equals(Object obj) {
        if (!(obj instanceof Money other)) {
            return false;
        }
        return amount.compareTo(other.amount) == 0;
    }

    @Override
    public int hashCode() {
        return Objects.hash(amount.stripTrailingZeros());
    }

    @Override
    public String toString() {
        return amount.toPlainString();
    }

    private static void require(Money other) {
        if (other == null) {
            throw new IllegalArgumentException("montant null");
        }
    }
}
