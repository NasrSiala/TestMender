package oracle;

import com.shopcart.model.Category;
import com.shopcart.model.Money;
import com.shopcart.tax.TaxCalculator;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
public class OracleC31Test {
    @Test void electronicsStayAtTwenty() {
        assertEquals(Money.of("2.00"), new TaxCalculator().taxOn(Money.of("10.00"), Category.ELECTRONICS));
    }
}
