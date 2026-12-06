package com.shopcart.checkout;

public enum OrderStatus {
    PLACED,
    PAID,
    SHIPPED,
    CANCELLED;

    public String code() {
        return name();
    }

    public boolean canTransitionTo(OrderStatus next) {
        if (next == null) {
            return false;
        }
        return switch (this) {
            case PLACED -> next == PAID || next == CANCELLED;
            case PAID -> next == SHIPPED;
            case SHIPPED, CANCELLED -> false;
        };
    }
}
