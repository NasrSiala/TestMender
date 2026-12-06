package com.shopcart.checkout;

import com.shopcart.inventory.Inventory;
import com.shopcart.inventory.StockReservation;
import com.shopcart.model.Cart;
import com.shopcart.model.CartItem;
import com.shopcart.model.Money;
import com.shopcart.pricing.BuyXGetY;
import com.shopcart.pricing.PercentDiscount;
import com.shopcart.pricing.PricingService;
import com.shopcart.pricing.PromoCode;
import com.shopcart.shipping.ShippingCalculator;
import com.shopcart.tax.TaxCalculator;

import java.util.ArrayList;
import java.util.List;

public final class CheckoutService {

    private final PricingService pricing;
    private final TaxCalculator taxes;
    private final ShippingCalculator shipping;
    private final List<StockReservation> lastHolds = new ArrayList<>();
    private int sequence = 1;

    public CheckoutService(PricingService pricing, TaxCalculator taxes, ShippingCalculator shipping) {
        this.pricing = pricing;
        this.taxes = taxes;
        this.shipping = shipping;
    }

    public Order place(
            Cart cart,
            Inventory inventory,
            String destination,
            PercentDiscount percent,
            BuyXGetY offer,
            PromoCode promo) {
        if (cart == null || cart.itemCount() == 0) {
            throw new IllegalArgumentException("panier vide");
        }
        if (destination == null || destination.isBlank()) {
            throw new IllegalArgumentException("destination vide");
        }
        lastHolds.clear();
        for (CartItem item : cart.items()) {
            lastHolds.add(inventory.reserve(item.product().sku(), item.quantity()));
        }
        Money net = pricing.merchandiseTotal(cart, percent, offer, promo);
        Money tax = taxes.taxAfterDiscount(cart, net);
        Money carriage = shipping.quote(net);
        Money total = net.plus(tax).plus(carriage);
        for (StockReservation hold : lastHolds) {
            inventory.confirm(hold);
        }
        return new Order(nextId(), OrderStatus.PLACED, total, destination);
    }

    public Order cancel(Order order, Inventory inventory) {
        Order cancelled = order.transition(OrderStatus.CANCELLED);
        for (StockReservation hold : lastHolds) {
            inventory.restock(hold.sku(), hold.quantity());
        }
        return cancelled;
    }

    public int reservedCount() {
        return lastHolds.size();
    }

    private String nextId() {
        return "ORD-" + sequence++;
    }
}
