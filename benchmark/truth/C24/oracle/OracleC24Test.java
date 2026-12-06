package oracle;

import com.shopcart.model.Money;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
public class OracleC24Test {
    @Test void keepsTheEvenDigit() {
        assertEquals(Money.of("1.00"), Money.of("1.005"));
    }
}
