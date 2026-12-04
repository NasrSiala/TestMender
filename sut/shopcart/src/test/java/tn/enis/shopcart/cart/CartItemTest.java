package tn.enis.shopcart.cart;

import java.math.BigDecimal;

import org.junit.jupiter.api.Test;

public class CartItemTest {
    @Test 
    void testSubtotal() {
        CartItem item = new CartItem(new BigDecimal("4.50"), 2);
        assert item.Subtotal().equals(new BigDecimal("9.00"));
    }
    
}
