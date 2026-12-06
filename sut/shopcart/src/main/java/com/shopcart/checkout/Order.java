package com.shopcart.checkout;

import com.shopcart.model.Money;

public final class Order {

    private final String id;
    private final OrderStatus status;
    private final Money total;
    private final String destination;

    public Order(String id, OrderStatus status, Money total, String destination) {
        if (id == null || id.isBlank()) {
            throw new IllegalArgumentException("id vide");
        }
        if (status == null || total == null) {
            throw new IllegalArgumentException("commande incomplète");
        }
        if (destination == null || destination.isBlank()) {
            throw new IllegalArgumentException("destination vide");
        }
        this.id = id;
        this.status = status;
        this.total = total;
        this.destination = destination.trim();
    }

    public String id() {
        return id;
    }

    public OrderStatus status() {
        return status;
    }

    public Money total() {
        return total;
    }

    public String destination() {
        return destination;
    }

    public Order transition(OrderStatus next) {
        if (!status.canTransitionTo(next)) {
            throw new InvalidOrderTransitionException(status, next);
        }
        return new Order(id, next, total, destination);
    }
}
