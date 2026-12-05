package tn.enis.shopcart.tax;
import tn.enis.shopcart.model.Category;
import java.math.BigDecimal;
import java.math.RoundingMode;

public class TaxCalculator {
    
    public BigDecimal taxamount(BigDecimal amountBeforeTax, Category category) {
        if (amountBeforeTax == null || amountBeforeTax.compareTo(BigDecimal.ZERO) < 0) {
            throw new IllegalArgumentException("Le montant avant taxe doit être renseigné et positif ou nul.");
        }
        if(category == null) {
            throw new IllegalArgumentException("La catégorie de taxe doit être renseignée.");
        }
        int percent=switch(category) {
            case STANDARD -> 20;
            case REDUCED -> 5;
            case EXEMPT -> 0;
        };
        return amountBeforeTax.multiply(new BigDecimal(percent).divide(new BigDecimal("100"))).setScale(2, RoundingMode.HALF_UP);
    }
    
}
