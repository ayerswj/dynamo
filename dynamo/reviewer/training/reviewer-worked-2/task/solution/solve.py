import csv
import math
import json
import os

def solve():
    equities_path = "/app/inputs/equities.csv"
    portfolio_path = "/app/inputs/portfolio.csv"
    output_path = "/app/output.json"

    # 1. Parse equities
    equities = {}
    if not os.path.exists(equities_path):
        raise FileNotFoundError(f"Equities file not found at {equities_path}")
        
    with open(equities_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            ticker = row['ticker']
            equities[ticker] = {
                'market_cap': row['market_cap'],
                'economy': row['economy'],
                'sector': row['sector']
            }

    # 2. Map equities to buckets
    def map_bucket(eq):
        if eq['sector'] == 'indices':
            return 6
        if eq['market_cap'] == 'large' and eq['economy'] == 'advanced':
            if eq['sector'] == 'financials/technology':
                return 1
            else:
                return 2
        if eq['market_cap'] == 'large' and eq['economy'] == 'emerging':
            return 3
        if eq['market_cap'] == 'small' and eq['economy'] == 'advanced':
            return 4
        if eq['market_cap'] == 'small' and eq['economy'] == 'emerging':
            return 5
        raise ValueError(f"Unable to map equity: {eq}")

    for ticker, eq in equities.items():
        eq['bucket'] = map_bucket(eq)

    # 3. Parse portfolio positions and perform netting
    delta_net = {ticker: 0.0 for ticker in equities}
    vega_net = {} # key: (ticker, tenor)
    
    # Curvature netting tracks net up and net down changes
    cvr_net_up = {ticker: 0.0 for ticker in equities}
    cvr_net_down = {ticker: 0.0 for ticker in equities}

    def map_tenor(maturity):
        if maturity is None:
            return None
        if maturity <= 0.75:
            return "0.5y"
        elif maturity <= 2.0:
            return "1.0y"
        elif maturity <= 4.0:
            return "3.0y"
        elif maturity <= 7.5:
            return "5.0y"
        else:
            return "10.0y"

    # Define risk weight and intra-bucket correlation rules
    bucket_rules = {
        1: {"delta_rw": 0.55, "vega_rw": 0.7778, "rho": 0.15},
        2: {"delta_rw": 0.60, "vega_rw": 0.7778, "rho": 0.15},
        3: {"delta_rw": 0.70, "vega_rw": 0.7778, "rho": 0.15},
        4: {"delta_rw": 0.85, "vega_rw": 1.00, "rho": 0.25},
        5: {"delta_rw": 1.00, "vega_rw": 1.00, "rho": 0.25},
        6: {"delta_rw": 0.75, "vega_rw": 0.7778, "rho": 0.20}
    }

    if not os.path.exists(portfolio_path):
        raise FileNotFoundError(f"Portfolio file not found at {portfolio_path}")

    with open(portfolio_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            ticker = row['ticker']
            if ticker not in equities:
                continue
                
            delta_sens = float(row['delta_sensitivity'] or 0.0)
            delta_net[ticker] += delta_sens
            
            vega = float(row['vega_sensitivity'] or 0.0)
            if vega != 0.0:
                mat = float(row['option_maturity']) if row['option_maturity'] else None
                tenor = map_tenor(mat)
                key = (ticker, tenor)
                vega_net[key] = vega_net.get(key, 0.0) + vega
                
            # Curvature calculation
            if row['type'] == 'option':
                b = equities[ticker]['bucket']
                rw_delta = bucket_rules[b]['delta_rw']
                shock_up = float(row['shock_up_change'] or 0.0)
                shock_down = float(row['shock_down_change'] or 0.0)
                
                cvr_up = -min(0.0, shock_up - rw_delta * delta_sens)
                cvr_down = -min(0.0, shock_down + rw_delta * delta_sens)
                
                cvr_net_up[ticker] += cvr_up
                cvr_net_down[ticker] += cvr_down

    cvr_ticker = {}
    for ticker in equities:
        cvr_ticker[ticker] = max(cvr_net_up[ticker], cvr_net_down[ticker])

    # 4. Base inter-bucket correlation matrix
    gamma_base = {
        (1, 2): 0.15, (2, 1): 0.15,
        (1, 3): 0.15, (3, 1): 0.15,
        (2, 3): 0.15, (3, 2): 0.15,
        (1, 4): 0.10, (4, 1): 0.10,
        (1, 5): 0.10, (5, 1): 0.10,
        (2, 4): 0.10, (4, 2): 0.10,
        (2, 5): 0.10, (5, 2): 0.10,
        (3, 4): 0.10, (4, 3): 0.10,
        (3, 5): 0.10, (5, 3): 0.10,
        (4, 5): 0.15, (5, 4): 0.15,
        (1, 6): 0.05, (6, 1): 0.05,
        (2, 6): 0.05, (6, 2): 0.05,
        (3, 6): 0.05, (6, 3): 0.05,
        (4, 6): 0.05, (6, 4): 0.05,
        (5, 6): 0.05, (6, 5): 0.05
    }

    def get_gamma(b, c, corr_scenario):
        if b == c:
            return 1.0
        base = gamma_base.get((b, c), 0.0)
        if corr_scenario == 'medium':
            return base
        elif corr_scenario == 'high':
            return min(1.25 * base, 1.0)
        elif corr_scenario == 'low':
            return 0.5 * base
        return base

    # 5. Calculate capital charges
    def calc_delta_capital_charge(corr_scenario):
        rho_scaled = {}
        for b, rules in bucket_rules.items():
            base_rho = rules['rho']
            if corr_scenario == 'medium':
                rho_scaled[b] = base_rho
            elif corr_scenario == 'high':
                rho_scaled[b] = min(1.25 * base_rho, 1.0)
            elif corr_scenario == 'low':
                rho_scaled[b] = 0.5 * base_rho

        WS = {}
        for ticker in equities:
            b = equities[ticker]['bucket']
            rw = bucket_rules[b]["delta_rw"]
            sens = delta_net[ticker]
            WS[ticker] = rw * sens

        K = {}
        S = {}
        for b in range(1, 7):
            tickers_in_b = [t for t in equities if equities[t]['bucket'] == b]
            if not tickers_in_b:
                K[b] = 0.0
                S[b] = 0.0
                continue
                
            sum_ws_sq = sum(WS[t]**2 for t in tickers_in_b)
            sum_cross = 0.0
            rho = rho_scaled[b]
            for i in range(len(tickers_in_b)):
                for j in range(len(tickers_in_b)):
                    if i != j:
                        t_i = tickers_in_b[i]
                        t_j = tickers_in_b[j]
                        sum_cross += rho * WS[t_i] * WS[t_j]
                        
            kb_val = math.sqrt(max(0.0, sum_ws_sq + sum_cross))
            K[b] = kb_val
            sum_ws = sum(WS[t] for t in tickers_in_b)
            S[b] = max(-kb_val, min(sum_ws, kb_val))

        sum_kb_sq = sum(K[b]**2 for b in range(1, 7))
        sum_cross_bucket = 0.0
        for b in range(1, 7):
            for c in range(1, 7):
                if b != c:
                    gamma = get_gamma(b, c, corr_scenario)
                    sum_cross_bucket += gamma * S[b] * S[c]
                    
        capital = math.sqrt(max(0.0, sum_kb_sq + sum_cross_bucket))
        return capital

    def calc_vega_capital_charge(corr_scenario):
        rho_scaled = {}
        for b, rules in bucket_rules.items():
            base_rho = rules['rho']
            if corr_scenario == 'medium':
                rho_scaled[b] = base_rho
            elif corr_scenario == 'high':
                rho_scaled[b] = min(1.25 * base_rho, 1.0)
            elif corr_scenario == 'low':
                rho_scaled[b] = 0.5 * base_rho

        tenor_corr_base = 0.90
        if corr_scenario == 'medium':
            tenor_corr = tenor_corr_base
        elif corr_scenario == 'high':
            tenor_corr = min(1.25 * tenor_corr_base, 1.0)
        elif corr_scenario == 'low':
            tenor_corr = 0.5 * tenor_corr_base

        WS = {} # key: (ticker, tenor)
        for (t, tenor), sens in vega_net.items():
            b = equities[t]['bucket']
            rw = bucket_rules[b]["vega_rw"]
            WS[(t, tenor)] = rw * sens

        K = {}
        S = {}
        for b in range(1, 7):
            rf_in_b = [rf for rf in vega_net if equities[rf[0]]['bucket'] == b]
            if not rf_in_b:
                K[b] = 0.0
                S[b] = 0.0
                continue
                
            sum_ws_sq = sum(WS[rf]**2 for rf in rf_in_b)
            sum_cross = 0.0
            rho_b = rho_scaled[b]
            
            for i in range(len(rf_in_b)):
                for j in range(len(rf_in_b)):
                    if i != j:
                        rf_i = rf_in_b[i]
                        rf_j = rf_in_b[j]
                        ticker_i, tenor_i = rf_i
                        ticker_j, tenor_j = rf_j
                        
                        if ticker_i == ticker_j:
                            corr = tenor_corr
                        elif tenor_i == tenor_j:
                            corr = rho_b
                        else:
                            corr = rho_b * tenor_corr
                            
                        sum_cross += corr * WS[rf_i] * WS[rf_j]
                        
            kb_val = math.sqrt(max(0.0, sum_ws_sq + sum_cross))
            K[b] = kb_val
            sum_ws = sum(WS[rf] for rf in rf_in_b)
            S[b] = max(-kb_val, min(sum_ws, kb_val))

        sum_kb_sq = sum(K[b]**2 for b in range(1, 7))
        sum_cross_bucket = 0.0
        for b in range(1, 7):
            for c in range(1, 7):
                if b != c:
                    gamma = get_gamma(b, c, corr_scenario)
                    sum_cross_bucket += gamma * S[b] * S[c]
                    
        capital = math.sqrt(max(0.0, sum_kb_sq + sum_cross_bucket))
        return capital

    def calc_curvature_capital_charge(corr_scenario):
        rho_scaled = {}
        for b, rules in bucket_rules.items():
            base_rho = rules['rho']
            if corr_scenario == 'medium':
                rho_scaled[b] = base_rho
            elif corr_scenario == 'high':
                rho_scaled[b] = min(1.25 * base_rho, 1.0)
            elif corr_scenario == 'low':
                rho_scaled[b] = 0.5 * base_rho

        K = {}
        S = {}
        for b in range(1, 7):
            tickers_in_b = [t for t in equities if equities[t]['bucket'] == b]
            if not tickers_in_b:
                K[b] = 0.0
                S[b] = 0.0
                continue
                
            sum_cvr_sq = sum(cvr_ticker[t]**2 for t in tickers_in_b)
            sum_cross = 0.0
            rho_sq = rho_scaled[b] ** 2
            
            for i in range(len(tickers_in_b)):
                for j in range(len(tickers_in_b)):
                    if i != j:
                        t_i = tickers_in_b[i]
                        t_j = tickers_in_b[j]
                        sum_cross += rho_sq * cvr_ticker[t_i] * cvr_ticker[t_j]
                        
            kb_val = math.sqrt(max(0.0, sum_cvr_sq + sum_cross))
            K[b] = kb_val
            S[b] = sum(cvr_ticker[t] for t in tickers_in_b)

        sum_kb_sq = sum(K[b]**2 for b in range(1, 7))
        sum_cross_bucket = 0.0
        for b in range(1, 7):
            for c in range(1, 7):
                if b != c:
                    gamma_sq = get_gamma(b, c, corr_scenario) ** 2
                    sum_cross_bucket += gamma_sq * S[b] * S[c]
                    
        capital = math.sqrt(max(0.0, sum_kb_sq + sum_cross_bucket))
        return capital

    # 7. Aggregate results across scenarios
    results = {
        'delta': {},
        'vega': {},
        'curvature': {}
    }
    for scenario in ['medium', 'high', 'low']:
        results['delta'][scenario] = round(calc_delta_capital_charge(scenario), 2)
        results['vega'][scenario] = round(calc_vega_capital_charge(scenario), 2)
        results['curvature'][scenario] = round(calc_curvature_capital_charge(scenario), 2)

    results['delta']['final'] = max(results['delta']['medium'], results['delta']['high'], results['delta']['low'])
    results['vega']['final'] = max(results['vega']['medium'], results['vega']['high'], results['vega']['low'])
    results['curvature']['final'] = max(results['curvature']['medium'], results['curvature']['high'], results['curvature']['low'])

    total_capital = round(results['delta']['final'] + results['vega']['final'] + results['curvature']['final'], 2)
    results['total'] = total_capital

    # 8. Write output
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2)

if __name__ == '__main__':
    solve()
