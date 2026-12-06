package oracle;

import com.shopcart.model.Money;
import com.shopcart.shipping.ShippingCalculator;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
public class OracleC06Test {
    @Test void sixtyPaysAndHundredIsFree() {
        ShippingCalculator shipping = new ShippingCalculator();
        assertEquals(Money.of("4.90"), shipping.quote(Money.of("60.00")));
        assertEquals(Money.zero(), shipping.quote(Money.of("100.00")));
    }
}
