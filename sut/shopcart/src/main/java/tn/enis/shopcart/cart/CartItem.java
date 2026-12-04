package tn.enis.shopcart.cart;

import java.math.BigDecimal;

public record CartItem(BigDecimal price, int quantity) {
    public BigDecimal Subtotal() {
        return price.multiply(BigDecimal.valueOf(quantity));
    }
}