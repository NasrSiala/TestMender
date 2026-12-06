package com.shopcart.model;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public final class Cart {

    private final Map<String, CartItem> lines = new LinkedHashMap<>();

    public void add(Product product, int quantity) {
        if (product == null) {
            throw new IllegalArgumentException("produit null");
        }
        if (quantity <= 0) {
            throw new IllegalArgumentException("quantité non positive");
        }
        CartItem current = lines.get(product.sku());
        int next = quantity + (current == null ? 0 : current.quantity());
        lines.put(product.sku(), new CartItem(product, next));
    }

    public void setQuantity(String sku, int quantity) {
        CartItem current = requireLine(sku);
        if (quantity <= 0) {
            lines.remove(sku);
            return;
        }
        lines.put(sku, current.withQuantity(quantity));
    }

    public void remove(String sku) {
        if (lines.remove(sku) == null) {
            throw new IllegalArgumentException("ligne absente");
        }
    }

    public void clear() {
        lines.clear();
    }

    public CartItem find(String sku) {
        return lines.get(sku);
    }

    public List<CartItem> items() {
        return List.copyOf(lines.values());
    }

    /** Nombre de lignes distinctes. */
    public int lineCount() {
        return lines.size();
    }

    /** Somme des quantités. */
    public int itemCount() {
        int total = 0;
        for (CartItem item : lines.values()) {
            total += item.quantity();
        }
        return total;
    }

    public Money subtotal() {
        Money total = Money.zero();
        for (CartItem item : lines.values()) {
            total = total.plus(item.lineTotal());
        }
        return total;
    }

    public boolean isEmpty() {
        return lines.isEmpty();
    }

    private CartItem requireLine(String sku) {
        CartItem current = lines.get(sku);
        if (current == null) {
            throw new IllegalArgumentException("ligne absente");
        }
        return current;
    }

    public List<String> skus() {
        return new ArrayList<>(lines.keySet());
    }
}
