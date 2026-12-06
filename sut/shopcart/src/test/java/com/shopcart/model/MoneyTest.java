package com.shopcart.model;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

class MoneyTest {

    @Test
    void parsesTwoDecimals() {
        assertEquals("10.00", Money.of("10").toString());
    }

    @Test
    void rejectsBlank() {
        assertThrows(IllegalArgumentException.class, () -> Money.of("  "));
    }

    @Test
    void addsAndSubtracts() {
        assertEquals(Money.of("3.50"), Money.of("1.25").plus(Money.of("2.25")));
        assertEquals(Money.of("1.00"), Money.of("3.50").minus(Money.of("2.50")));
    }

    @Test
    void timesRejectsNegative() {
        assertEquals(Money.of("6.00"), Money.of("2.00").times(3));
        assertThrows(IllegalArgumentException.class, () -> Money.of("1.00").times(-1));
    }

    @Test
    void percentOfExactAmount() {
        assertEquals(Money.of("1.00"), Money.of("10.00").percent(10));
    }

    @Test
    void halfEvenKeepsEvenDigit() {
        assertEquals(Money.of("1.00"), Money.of("1.005"));
    }

    @Test
    void halfEvenPercentTie() {
        assertEquals(Money.of("0.12"), Money.of("1.25").percent(10));
    }

    @Test
    void comparesAndDetectsZero() {
        assertTrue(Money.of("2.00").compareTo(Money.of("1.00")) > 0);
        assertTrue(Money.zero().isZero());
    }

    @Test
    void rejectsPercentOutOfRange() {
        assertThrows(IllegalArgumentException.class, () -> Money.of("1.00").percent(101));
    }
}
