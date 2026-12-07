package oracle;

import com.shopcart.model.Money;
import com.shopcart.shipping.ShippingCalculator;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
public class OracleC03Test {
    @Test void quotesText() {
        ShippingCalculator shipping = new ShippingCalculator();
        assertEquals("4.90", shipping.quote(Money.of("10.00")));
        assertEquals("0.00", shipping.quote(Money.of("60.00")));
    }
}
