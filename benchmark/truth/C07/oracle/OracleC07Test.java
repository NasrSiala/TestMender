package oracle;

import com.shopcart.model.Money;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
public class OracleC07Test {
    @Test void tieRoundsAwayFromZero() {
        assertEquals(Money.of("1.01"), Money.of("1.005"));
        assertEquals(Money.of("0.13"), Money.of("1.25").percent(10));
    }
}
