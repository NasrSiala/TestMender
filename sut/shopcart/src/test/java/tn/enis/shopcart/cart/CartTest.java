package tn.enis.shopcart.cart;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.math.BigDecimal;

import org.junit.jupiter.api.Test;

public class CartTest {
    @Test
    void emptyCartHasZeroSubtotal() {
        Cart cart = new Cart();
        assertEquals(BigDecimal.ZERO, cart.subtotal());
    }
    @Test 
    void subtotalAddsAllItemSubtotals() {
        Cart cart = new Cart();
        cart.addItem(new CartItem(new BigDecimal("4.50"), 2));
        cart.addItem(new CartItem(new BigDecimal("3.00"), 1));
        assertEquals(new BigDecimal("12.00"), cart.subtotal());
    }

    
}
