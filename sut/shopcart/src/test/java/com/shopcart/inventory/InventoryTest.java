package com.shopcart.inventory;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

class InventoryTest {

    @Test
    void reserveDecrementsAvailable() {
        Inventory inventory = stocked();
        inventory.reserve("BOOK", 2);
        assertEquals(3, inventory.available("BOOK"));
    }

    @Test
    void insufficientStockNamesTheSku() {
        Inventory inventory = stocked();
        InsufficientStockException error = assertThrows(
                InsufficientStockException.class, () -> inventory.reserve("BOOK", 9));
        assertEquals("stock insuffisant pour BOOK", error.getMessage());
        assertEquals(5, error.available());
    }

    @Test
    void releaseRestoresAvailable() {
        Inventory inventory = stocked();
        StockReservation hold = inventory.reserve("BOOK", 2);
        inventory.release(hold);
        assertEquals(5, inventory.available("BOOK"));
        assertEquals(0, inventory.reserved("BOOK"));
    }

    @Test
    void confirmRemovesTheHold() {
        Inventory inventory = stocked();
        StockReservation hold = inventory.reserve("BOOK", 2);
        inventory.confirm(hold);
        assertEquals(0, inventory.reserved("BOOK"));
        assertEquals(3, inventory.available("BOOK"));
    }

    @Test
    void releaseWithoutHoldFails() {
        Inventory inventory = stocked();
        StockReservation ghost = new StockReservation("BOOK", 1);
        assertThrows(IllegalStateException.class, () -> inventory.release(ghost));
    }

    @Test
    void rejectsZeroQuantity() {
        Inventory inventory = stocked();
        assertThrows(IllegalArgumentException.class, () -> inventory.reserve("BOOK", 0));
    }

    @Test
    void secondReserveSeesTheReducedStock() {
        Inventory inventory = stocked();
        inventory.reserve("BOOK", 4);
        assertThrows(InsufficientStockException.class, () -> inventory.reserve("BOOK", 2));
    }

    @Test
    void restockAddsUnits() {
        Inventory inventory = stocked();
        inventory.restock("BOOK", 2);
        assertEquals(7, inventory.available("BOOK"));
    }

    private static Inventory stocked() {
        Inventory inventory = new Inventory();
        inventory.receive("BOOK", 5);
        return inventory;
    }
}
