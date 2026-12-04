package tn.enis.shopcart.cart;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.List;

public class Cart {
    private final List<CartItem> items = new ArrayList<>();
    public void addItem(CartItem item) {
        items.add(item);
    }
    public BigDecimal subtotal() {
        BigDecimal total = BigDecimal.ZERO;
        for (CartItem item : items) {
            total = total.add(item.Subtotal());
        }
        return total;
    }
    
}
