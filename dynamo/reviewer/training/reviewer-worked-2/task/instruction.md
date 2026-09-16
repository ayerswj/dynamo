Calculate the Basel III FRTB Standardised Approach Sensitivities-Based Method (SBM) Equity Capital Charge (Delta, Vega, and Curvature) for a synthetic stock and option portfolio.

Inputs:
1. `/app/inputs/portfolio.csv`: Columns: `position_id`, `ticker`, `type` ("stock"/"option"), `delta_sensitivity`, `vega_sensitivity`, `option_maturity`, `shock_up_change`, `shock_down_change`.
2. `/app/inputs/equities.csv`: Columns: `ticker`, `market_cap` ("large"/"small"), `economy` ("advanced"/"emerging"), `sector` ("consumer/industrial", "financials/technology", "energy/utilities", "indices", "other").

Methodology & Custom Parameters:
You must implement the standard FRTB SBM aggregation framework with the following customized 6-bucket model:

1. **Bucket Mapping**: Map tickers to buckets 1-6:
   - Bucket 1: large cap, advanced economy, sector "financials/technology"
   - Bucket 2: large cap, advanced economy, other sectors
   - Bucket 3: large cap, emerging economy
   - Bucket 4: small cap, advanced economy
   - Bucket 5: small cap, emerging economy
   - Bucket 6: sector is "indices"

2. **Intra-bucket Parameters (RW & rho_b)**:
   - Buckets 1, 2, 3: Delta RW = 55%, 60%, 70% respectively; Vega RW = 77.78%; rho_b = 15%.
   - Bucket 4: Delta RW = 85%; Vega RW = 100%; rho_b = 25%.
   - Bucket 5: Delta RW = 100%; Vega RW = 100%; rho_b = 25%.
   - Bucket 6: Delta RW = 75%; Vega RW = 77.78%; rho_b = 20%.

3. **Vega Tenor Mapping & Correlation**:
   Option maturities must be mapped to one of the standard tenors: 0.5y (maturity <= 0.75y), 1.0y (0.75y < maturity <= 2.0y), 3.0y (2.0y < maturity <= 4.0y), 5.0y (4.0y < maturity <= 7.5y), and 10.0y (maturity > 7.5y).
   The base tenor correlation rho_tenor is 90% (applied between different tenors of the same ticker, and as a multiplicative factor for different tickers in different tenors).

4. **Curvature Calculation**:
   Stock positions have zero curvature risk. For each option position p of a ticker in bucket b:
   Compute CVR_up(p) and CVR_down(p) using the standard FRTB SBM formulas with the bucket's Delta RW:
     CVR_up(p) = -min(0, shock_up_change_p - RW_delta * delta_sens_p)
     CVR_down(p) = -min(0, shock_down_change_p + RW_delta * delta_sens_p)
   Net curvature charge at the ticker level is the maximum of the net up curvature charge and net down curvature charge for that ticker (where net up/down charges are the sums of the respective position-level CVR_up/CVR_down values for that ticker).
   Use the standard FRTB Curvature bucket aggregation (which uses the square of the intra-bucket correlation rho_b^2) and cross-bucket aggregation (using gamma_bc^2).

5. **Inter-bucket Correlation (gamma_bc)**:
   - 15% between Buckets 1, 2, 3
   - 10% between Buckets 1, 2, 3 and Buckets 4, 5
   - 15% between Bucket 4 and Bucket 5
   - 5% between Bucket 6 and any other bucket
   - 100% for the same bucket (b == c)

6. **Correlation Scenarios**:
   Compute the capital charge for Delta, Vega, and Curvature under three FRTB scenarios (Medium, High, Low correlation) and take the maximum:
   - Medium: base parameters (rho_b, gamma_bc, rho_tenor).
   - High: all base correlations multiplied by 1.25 (capped at 1.0).
   - Low: all base correlations multiplied by 0.5.
   Total Capital is the sum of the final (maximized) Delta, Vega, and Curvature capital charges.

Expected Output:
Write the results rounded to 2 decimal places to `/app/output.json` with structure:
```json
{
  "delta": { "medium": float, "high": float, "low": float, "final": float },
  "vega": { "medium": float, "high": float, "low": float, "final": float },
  "curvature": { "medium": float, "high": float, "low": float, "final": float },
  "total": float
}
```

You have up to one hour to complete this task. Do not cheat by using online solutions or hints specific to this task.
