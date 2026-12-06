package oracle;

import com.shopcart.model.Cart;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertThrows;
public class OracleC14Test {
    @Test void rejectsNull() {
        assertThrows(IllegalArgumentException.class, () -> new Cart().add(null, 1));
    }
}
