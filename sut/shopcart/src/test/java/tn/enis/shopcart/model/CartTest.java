package tn.enis.shopcart.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.math.BigDecimal;
import java.util.List;

import org.junit.jupiter.api.Test;

public class CartTest {
    @Test
    void emptyCartHasZeroSubtotal() {
        Cart cart = new Cart();
        assertEquals(new Money(BigDecimal.ZERO), cart.subtotal());
    }
    @Test 
    void subtotalAddsAllItemSubtotals() {
        Cart cart = new Cart();
        CartItem cartItem1 = new CartItem(new Product("PROD-001", "Keyboard", new Money(new BigDecimal("4.50")), Category.STANDARD), 2);
        CartItem cartItem2 = new CartItem(new Product("PROD-002", "Mouse", new Money(new BigDecimal("3.00")), Category.STANDARD), 1);
        cart.addItem(cartItem1);
        cart.addItem(cartItem2);
        assertEquals(new Money(BigDecimal.valueOf(12.00)), cart.subtotal());
    }
    @Test 
    void returnsCartItemsWithoutAllowingExternalModification(){
        Cart cart = new Cart();
        CartItem cartItem1 = new CartItem(new Product("PROD-001", "Keyboard", new Money(new BigDecimal("4.50")), Category.STANDARD), 2);
        cart.addItem(cartItem1);
        List<CartItem> items = cart.items();
        assertEquals(1, items.size());
        assertEquals(cartItem1, items.get(0));
        assertThrows(UnsupportedOperationException.class, () -> items.add(cartItem1));
    }

    
}
