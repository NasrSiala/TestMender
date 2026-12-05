package tn.enis.shopcart.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.math.BigDecimal;

import org.junit.jupiter.api.Test;

public class MoneyTest {
    @Test 
    void keepsTwoDeciamlPlaces(){
        Money money =new Money(new BigDecimal("12.5"));
        assertEquals(new BigDecimal("12.50"), money.amount());
    }
    @Test
    void roundsHalfEvenToEvenDigit() {
        Money money = new Money(new BigDecimal("1.005"));

        assertEquals(new BigDecimal("1.00"), money.amount());
    }

    @Test
    void roundsHalfEvenToNextEvenDigit() {
        Money money = new Money(new BigDecimal("1.015"));

        assertEquals(new BigDecimal("1.02"), money.amount());
    }
    @Test 
    void addsTwoMoneyAmounts() {
        Money money1 = new Money(new BigDecimal("1.00"));
        Money money2 = new Money(new BigDecimal("2.00"));

        Money sum = money1.add(money2);

        assertEquals(new BigDecimal("3.00"), sum.amount());
    }
    @Test 
    void multipliesMoneyByQuantity() {
        Money money = new Money(new BigDecimal("2.50"));
        int quantity = 3;

        Money result = money.multiply(quantity);

        assertEquals(new BigDecimal("7.50"), result.amount());
    }
    @Test
    void rejectsNullAmount() {
        assertThrows(IllegalArgumentException.class,
                () -> new Money(null));
    }
    @Test
    void subtractsTwoAmounts() {
        Money money1 = new Money(new BigDecimal("5.00"));
        Money money2 = new Money(new BigDecimal("3.00"));

        Money result = money1.subtract(money2);

        assertEquals(new BigDecimal("2.00"), result.amount());
    }
    @Test 
    void rejectsNullAmountWhenSubtracting(){
        Money money = new Money(new BigDecimal("100.00"));
        assertThrows(IllegalArgumentException.class,
                () -> money.subtract(null));
    }
}
