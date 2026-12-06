package oracle;

import com.shopcart.model.Category;
import com.shopcart.model.Money;
import com.shopcart.tax.TaxCalculator;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
public class OracleC25Test {
    @Test void foodIsSixPercent() {
        TaxCalculator taxes = new TaxCalculator();
        assertEquals(600, taxes.rateBasisPoints(Category.FOOD));
        assertEquals(Money.of("0.60"), taxes.taxOn(Money.of("10.00"), Category.FOOD));
    }
}
