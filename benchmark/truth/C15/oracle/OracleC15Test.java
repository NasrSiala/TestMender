package oracle;

import com.shopcart.model.Money;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
public class OracleC15Test {
    @Test void tenPercentOfTen() {
        assertEquals(Money.of("1.00"), Money.of("10.00").percent(10));
    }
}
