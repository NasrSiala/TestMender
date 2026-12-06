package tn.enis.shopcart.inventory;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

public class InventoryTest {
    @Test 
    void reservationReducesAvailableQuantity() {
        Inventory inventory = new Inventory(10);
        StockReservation reservation = inventory.reserve(3);
        assertEquals(3, reservation.quantity());
        assertEquals(7, inventory.availableQuantity());
    }
    @Test 
    void canReserveExactlyTheAvailableStock() {
        Inventory inventory = new Inventory(5);
        inventory.reserve(5);
        assertEquals(0, inventory.availableQuantity());
    }
    @Test
    void rejectedReservationPreservesStock() {
        Inventory inventory = new Inventory(5);
        assertThrows(IllegalStateException.class, () -> inventory.reserve(6));
        assertEquals(5, inventory.availableQuantity());
    }
    @ParameterizedTest 
    @ValueSource(ints = {0, -1})
    void rejectsNonPositiveReservationQuantity(int invalidQuantity) {
        Inventory inventory = new Inventory(5   );
        assertThrows(IllegalArgumentException.class, () ->inventory.reserve(invalidQuantity));
        assertEquals(5, inventory.availableQuantity());
    }

    @Test
    void rejectsNegativeInitialStock() {
        assertThrows(IllegalArgumentException.class, () -> new Inventory(-1));
    }

}
