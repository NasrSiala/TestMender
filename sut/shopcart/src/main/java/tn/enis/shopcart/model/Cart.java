package tn.enis.shopcart.model;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.List;

public class Cart {
    private final List<CartItem> items = new ArrayList<>();
    public void addItem(CartItem item) {
        items.add(item);
    }
    public List<CartItem> items() {
    return List.copyOf(items);
   }
    public Money subtotal() {
        Money total = new Money(BigDecimal.ZERO);
        for (CartItem item : items) {
            total = total.add(item.subtotal());
        }
        return total;
    }
    
}
