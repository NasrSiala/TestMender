package oracle;

import com.shopcart.model.GiftCard;
import com.shopcart.model.Money;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
public class OracleC04Test {
    @Test void keepsCodeAndValue() {
        GiftCard card = new GiftCard("GIFT10", Money.of("10.00"));
        assertEquals("GIFT10", card.code());
        assertEquals(Money.of("4.00"), card.appliedTo(Money.of("4.00")));
    }
}
