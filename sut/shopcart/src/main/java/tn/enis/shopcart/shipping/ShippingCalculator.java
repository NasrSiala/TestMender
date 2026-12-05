package tn.enis.shopcart.shipping;

import java.math.BigDecimal;

public class ShippingCalculator {
    private static final BigDecimal FREE_SHIPPING_THRESHOLD = new BigDecimal("50.00");
    private static final BigDecimal SHIPPING_COST = new BigDecimal("5.00");
    public BigDecimal calculate(BigDecimal subtotal){
        if (subtotal==null || subtotal.compareTo(BigDecimal.ZERO)<0){
            throw new IllegalArgumentException("Le sous-total doit être renseigné et positif ou nul.");
        }
        if (subtotal.compareTo(FREE_SHIPPING_THRESHOLD) >= 0) {
            return BigDecimal.ZERO;
        }
        return SHIPPING_COST;
    }
    
}
