package com.shopcart.pricing;

import com.shopcart.model.Money;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

class PromoCodeTest {

    @Test
    void rejectsBlankCode() {
        assertThrows(IllegalArgumentException.class,
                () -> new PromoCode(" ", 10, Money.zero(), false));
    }

    @Test
    void rejectsPercentOutOfRange() {
        assertThrows(IllegalArgumentException.class,
                () -> new PromoCode("X", 0, Money.zero(), false));
    }

    @Test
    void expiredFlagIsVisible() {
        PromoCode promo = new PromoCode("OLD", 10, Money.zero(), true);
        assertEquals(true, promo.expired());
    }

    @Test
    void discountOnHundred() {
        PromoCode promo = new PromoCode("WELCOME", 10, Money.of("20.00"), false);
        assertEquals(Money.of("10.00"), promo.discountOn(Money.of("100.00")));
    }
}
