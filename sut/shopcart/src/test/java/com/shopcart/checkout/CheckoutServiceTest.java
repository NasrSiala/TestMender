package com.shopcart.checkout;

import com.shopcart.inventory.InsufficientStockException;
import com.shopcart.inventory.Inventory;
import com.shopcart.model.Cart;
import com.shopcart.model.Money;
import com.shopcart.model.ProductTest;
import com.shopcart.pricing.PercentDiscount;
import com.shopcart.pricing.PricingService;
import com.shopcart.shipping.ShippingCalculator;
import com.shopcart.tax.TaxCalculator;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

class CheckoutServiceTest {

    @Test
    void placesASmallOrder() {
        Order order = service().place(food(1), inventory(5), "1 rue du Test", null, null, null);
        assertEquals(OrderStatus.PLACED, order.status());
        assertEquals(Money.of("15.45"), order.total());
    }

    @Test
    void reservesThenConfirmsStock() {
        Inventory inventory = inventory(5);
        CheckoutService checkout = service();
        checkout.place(food(2), inventory, "1 rue du Test", null, null, null);
        assertEquals(3, inventory.available("RICE"));
        assertEquals(0, inventory.reserved("RICE"));
    }

    @Test
    void emptyCartIsRejected() {
        assertThrows(IllegalArgumentException.class,
                () -> service().place(new Cart(), inventory(5), "1 rue du Test", null, null, null));
    }

    @Test
    void blankDestinationIsRejected() {
        assertThrows(IllegalArgumentException.class,
                () -> service().place(food(1), inventory(5), "  ", null, null, null));
    }

    @Test
    void appliesDiscountBeforeTax() {
        PercentDiscount ten = new PercentDiscount(10, Money.zero());
        Order order = service().place(food(1), inventory(5), "1 rue du Test", ten, null, null);
        assertEquals(Money.of("14.40"), order.total());
    }

    @Test
    void largeOrderHasFreeShipping() {
        Cart cart = new Cart();
        cart.add(ProductTest.radio(), 2);
        Order order = service().place(cart, inventory(5), "1 rue du Test", null, null, null);
        assertEquals(Money.of("72.00"), order.total());
    }

    @Test
    void electronicsPairTotalsSeventyTwo() {
        Cart cart = new Cart();
        cart.add(ProductTest.radio(), 2);
        Order order = service().place(cart, inventory(5), "1 rue du Test", null, null, null);
        assertEquals(Money.of("72.00"), order.total());
    }

    @Test
    void insufficientStockPropagates() {
        assertThrows(InsufficientStockException.class,
                () -> service().place(food(1), inventory(0), "1 rue du Test", null, null, null));
    }

    @Test
    void cancelRestocks() {
        Inventory inventory = inventory(5);
        CheckoutService checkout = service();
        Order order = checkout.place(food(2), inventory, "1 rue du Test", null, null, null);
        checkout.cancel(order, inventory);
        assertEquals(5, inventory.available("RICE"));
    }

    @Test
    void receiptStartsWithRecu() {
        Order order = service().place(food(1), inventory(5), "1 rue du Test", null, null, null);
        String text = new Receipt().render(order, food(1), Money.of("0.55"), Money.of("4.90"));
        assertEquals(true, text.startsWith("RECU ORD-"));
    }

    private static CheckoutService service() {
        return new CheckoutService(new PricingService(), new TaxCalculator(), new ShippingCalculator());
    }

    private static Cart food(int quantity) {
        Cart cart = new Cart();
        cart.add(ProductTest.food(), quantity);
        return cart;
    }

    private static Inventory inventory(int quantity) {
        Inventory inventory = new Inventory();
        if (quantity > 0) {
            inventory.receive("RICE", quantity);
            inventory.receive("RADIO", quantity);
        }
        return inventory;
    }
}
