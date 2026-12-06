package com.shopcart.model;

public final class CartItem {

    private final Product product;
    private final int quantity;

    public CartItem(Product product, int quantity) {
        if (product == null) {
            throw new IllegalArgumentException("produit null");
        }
        if (quantity <= 0) {
            throw new IllegalArgumentException("quantité non positive");
        }
        this.product = product;
        this.quantity = quantity;
    }

    public Product product() {
        return product;
    }

    public int quantity() {
        return quantity;
    }

    public Money lineTotal() {
        return product.unitPrice().times(quantity);
    }

    public CartItem withQuantity(int quantity) {
        return new CartItem(product, quantity);
    }
}
