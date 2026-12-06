package com.shopcart.inventory;

import java.util.HashMap;
import java.util.Map;

public final class Inventory {

    private final Map<String, Integer> onHand = new HashMap<>();
    private final Map<String, Integer> reserved = new HashMap<>();

    public void receive(String sku, int quantity) {
        if (sku == null || sku.isBlank()) {
            throw new IllegalArgumentException("sku vide");
        }
        if (quantity <= 0) {
            throw new IllegalArgumentException("quantité non positive");
        }
        onHand.put(sku, available(sku) + quantity);
    }

    public int available(String sku) {
        return onHand.getOrDefault(sku, 0);
    }

    public int reserved(String sku) {
        return reserved.getOrDefault(sku, 0);
    }

    public StockReservation reserve(String sku, int quantity) {
        if (quantity <= 0) {
            throw new IllegalArgumentException("quantité non positive");
        }
        int stock = available(sku);
        if (stock < quantity) {
            throw new InsufficientStockException(sku, quantity, stock);
        }
        onHand.put(sku, stock - quantity);
        reserved.put(sku, reserved(sku) + quantity);
        return new StockReservation(sku, quantity);
    }

    public void confirm(StockReservation reservation) {
        int held = reserved(reservation.sku());
        if (held < reservation.quantity()) {
            throw new IllegalStateException("réservation inconnue");
        }
        reserved.put(reservation.sku(), held - reservation.quantity());
    }

    public void release(StockReservation reservation) {
        int held = reserved(reservation.sku());
        if (held < reservation.quantity()) {
            throw new IllegalStateException("réservation inconnue");
        }
        reserved.put(reservation.sku(), held - reservation.quantity());
        onHand.put(reservation.sku(), available(reservation.sku()) + reservation.quantity());
    }

    public void restock(String sku, int quantity) {
        if (quantity <= 0) {
            throw new IllegalArgumentException("quantité non positive");
        }
        onHand.put(sku, available(sku) + quantity);
    }
}
