package tn.enis.shopcart.model;

import static org.junit.jupiter.api.Assertions.assertThrows;

import java.math.BigDecimal;

import org.junit.jupiter.api.Test;

public class CartItemTest {
    @Test 
    void testSubtotal() {
        CartItem item = new CartItem(new Product("PROD-001", "Keyboard", new Money(BigDecimal.valueOf(4.50)), Category.STANDARD), 2);
        assert item.subtotal().equals(new Money(BigDecimal.valueOf(9.00)));
    }
    @Test void rejectZeroQuantity(){
        assertThrows(IllegalArgumentException.class, () -> new CartItem(new Product("PROD-001", "Keyboard", new Money(BigDecimal.valueOf(4.50)), Category.STANDARD), 0));
    }
    @Test void rejectNegativePrice(){
        assertThrows(IllegalArgumentException.class, () -> new CartItem(new Product("PROD-001", "Keyboard", new Money(BigDecimal.valueOf(-1.00)), Category.STANDARD), 1));
    }
    @Test void rejectMissingPrice(){
        assertThrows(IllegalArgumentException.class, () -> new CartItem(new Product("PROD-001", "Keyboard", null, Category.STANDARD), 1));
    }
    @Test void acceptsFreeItemWithQuantityOne(){
        CartItem item = new CartItem(new Product("PROD-003", "USB Cable", new Money(BigDecimal.ZERO), Category.STANDARD), 1);
        assert item.subtotal().equals(new Money(BigDecimal.ZERO));
    }
}
