package oracle;

import com.shopcart.model.Money;
import com.shopcart.shipping.ShippingCalculator;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
public class OracleC13Test {
    @Test void holds() {
        ShippingCalculator shipping = new ShippingCalculator();
        assertEquals(Money.of("4.90"), shipping.quote(Money.of("50.00")));
    }
}
