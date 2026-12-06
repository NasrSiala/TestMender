package com.shopcart.pricing;

import com.shopcart.model.Money;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

class GiftCardTest {

    @Test
    void constructsWithCodeAndValue() {
        GiftCard card = new GiftCard("GIFT10", Money.of("10.00"));
        assertEquals("GIFT10", card.code());
        assertEquals(Money.of("10.00"), card.value());
    }

    @Test
    void appliedAmountCannotExceedMerchandise() {
        GiftCard card = new GiftCard("GIFT10", Money.of("10.00"));
        assertEquals(Money.of("4.00"), card.appliedTo(Money.of("4.00")));
    }

    @Test
    void rejectsEmptyValue() {
        assertThrows(IllegalArgumentException.class, () -> new GiftCard("GIFT", Money.zero()));
    }
}
