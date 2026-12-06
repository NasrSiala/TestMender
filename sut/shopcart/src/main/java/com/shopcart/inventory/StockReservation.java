package com.shopcart.inventory;

public final class StockReservation {

    private final String sku;
    private final int quantity;

    public StockReservation(String sku, int quantity) {
        if (sku == null || sku.isBlank()) {
            throw new IllegalArgumentException("sku vide");
        }
        if (quantity <= 0) {
            throw new IllegalArgumentException("quantité non positive");
        }
        this.sku = sku;
        this.quantity = quantity;
    }

    public String sku() {
        return sku;
    }

    public int quantity() {
        return quantity;
    }
}
