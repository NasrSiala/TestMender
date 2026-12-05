package tn.enis.shopcart.checkout;

import java.math.BigDecimal;

import org.junit.jupiter.api.Test;

import tn.enis.shopcart.inventory.Inventory;
import tn.enis.shopcart.model.Money;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

class OrderTest {
    private final Inventory inventory = new Inventory(5);
    private final Money total = new Money(new BigDecimal("12.00"));
    private final Order order = new Order(total, 3, inventory);

    @Test
    void paymentReservesStockOnceAndAllowsShipping() {
        assertEquals(OrderStatus.CREATED, order.status());
        assertEquals(5, inventory.availableQuantity());
        assertThrows(IllegalStateException.class, order::ship);

        order.pay();
        assertEquals(OrderStatus.PAID, order.status());
        assertThrows(IllegalStateException.class, order::pay);
        assertEquals(2, inventory.availableQuantity());

        order.ship();
        assertEquals(OrderStatus.SHIPPED, order.status());
    }

    @Test
    void cancellationBeforePaymentPreservesStock() {
        order.cancel();

        assertEquals(OrderStatus.CANCELLED, order.status());
        assertThrows(IllegalStateException.class, order::pay);
        assertEquals(5, inventory.availableQuantity());
    }

    @Test
    void insufficientStockLeavesOrderCreated() {
        inventory.reserve(4); // Il reste 1 article, la commande en demande 3.

        assertThrows(IllegalStateException.class, order::pay);

        assertEquals(OrderStatus.CREATED, order.status());
        assertEquals(1, inventory.availableQuantity());
    }
}