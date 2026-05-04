# functions.py
# Backend Perhitungan Rasio & Risiko Portofolio

import yfinance as yf
import numpy as np
import pandas as pd
from scipy.stats import jarque_bera  

def calculate_portfolio_metrics(tickers, weights, start_date, end_date,
                                risk_free_rate):
    weights = np.array(weights)
    weights = weights / weights.sum()  # Normalisasi total bobot = 1

    # === 1. AMBIL DATA SAHAM ===
    data = yf.download(tickers, start=start_date, end=end_date, progress=False)['Close'].dropna()
    if isinstance(data, pd.Series):
        data = data.to_frame()
    returns = np.log(data / data.shift(1)).dropna()

    # === 2. RETURN PORTOFOLIO ===
    Rp_daily = returns.dot(weights)

    # === 3. DATA IHSG ===
    ihsg = yf.download('^JKSE', start=start_date, end=end_date, progress=False)['Close'].dropna()
    ihsg_returns = np.log(ihsg / ihsg.shift(1)).dropna()

    # === 4. SINKRONISASI TANGGAL ===
    combined = pd.concat([Rp_daily, ihsg_returns], axis=1).dropna()
    combined.columns = ['portfolio', 'market']
    Rp_daily = combined['portfolio']
    Rm_daily = combined['market']

    # === 5. CUMULATIVE RETURN ===
    full_period = Rp_daily.dropna()
    if not full_period.empty:
        # cumulative return total periode
        cumulative_return = float(np.exp(full_period.sum()) - 1)
    else:
        cumulative_return = np.nan

    # === 6. BETA ===
    beta = Rp_daily.cov(Rm_daily) / Rm_daily.var()

    # === 7. RETURN TAHUNAN ===
    Rp_annual = np.exp(Rp_daily.mean() * 252) - 1
    Rm_annual = np.exp(Rm_daily.mean() * 252) - 1

    # === 8. ALPHA ===
    alpha = Rp_annual - (risk_free_rate + beta * (Rm_annual - risk_free_rate))

    # === 9. SHARPE RATIO ===
    stdev_annual = Rp_daily.std() * np.sqrt(252)
    sharpe = (Rp_annual - risk_free_rate) / stdev_annual

    # === 10. SORTINO RATIO ===
    target_return = risk_free_rate / 252
    downside = np.minimum(0, Rp_daily - target_return)
    downside_deviation = np.sqrt(np.mean(downside ** 2)) * np.sqrt(252)
    sortino = (Rp_annual - risk_free_rate) / downside_deviation

    # === 11. TREYNOR RATIO ===
    treynor = np.nan if abs(beta) < 1e-6 else (Rp_annual - risk_free_rate) / beta

    # === 12. VOLATILITAS ===
    volatility_annual = Rp_daily.std() * np.sqrt(252)

    # === 13. MAX DRAWDOWN ===
    cumulative = np.exp(Rp_daily.cumsum())
    peak = cumulative.cummax()
    drawdown = (cumulative - peak) / peak
    max_drawdown = drawdown.min()

    # === 14. KOMPOSISI SAHAM ===
    kontribusi_return = returns.mean() * 252 * weights
    diversifikasi = weights / weights.sum()

    # === 15. VALUE AT RISK (VaR) & CVaR ===
    VaR_95_normal = np.nan
    VaR_99_normal = np.nan
    VaR_95_hist   = np.nan
    VaR_99_hist   = np.nan
    CVaR_95       = np.nan
    CVaR_99       = np.nan
    p_value       = np.nan

    # --- Minimal observasi untuk VaR/CVaR ---
    MIN_OBS_VAR_95 = 100
    MIN_OBS_VAR_99 = 100

    rp_clean = Rp_daily.dropna()
    n_obs = int(len(rp_clean))

    var_status = {
        "n_obs": n_obs,
        "min_95": MIN_OBS_VAR_95,
        "min_99": MIN_OBS_VAR_99,
        "can_95": n_obs >= MIN_OBS_VAR_95,
        "can_99": n_obs >= MIN_OBS_VAR_99,
        "tail_positive_95": False,
        "tail_positive_99": False,
    }

    try:
        mean_ret = Rp_daily.mean()
        std_ret  = Rp_daily.std()

        # jika std NaN atau 0 (data kurang / konstan), biarkan nan
        if np.isfinite(std_ret) and std_ret > 0:

            # =========================
            # 95% (hanya jika data cukup)
            # =========================
            if var_status["can_95"]:
                # Parametric (Normal) VaR (1-day)
                VaR_95_normal = -(mean_ret - 1.65 * std_ret)
                VaR_95_normal = max(0.0, VaR_95_normal)

                # Historical VaR (1-day) - tetap rumus lama
                VaR_95_hist = -np.percentile(rp_clean, 5)

                # Jika VaR_hist < 0 -> kuantil return masih positif -> tidak ada loss
                if VaR_95_hist < 0:
                    var_status["tail_positive_95"] = True
                    VaR_95_hist = 0.0
                    CVaR_95 = 0.0
                else:
                    # CVaR (Expected Shortfall) (1-day) - tetap rumus lama
                    CVaR_95 = (-Rp_daily[Rp_daily <= -VaR_95_hist].mean()
                            if np.any(Rp_daily <= -VaR_95_hist) else np.nan)
                    CVaR_95 = max(0.0, CVaR_95) if np.isfinite(CVaR_95) else CVaR_95

            # =========================
            # 99% (hanya jika data cukup)
            # =========================
            if var_status["can_99"]:
                VaR_99_normal = -(mean_ret - 2.33 * std_ret)
                VaR_99_normal = max(0.0, VaR_99_normal)

                VaR_99_hist = -np.percentile(rp_clean, 1)

                if VaR_99_hist < 0:
                    var_status["tail_positive_99"] = True
                    VaR_99_hist = 0.0
                    CVaR_99 = 0.0
                else:
                    CVaR_99 = (-Rp_daily[Rp_daily <= -VaR_99_hist].mean()
                            if np.any(Rp_daily <= -VaR_99_hist) else np.nan)
                    CVaR_99 = max(0.0, CVaR_99) if np.isfinite(CVaR_99) else CVaR_99

            # Normality test (opsional) - hanya kalau data cukup
            if n_obs >= 30:
                stat, p_value = jarque_bera(rp_clean.sample(min(n_obs, 5000)))

    except Exception:
        # variabel sudah np.nan, jadi cukup lewat
        pass
    # === 16. OUTPUT ===
    return {
        # Time-series
        'Rp_daily': Rp_daily,
        'Rm_daily': Rm_daily,
        'Tanggal': combined.index,
        'DrawdownSeries': drawdown,
        'CumulativeSeries': cumulative,

        # Ringkasan
        'Rp_annual': Rp_annual,
        'Rm_annual': Rm_annual,
        'Sharpe': sharpe,
        'Sortino': sortino,
        'Treynor': treynor,
        'Alpha': alpha,
        'Beta': beta,
        'Volatility': volatility_annual,
        'MaxDrawdown': max_drawdown,
        'CumulativeReturn': cumulative_return,

        # Komposisi
        'KontribusiReturn': kontribusi_return,
        'Diversifikasi': diversifikasi,

        # VaR + CVaR results
        'VaR_Normal_95': VaR_95_normal,
        'VaR_Normal_99': VaR_99_normal,
        'VaR_Hist_95': VaR_95_hist,
        'VaR_Hist_99': VaR_99_hist,
        'CVaR_95': CVaR_95,
        'CVaR_99': CVaR_99,
        'Normality_pvalue': p_value,
        'VaR_CVaR_Status': var_status,
    }

# =========================================================
# HELPER FUNCTIONS TAMBAHAN (untuk dipanggil di main.py)
# =========================================================

def compute_nominal_summary(Rp_daily: pd.Series, nominal: float):
    """
    Menghitung ringkasan nominal investasi berdasarkan deret return harian.
    
    """
    if nominal is None or nominal <= 0 or Rp_daily is None or len(Rp_daily) == 0:
        return {
            'TotalReturn': np.nan,
            'TotalValue': np.nan,
            'GainLoss': np.nan,
            'GainPct': np.nan,
            'DailyMeanNominal': np.nan,
        }

    total_return = np.exp(Rp_daily.sum()) - 1
    total_value = nominal * (1 + total_return)
    gain_loss = total_value - nominal
    gain_pct = (gain_loss / nominal) * 100
    daily_mean = Rp_daily.mean() * nominal

    return {
        'TotalReturn': total_return,
        'TotalValue': total_value,
        'GainLoss': gain_loss,
        'GainPct': gain_pct,
        'DailyMeanNominal': daily_mean,
    }

def compute_period_drawdown_and_calmar(Rp_daily: pd.Series,
                                       drawdown_series: pd.Series,
                                       days: int | None = None):
    """
    Menghitung max drawdown dan Calmar Ratio untuk subset hari terakhir (days).
    Jika days=None, gunakan seluruh periode.
    """
    if Rp_daily is None or drawdown_series is None:
        return np.nan, np.nan

    dd = drawdown_series
    ret = Rp_daily

    if days is not None:
        dd = dd.tail(days)
        ret = ret.tail(days)

    dd = dd.dropna()
    ret = ret.dropna()

    if dd.empty or ret.empty:
        return np.nan, np.nan

    max_drawdown_period = dd.min()
    Rp_annual_period = ret.mean() * 252
    calmar_period = (Rp_annual_period / abs(max_drawdown_period)
                     if max_drawdown_period != 0 else np.nan)

    return max_drawdown_period, calmar_period

