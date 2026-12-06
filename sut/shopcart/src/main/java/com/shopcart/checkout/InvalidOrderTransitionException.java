package com.shopcart.checkout;

public final class InvalidOrderTransitionException extends RuntimeException {

    public InvalidOrderTransitionException(OrderStatus from, OrderStatus to) {
        super("transition interdite " + from + " -> " + to);
    }
}
