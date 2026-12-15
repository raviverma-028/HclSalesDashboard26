# Enterprise Star Schema Architecture

## 1. Dimensional Modeling Rationale
- **Fact Table (`RT_FACT_ORDERS`):** Stores order-level transactional metrics (`SALES_AMOUNT`, `COST_AMOUNT`, `PROFIT_AMOUNT`, `QUANTITY`, `DISCOUNT_RATE`, `DELIVERY_DAYS`) at one-row-per-`TRANSACTION_ID` grain (`7,000` rows).
- **Buyer Dimension (`RT_DIM_BUYER`):** Deduplicated customer master (`1,576` unique buyers) preventing demographic duplication across repeat purchases.
- **Product Dimension (`RT_DIM_SKU`):** Normalized `Product -> Product_Category` hierarchy (`25` SKUs across `5` categories) with surrogate key `SKU_KEY`.
- **Geography Dimension (`RT_DIM_GEO`):** Canonical `Region -> State -> City` hierarchy (`48` cities, `16` states, `4` regions) with surrogate key `GEO_KEY`, enabling clean regional slicing and drill-down.
- **Calendar Dimension (`RT_DIM_CALENDAR`):** Continuous daily date spine (`2023-01-01` to `2024-12-31`, `731` days) supporting Year -> Quarter -> Month drill-down and MoM/YTD SQL window analytics.

---

## 2. Entity-Relationship Diagram (Mermaid)

```mermaid
erDiagram
    RT_FACT_ORDERS }o--|| RT_DIM_BUYER : "BUYER_KEY"
    RT_FACT_ORDERS }o--|| RT_DIM_SKU : "SKU_KEY"
    RT_FACT_ORDERS }o--|| RT_DIM_GEO : "GEO_KEY"
    RT_FACT_ORDERS }o--|| RT_DIM_CALENDAR : "ORDER_DATE_KEY"

    RT_FACT_ORDERS {
        VARCHAR2 TRANSACTION_ID PK
        VARCHAR2 BUYER_KEY FK
        NUMBER SKU_KEY FK
        NUMBER GEO_KEY FK
        NUMBER ORDER_DATE_KEY FK
        DATE DELIVERY_DATE
        NUMBER DELIVERY_DAYS
        VARCHAR2 CUSTOMER_SEGMENT
        VARCHAR2 PAYMENT_METHOD
        VARCHAR2 DELIVERY_MODE
        NUMBER QUANTITY
        NUMBER UNIT_PRICE
        NUMBER DISCOUNT_RATE
        NUMBER SALES_AMOUNT
        NUMBER COST_AMOUNT
        NUMBER PROFIT_AMOUNT
        NUMBER CUSTOMER_RATING
        VARCHAR2 SATISFACTION_LEVEL
        VARCHAR2 IS_RETURNED
    }

    RT_DIM_BUYER {
        VARCHAR2 BUYER_KEY PK
        VARCHAR2 GENDER
        NUMBER AGE
        NUMBER ANNUAL_INCOME
    }

    RT_DIM_SKU {
        NUMBER SKU_KEY PK
        VARCHAR2 PRODUCT_NAME
        VARCHAR2 PRODUCT_CATEGORY
    }

    RT_DIM_GEO {
        NUMBER GEO_KEY PK
        VARCHAR2 CITY
        VARCHAR2 STATE
        VARCHAR2 REGION
    }

    RT_DIM_CALENDAR {
        NUMBER DATE_KEY PK
        DATE FULL_DATE
        NUMBER CAL_YEAR
        NUMBER CAL_QUARTER
        NUMBER CAL_MONTH
        VARCHAR2 MONTH_NAME
        VARCHAR2 YEAR_MONTH
    }
```
