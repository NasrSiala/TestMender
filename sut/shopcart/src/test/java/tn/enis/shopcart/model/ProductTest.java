package tn.enis.shopcart.model;

import static org.junit.jupiter.api.Assertions.assertThrows;

import java.math.BigDecimal;

import org.junit.jupiter.api.Test;

public class ProductTest {
    @Test 
    void createsProductSuccessfully() {
        Product product = new Product("PROD-001",
                "Keyboard",
                new Money(new BigDecimal("79.90")),
                Category.STANDARD);
        assert product.name().equals("Keyboard");
        assert product.category() == Category.STANDARD;
        assert product.price().equals(new Money(new BigDecimal("79.90")));
        assert product.id().equals("PROD-001");
    }
    @Test 
    void rejectBlankId() {
        assertThrows(IllegalArgumentException.class, () -> new Product("",
                "Keyboard",
                new Money(new BigDecimal("79.90")),
                Category.STANDARD));
    }
    @Test 
    void rejectBlankName() {
        assertThrows(IllegalArgumentException.class, () -> new Product("PROD-001",
                "",
                new Money(new BigDecimal("79.90")),
                Category.STANDARD));
    }
    @Test 
    void rejectNegativePrice() {
        assertThrows(IllegalArgumentException.class, () -> new Product("PROD-001",
                "Keyboard",
                new Money(new BigDecimal("-10.00")),
                Category.STANDARD));
    }
    @Test 
    void rejectMissingPrice() {
        assertThrows(IllegalArgumentException.class, () -> new Product("PROD-001",
                "Keyboard",
                null,
                Category.STANDARD));
    }

}
