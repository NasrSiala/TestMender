package com.shopcart.shipping;

import com.shopcart.model.Money;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

class ShippingCalculatorTest {

    private final ShippingCalculator shipping = new ShippingCalculator();

    @Test
    void feeBelowThreshold() {
        assertEquals(Money.of("4.90"), shipping.quote(Money.of("10.00")));
    }

    @Test
    void freeAboveThreshold() {
        assertEquals(Money.zero(), shipping.quote(Money.of("60.00")));
    }

    @Test
    void exactThresholdStillPays() {
        assertEquals(Money.of("4.90"), shipping.quote(Money.of("50.00")));
    }

    @Test
    void thresholdIsExclusive() {
        assertEquals(Money.of("4.90"), shipping.quote(Money.of("50.00")));
    }

    @Test
    void farAboveThresholdIsFree() {
        assertEquals(Money.zero(), shipping.quote(Money.of("100.00")));
    }

    @Test
    void rejectsNullMerchandise() {
        assertThrows(IllegalArgumentException.class, () -> shipping.quote(null));
    }
}
