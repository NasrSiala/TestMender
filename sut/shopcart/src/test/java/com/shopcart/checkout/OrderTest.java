package com.shopcart.checkout;

import com.shopcart.model.Money;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

class OrderTest {

    @Test
    void placedCanBePaid() {
        Order paid = sample().transition(OrderStatus.PAID);
        assertEquals(OrderStatus.PAID, paid.status());
    }

    @Test
    void paidCanBeShipped() {
        Order shipped = sample().transition(OrderStatus.PAID).transition(OrderStatus.SHIPPED);
        assertEquals(OrderStatus.SHIPPED, shipped.status());
    }

    @Test
    void placedCanBeCancelled() {
        assertEquals(OrderStatus.CANCELLED, sample().transition(OrderStatus.CANCELLED).status());
    }

    @Test
    void shippedIsTerminal() {
        Order shipped = sample().transition(OrderStatus.PAID).transition(OrderStatus.SHIPPED);
        assertThrows(InvalidOrderTransitionException.class, () -> shipped.transition(OrderStatus.CANCELLED));
    }

    @Test
    void cannotSkipToShipped() {
        assertThrows(InvalidOrderTransitionException.class, () -> sample().transition(OrderStatus.SHIPPED));
    }

    @Test
    void statusCodeMatchesTheName() {
        assertEquals("PLACED", OrderStatus.PLACED.code());
        assertEquals(4, OrderStatus.values().length);
    }

    private static Order sample() {
        return new Order("ORD-1", OrderStatus.PLACED, Money.of("15.45"), "1 rue du Test");
    }
}
