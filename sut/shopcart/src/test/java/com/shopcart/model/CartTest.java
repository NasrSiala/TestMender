package com.shopcart.model;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

class CartTest {

    @Test
    void addSumsQuantity() {
        Cart cart = new Cart();
        cart.add(ProductTest.book(), 1);
        cart.add(ProductTest.book(), 2);
        assertEquals(3, cart.find("BOOK").quantity());
    }

    @Test
    void lineCountIsDistinct() {
        Cart cart = new Cart();
        cart.add(ProductTest.book(), 2);
        cart.add(ProductTest.pen(), 1);
        assertEquals(2, cart.lineCount());
    }

    @Test
    void itemCountSumsQuantities() {
        Cart cart = new Cart();
        cart.add(ProductTest.book(), 2);
        cart.add(ProductTest.pen(), 1);
        assertEquals(3, cart.itemCount());
    }

    @Test
    void subtotalMultipliesPrice() {
        Cart cart = new Cart();
        cart.add(ProductTest.book(), 2);
        assertEquals(Money.of("20.00"), cart.subtotal());
    }

    @Test
    void removeDropsLine() {
        Cart cart = new Cart();
        cart.add(ProductTest.book(), 1);
        cart.remove("BOOK");
        assertEquals(0, cart.lineCount());
    }

    @Test
    void rejectsNullProduct() {
        Cart cart = new Cart();
        assertThrows(IllegalArgumentException.class, () -> cart.add(null, 1));
    }

    @Test
    void rejectsNonPositiveQuantity() {
        Cart cart = new Cart();
        assertThrows(IllegalArgumentException.class, () -> cart.add(ProductTest.book(), 0));
    }

    @Test
    void clearEmptiesTheCart() {
        Cart cart = new Cart();
        cart.add(ProductTest.book(), 1);
        cart.clear();
        assertEquals(0, cart.itemCount());
    }

    @Test
    void removeUnknownThrows() {
        Cart cart = new Cart();
        assertThrows(IllegalArgumentException.class, () -> cart.remove("ABSENT"));
    }

    @Test
    void doesNotMutateCatalogPrice() {
        Product book = ProductTest.book();
        Cart cart = new Cart();
        cart.add(book, 2);
        assertEquals(Money.of("10.00"), book.unitPrice());
    }
}
