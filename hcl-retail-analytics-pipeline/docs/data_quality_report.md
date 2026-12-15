# Data Quality & Reconciliation Report

## 1. Pipeline Volume Summary
- **Raw Records Ingested:** 7,084
- **Duplicate `Transaction_ID` Removed:** 84
- **Clean Unique Orders Output:** 7,000
- **Remaining Nulls Across All Columns:** 0

## 2. Anomaly Remediation Log
| Test Case / Issue | Count Fixed | Resolution Strategy |
|---|---:|---|
| Dirty `Region` variants (`Nort`, `Sth`, casing) | 12 -> 4 | Canonical mapping to North, South, East, West |
| Dirty `Gender` variants (`M`, `F`, casing) | 8 -> 2 | Canonical mapping to Male, Female |
| Non-ISO `Order_Date` strings | 483 | Explicit 4-format parser (`YYYY-MM-DD`, `DD-Mon-YYYY`, `DD/MM/YYYY`, `MM-DD-YYYY`) |
| Invalid/Null `Discount` (`<0`, `>1`, `NaN`) | 76 | Algebraic recovery: `1 - Sales / (Qty * Unit_Price)` |
| Out-of-Range `Age` (`<18` or `>90`) + Nulls | 6 + 140 | Customer-level median, fallback to global median |
| Extreme `Income` (`>300k`) + Nulls | 9 + 245 | Customer-level median, fallback to global median |
| `Delivery_Date < Order_Date` + Nulls | 15 + 105 | Replaced using median transit days per `Delivery_Mode` |
| Null `Customer_Rating` / `Satisfaction_Level` | 420 / 175 | Median rating / labeled `'Unknown'` |

## 3. Financial Reconciliation Baseline (CSV Source of Truth)
- **Total Sales:** ₹76,731,189.27
- **Total Profit:** ₹25,127,882.66 (32.75%)
- **Total Units Sold:** 21,068
- **Average Order Value (AOV):** ₹10,961.60
- **Return Rate:** 12.57%
