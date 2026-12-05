package tn.enis.shopcart.checkout;

import tn.enis.shopcart.inventory.Inventory;
import tn.enis.shopcart.model.Money;

public final class Order {
    private final Money merchandiseTotal;
    private final int quantity;
    private final Inventory inventory;
    private OrderStatus status = OrderStatus.CREATED;

    Order(Money merchandiseTotal, int quantity, Inventory inventory) {
        if (merchandiseTotal == null || merchandiseTotal.amount().signum() < 0) {
            throw new IllegalArgumentException("Le montant doit être positif ou nul.");
        }
        if (quantity <= 0) {
            throw new IllegalArgumentException("La commande doit contenir au moins un article.");
        }
        if (inventory == null) {
            throw new IllegalArgumentException("Le stock est obligatoire.");
        }

        this.merchandiseTotal = merchandiseTotal;
        this.quantity = quantity;
        this.inventory = inventory;
    }

    public Money merchandiseTotal() {
        return merchandiseTotal;
    }

    public int quantity() {
        return quantity;
    }

    public synchronized OrderStatus status() {
        return status;
    }

    public synchronized void pay() {
        requireStatus(OrderStatus.CREATED);
        inventory.reserve(quantity);
        status = OrderStatus.PAID;
    }

    public synchronized void ship() {
        requireStatus(OrderStatus.PAID);
        status = OrderStatus.SHIPPED;
    }

    public synchronized void cancel() {
        requireStatus(OrderStatus.CREATED);
        status = OrderStatus.CANCELLED;
    }

    private void requireStatus(OrderStatus expected) {
        if (status != expected) {
            throw new IllegalStateException(
                "Cette opération exige le statut " + expected + ". Statut actuel " + status + "."
            );
        }
    }
}