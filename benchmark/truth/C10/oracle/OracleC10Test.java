package oracle;

import com.shopcart.model.Money;
import com.shopcart.pricing.GiftCard;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;
public class OracleC10Test {
    @Test void builderKeepsTheValue() {
        GiftCard card = GiftCard.builder().code("GIFT10").value(Money.of("10.00")).build();
        assertEquals("GIFT10", card.code());
        assertEquals(Money.of("10.00"), card.value());
    }
}
