package com.shopcart.pricing;

import com.shopcart.model.Money;

/** Remise en pourcentage au-dessus d'un sous-total minimum. */
public final class PercentDiscount {

    private final int percent;
    private final Money minimum;

    public PercentDiscount(int percent, Money minimum) {
        if (percent < 0 || percent > 100) {
            throw new IllegalArgumentException("pourcentage hors de 0..100");
        }
        if (minimum == null) {
            throw new IllegalArgumentException("minimum null");
        }
        this.percent = percent;
        this.minimum = minimum;
    }

    public int percent() {
        return percent;
    }

    public Money discount(Money base) {
        if (base == null) {
            throw new IllegalArgumentException("base nulle");
        }
        if (base.compareTo(minimum) < 0) {
            return Money.zero();
        }
        return base.percent(percent);
    }
}
