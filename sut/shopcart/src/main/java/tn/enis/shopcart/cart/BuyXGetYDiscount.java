package tn.enis.shopcart.cart;
import tn.enis.shopcart.model.CartItem;
import tn.enis.shopcart.model.Money;
import tn.enis.shopcart.pricing.DiscountRule;





public record BuyXGetYDiscount(int paidQuantity, int freeQuantity) implements DiscountRule {
   

    public BuyXGetYDiscount {
        if (paidQuantity <1|| freeQuantity < 1) {
            throw new IllegalArgumentException("La quantité payée doit être positive et la quantité gratuite ne peut pas être négative.");
        }
    }
    @Override 
    public  Money discountAmount(CartItem item) {
        if (item == null) {
            throw new IllegalArgumentException("L'article du panier ne peut pas être nul.");
        }
        int totalQuantity = item.quantity();
        int completeGroups = totalQuantity / (paidQuantity + freeQuantity) ;
        int freeItems = completeGroups * freeQuantity;
        return item.product().price().multiply(freeItems);
    }
    
}
