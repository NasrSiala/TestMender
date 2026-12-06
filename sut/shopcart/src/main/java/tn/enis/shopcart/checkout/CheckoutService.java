package tn.enis.shopcart.checkout;

import tn.enis.shopcart.inventory.Inventory;
import tn.enis.shopcart.model.Cart;
import tn.enis.shopcart.model.CartItem;
import tn.enis.shopcart.model.Money;
import tn.enis.shopcart.pricing.DiscountRule;
import tn.enis.shopcart.pricing.PricingService;

public class CheckoutService {
    public final PricingService pricingService=new PricingService();
    public Order createOrder(Cart cart,DiscountRule discountRule,Inventory inventory) {
        if (cart == null || cart.items().isEmpty()) {
            throw new IllegalArgumentException("Le panier ne peut pas être nul.");
        }
        if (discountRule == null) {
            throw new IllegalArgumentException("La règle de réduction ne peut pas être nulle.");
        }
        int quantity=0;
        for (CartItem item : cart.items()) {
            quantity += item.quantity();
        }

        Money total = pricingService.total(cart, discountRule);

        return new Order(total, quantity, inventory);
    }

    
}
