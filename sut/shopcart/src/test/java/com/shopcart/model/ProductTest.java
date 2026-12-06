package com.shopcart.model;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

public class ProductTest {

    @Test
    void rejectsBlankSku() {
        assertThrows(IllegalArgumentException.class,
                () -> new Product(" ", "Livre", Category.BOOKS, Money.of("10.00")));
    }

    @Test
    void rejectsNullCategory() {
        assertThrows(IllegalArgumentException.class,
                () -> new Product("BOOK", "Livre", null, Money.of("10.00")));
    }

    @Test
    void holdsPrice() {
        Product book = book();
        assertEquals(Money.of("10.00"), book.unitPrice());
        assertEquals(Category.BOOKS, book.category());
    }

    public static Product book() {
        return new Product("BOOK", "Livre", Category.BOOKS, Money.of("10.00"));
    }

    public static Product pen() {
        return new Product("PEN", "Stylo", Category.OTHER, Money.of("2.00"));
    }

    public static Product radio() {
        return new Product("RADIO", "Radio", Category.ELECTRONICS, Money.of("30.00"));
    }

    public static Product food() {
        return new Product("RICE", "Riz", Category.FOOD, Money.of("10.00"));
    }
}
