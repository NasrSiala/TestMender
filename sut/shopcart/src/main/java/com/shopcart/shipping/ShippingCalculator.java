package com.shopcart.shipping;

import com.shopcart.model.Money;

/** Frais fixes, offerts strictement au-dessus du seuil. */
public final class ShippingCalculator {

    public static final String THRESHOLD = "50.00";
    public static final String FLAT_FEE = "4.90";

    public Money quote(Money merchandise) {
        if (merchandise == null) {
            throw new IllegalArgumentException("marchandise nulle");
        }
        if (merchandise.compareTo(Money.of(THRESHOLD)) > 0) {
            return Money.zero();
        }
        return Money.of(FLAT_FEE);
    }
}
