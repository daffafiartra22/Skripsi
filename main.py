# main.py 
# Layout: Sidebar Input • Summary • Risk & Composition • Visual Analysis

import streamlit as st
import pandas as pd
import yfinance as yf
import plotly.express as px
import plotly.graph_objects as go
import numpy as np

from functions import (
    calculate_portfolio_metrics,
    compute_nominal_summary,
    compute_period_drawdown_and_calmar,
)

# --- SETUP DASHBOARD ---
st.set_page_config(page_title="Basic Portfolio Analyzer", layout="wide")
st.markdown("""
<style>
    body {background-color: #0E1117; color: white;}
    .stMetricLabel, .stMetricValue {color: white !important;}
</style>
""", unsafe_allow_html=True)

# --- SIDEBAR (Input) ---
with st.sidebar:
    st.title("⚙️ Portofolio Input")

    jumlah = st.selectbox("Jumlah saham", range(2, 11), index=3)
    tickers, weights = [], []

    st.markdown("### Input Kode Saham dan Bobot (%)")
    for i in range(jumlah):
        col1, col2 = st.columns([2, 1])
        with col1:
            tickers.append(st.text_input(f"Saham {i+1}", value="BBCA.JK" if i == 0 else ""))
        with col2:
            weights.append(
                st.number_input(
                    f"Bobot {i+1}",
                    min_value=0.0,
                    max_value=100.0,
                    value=round(100/jumlah, 2),
                    key=f"w{i}",
                )
            )

    weights = [w/100 for w in weights]
    nominal = st.number_input("Nominal Investasi (opsional)", min_value=0.0, value=0.0, step=100000.0)
    st.session_state['nominal'] = nominal
    st.markdown("### Tingkat Bebas Risiko")
    rf_percent = st.number_input(
        "Tingkat Bebas Risiko (%)",
        min_value=0.0,
        max_value=100.0,
        value=5.0,
        step=0.25,
        help="Masukkan dalam persen per tahun (contoh: 6.25)."
    )
    risk_free_rate = rf_percent / 100
    st.session_state['risk_free_rate'] = risk_free_rate

    st.markdown("### Rentang Waktu Analisis")
    user_start = pd.to_datetime(st.date_input("Tanggal Mulai", value=pd.to_datetime("2023-01-01")))
    end_date = pd.to_datetime(st.date_input("Tanggal Akhir"))

    if st.button("🔍 Hitung Kinerja & Risiko"):
        feasible_start = user_start
        ticker_dates = {}

        for ticker in tickers:
            try:
                data = yf.download(ticker, start="2005-01-01", end=end_date, progress=False)['Close'].dropna()
                if not data.empty:
                    first_date = data.index.min()
                    ticker_dates[ticker] = first_date
                    if first_date > feasible_start:
                        feasible_start = first_date
                else:
                    st.warning(f"⚠️ Tidak ada data untuk {ticker}.")
            except Exception as e:
                st.warning(f"⚠️ Gagal mengambil data {ticker}: {e}")

        for ticker, first_date in ticker_dates.items():
            if first_date > user_start:
                st.warning(
                    f"{ticker} tidak punya data sebelum {first_date.date()}. "
                    f"Analisis disamakan ke {feasible_start.date()}."
                )

        result = calculate_portfolio_metrics(
            tickers, weights, feasible_start, end_date,
            risk_free_rate=risk_free_rate
        )
        st.session_state['result'] = result
        st.session_state['feasible_start'] = feasible_start


# --- HASIL ---
result = st.session_state.get('result')
nominal = st.session_state.get('nominal', 0.0)

# Jika belum klik tombol analisis → tampilkan halaman utama (landing page)
if not result:
    st.markdown("""
    <div style='background-color:#0E1117; padding:40px 50px; border-radius:12px; text-align:justify;'>
        <h2 style='color:#00BFFF; text-align:center;'>Dashboard Analisa Portofolio</h2>
        <p style='color:#CCCCCC; font-size:16px; text-align:center;'>
            Selamat datang di <b>Dashboard Analisa Portofolio</b> — alat bantu interaktif untuk menganalisis kinerja dan risiko portofolio saham Anda.
        </p>
        <hr style='border: 1px solid #222; margin: 20px 0;'>
        <p style='color:#AAAAAA; font-size:15px;'>
            Dashboard ini membantu Anda memahami performa investasi dengan pendekatan kuantitatif menggunakan indikator seperti
            <b>Return, Alpha, Beta, Sharpe, Sortino, Treynor, Volatilitas, Drawdown, Value at Risk dan Conditional Value at Risk</b>. 
        </p>
        <p style='color:#AAAAAA; font-size:15px;'>
            Untuk memulai analisis:
            <ol style='color:#AAAAAA;'>
                <li>Buka menu <b>Sidebar</b> di sisi kiri layar.</li>
                <li>Masukkan <b>kode saham</b> dan <b>persentase bobot</b> portofolio Anda.</li>
                <li>Pilih <b>rentang waktu analisis</b> yang diinginkan.</li>
                <li>Klik tombol <b>"🔍 Hitung Kinerja & Risiko"</b> untuk menampilkan hasil analisis lengkap.</li>
            </ol>
        </p>
        <div style='background-color:#1E1E1E; padding:20px; border-radius:10px; margin-top:20px;'>
            <h4 style='color:#FFD700;'>💡 Catatan:</h4>
            <p style='color:#CCCCCC; font-size:14px;'>
                - Analisis menggunakan data historis harga penutupan harian dari <b>Yahoo Finance</b>.<br>
                - Portofolio Anda akan dibandingkan dengan <b>IHSG (JKSE)</b> sebagai benchmark pasar.<br>
                - Semua perhitungan berbasis <b>log-return harian</b> dan diannualisasi (252 hari perdagangan).
            </p>
        </div>
        <p style='color:#888; font-size:20px; text-align:center; margin-top:40px;'>
            © Dashboard Analisa Portofolio | Muhammad Khoiruddin Daffa Fiartra 
        </p>
    </div>
    """, unsafe_allow_html=True)

else:
    # === MAIN CONTENT ===
    tab1, tab2 = st.tabs([
        "Return & Ratio",
        "Risk"
    ])

    # --- TAB 1: SUMMARY ---
    with tab1:
        st.subheader("Return & Rasio")

        # === Ambil hasil utama ===
        Rp_annual = result['Rp_annual']
        Alpha = result['Alpha']
        Sharpe = result['Sharpe']
        Sortino = result['Sortino']
        Beta = result['Beta']
        Treynor = result['Treynor']
        Rp_daily = result['Rp_daily']

        # === CSS ===
        st.markdown("""
        <style>
        .metric-card {
            background-color: #1E1E1E;
            padding: 18px 20px;
            border-radius: 12px;
            margin-bottom: 18px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.4);
            transition: 0.3s;
        }
        .metric-card:hover {
            box-shadow: 0 0 10px rgba(0,191,255,0.4);
            transform: translateY(-3px);
        }
        .metric-title {
            font-size: 18px;
            font-weight: bold;
            color: #00BFFF;
        }
        .metric-value {
            font-size: 26px;
            font-weight: 700;
            color: white;
            margin-top: -4px;
        }
        .metric-desc {
            font-size: 14px;
            color: #CCCCCC;
        }
        .metric-int {
            font-size: 13px;
            font-style: italic;
            color: #AAAAAA;
        }
        </style>
        """, unsafe_allow_html=True)

        # === Fungsi bantu ===
        def interpret_card(title, value, good_cond, bad_cond, text_good, text_bad, desc):
            if good_cond:
                color, icon = "#3CB371", "📈"
                interpret = text_good
            elif bad_cond:
                color, icon = "#FF6347", "📉"
                interpret = text_bad
            else:
                color, icon = "#FFD700", "⚠️"
                interpret = "Nilai netral – perlu pengamatan lebih lanjut."
            return color, icon, interpret, desc

       # =====================================================
        # 1️⃣  CARD RETURN + CHART RETURN HARIAN + KONTRIBUSI SAHAM + INTERPRETASI NOMINAL
        # =====================================================
        color, icon, interpret, desc = interpret_card(
            "Return Tahunan", Rp_annual,
            Rp_annual > 0, Rp_annual < 0,
            "Portofolio menunjukkan pertumbuhan positif sepanjang tahun.",
            "Portofolio mengalami penurunan nilai tahunan.",
            "Menggambarkan tingkat keuntungan rata-rata portofolio selama satu tahun."
        )

        with st.container():
            # --- Card Return Tahunan (Annualized) ---
            st.markdown(f"""
            <div class="metric-card" style="border-left:6px solid {color};">
                <div class="metric-title">{icon} Return Tahunan </div>
                <div class="metric-value">{Rp_annual*100:.2f}%</div>
                <div class="metric-desc">{desc}</div>
                <div class="metric-int">{interpret}</div>
            </div>
            """, unsafe_allow_html=True)

            # === ➕ CARD: CUMULATIVE RETURN (periode penuh yang dipilih di sidebar) ===
            full_period = Rp_daily.dropna()
            if not full_period.empty:
                cum_total = result.get('CumulativeReturn', np.nan)

                color_cum, icon_cum, interpret_cum, desc_cum = interpret_card(
                    "Cumulative Return", cum_total,
                    cum_total > 0, cum_total < 0,
                    "Total pertumbuhan portofolio pada periode terpilih positif.",
                    "Total pertumbuhan portofolio pada periode terpilih negatif.",
                    "Total kenaikan/penurunan sejak tanggal awal hingga akhir (tanpa annualisasi)."
                )
                st.markdown(f"""
                <div class="metric-card" style="border-left:6px solid {color_cum};">
                    <div class="metric-title">{icon_cum} Return Kumulatif</div>
                    <div class="metric-value">{cum_total*100:.2f}%</div>
                    <div class="metric-desc">{desc_cum}</div>
                    <div class="metric-int">{interpret_cum}</div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.info("Data belum tersedia untuk menghitung Return Kumulatif.")

            # === GRAFIK RETURN HARIAN (perbaikan: pakai log-return) ===
            range_rt = st.selectbox("Rentang waktu Return Harian:", ["All", "1Y", "6M", "3M", "1M"], key="ret_daily")
            data_rt = Rp_daily.dropna()
            if range_rt != "All":
                days = {"1Y":252, "6M":126, "3M":63, "1M":21}[range_rt]
                data_rt = data_rt.tail(days)

            cum_df = pd.DataFrame({
                'Tanggal': data_rt.index,
                'Indeks': np.exp(data_rt.cumsum()).values  # log return → indeks kumulatif
            })
            fig_rt = px.line(
                cum_df, x='Tanggal', y='Indeks',
                title=f"Pergerakan Nilai Portofolio ({range_rt})",
                labels={'Tanggal':'Tanggal','Indeks':'Indeks Pertumbuhan'}
            )
            fig_rt.update_traces(line_color='#00BFFF')
            fig_rt.update_layout(template='plotly_dark', height=280, margin=dict(l=30,r=30,t=50,b=30))
            st.plotly_chart(fig_rt, use_container_width=True)

        # =========================================================
        # 💹 KONTRIBUSI RETURN & KOMPOSISI SAHAM (dipindah dari Tab 2)
        # =========================================================
        st.markdown("### Kontribusi Return & Komposisi Saham")

        colA, colB = st.columns(2)

        with colA:
            kontribusi = pd.DataFrame({
                'Saham': tickers,
                'Kontribusi': result['KontribusiReturn'] * 100
            }).sort_values('Kontribusi', ascending=True)

            fig_bar = px.bar(
                kontribusi, x='Kontribusi', y='Saham', orientation='h',
                text=kontribusi['Kontribusi'].apply(lambda x: f"{x:.2f}%"),
                title="Kontribusi Return Tahunan per Saham",
                color='Kontribusi',
                color_continuous_scale=['#FF6B6B', '#00C49F']
            )
            fig_bar.update_layout(
                template='plotly_dark', height=300,
                xaxis_title="Kontribusi (%)", yaxis_title=None,
                showlegend=False
            )
            st.plotly_chart(fig_bar, use_container_width=True)

        with colB:
            fig_pie = px.pie(
                names=tickers, values=result['Diversifikasi'],
                title="Komposisi Bobot Saham", hole=0.4
            )
            fig_pie.update_layout(template='plotly_dark', height=300)
            st.plotly_chart(fig_pie, use_container_width=True)

        # =====================================================
        # 💰 RINGKASAN NILAI INVESTASI
        # =====================================================
        if nominal > 0:
            nominal_summary = compute_nominal_summary(result['Rp_daily'], nominal)
            total_value = nominal_summary['TotalValue']
            gain_loss = nominal_summary['GainLoss']
            gain_pct = nominal_summary['GainPct']
            daily_mean = nominal_summary['DailyMeanNominal']

            color_gain = "#3CB371" if gain_loss > 0 else "#FF6347"
            icon_gain = "💰" if gain_loss > 0 else "⚠️"
            status = "positif 📈" if gain_loss > 0 else "negatif 📉"

            st.markdown(f"""
            <div style='background-color:#1E1E1E;padding:18px 20px;border-radius:12px;
                        border-left:6px solid {color_gain};
                        box-shadow:0 2px 8px rgba(0,0,0,0.4);
                        margin-top:20px;
                        margin-bottom:25px;'>
                <div style='font-size:18px;font-weight:bold;color:#00BFFF;'>
                    {icon_gain} Ringkasan Nilai Investasi
                </div>
                <div style='font-size:15px;color:#CCCCCC;margin-top:5px;'>
                    Total nilai portofolio saat ini diperkirakan sebesar 
                    <b style='color:white;'>Rp {total_value:,.0f}</b> dari modal awal <b>Rp {nominal:,.0f}</b>.
                    Artinya Anda telah 
                    <b style='color:{("lime" if gain_loss>0 else "red")};'>
                    {'untung' if gain_loss>0 else 'rugi'} Rp {abs(gain_loss):,.0f}</b>
                    atau <b>{gain_pct:.2f}%</b> selama periode analisis.
                    <br><br>
                    Rata-rata return harian bernilai sekitar 
                    <b style='color:white;'>Rp {daily_mean:,.0f}</b> per hari, menunjukkan performa {status}.
                </div>
            </div>
            """, unsafe_allow_html=True)

        # =====================================================
        # 2️⃣  CARD ALPHA 
        # =====================================================
        st.markdown("### Alpha")

        color, icon, interpret, desc = interpret_card(
            "Alpha", Alpha,
            Alpha > 0, Alpha < 0,
            "Portofolio outperform terhadap pasar setelah disesuaikan risiko.",
            "Portofolio underperform terhadap IHSG.",
            "Alpha adalah ukuran yang menunjukkan kemampuan suatu portofolio dalam menghasilkan imbal hasil tambahan dibandingkan dengan yang diharapkan berdasarkan risiko pasarnya. Nilai alpha menggambarkan seberapa baik kinerja manajer investasi atau strategi portofolio dalam mengalahkan acuan pasar (benchmark). Jika nilai alpha positif, berarti portofolio berhasil memberikan return lebih tinggi dari yang seharusnya menurut risiko yang diambil, sedangkan alpha negatif menandakan kinerja portofolio berada di bawah ekspektasi pasar. Dengan demikian, alpha mencerminkan nilai tambah atau keunggulan suatu portofolio di luar pengaruh pergerakan pasar."
        )

        with st.container():
            st.markdown(f"""
            <div class="metric-card" style="border-left:6px solid {color};">
                <div class="metric-title">{icon} Alpha</div>
                <div class="metric-value">{Alpha*100:.2f}%</div>
                <div class="metric-desc">{desc}</div>
                <div class="metric-int">{interpret}</div>
            </div>
            """, unsafe_allow_html=True)

        # =====================================================
        # 3️⃣  CARD BETA 
        # =====================================================
        st.markdown("### Beta")
        color, icon, interpret, desc = interpret_card(
            "Beta", Beta,
            Beta < 1, Beta > 1,
            "Portofolio defensif – lebih stabil dari pasar.",
            "Portofolio agresif – lebih sensitif terhadap pergerakan pasar.",
            "Beta adalah ukuran yang menunjukkan seberapa sensitif atau seberapa besar pergerakan suatu portofolio atau saham terhadap perubahan pasar secara keseluruhan. Nilai beta menggambarkan tingkat risiko sistematis yang tidak dapat dihilangkan melalui diversifikasi. Jika nilai beta sama dengan 1, berarti pergerakan portofolio sejalan dengan pasar; beta lebih dari 1 menunjukkan bahwa portofolio lebih volatil atau lebih berisiko dibandingkan pasar; sedangkan beta kurang dari 1 berarti portofolio lebih stabil atau kurang berisiko dari pasar. Dengan demikian, beta digunakan untuk menilai seberapa besar pengaruh fluktuasi pasar terhadap kinerja."
        )

        with st.container():
            st.markdown(f"""
            <div class="metric-card" style="border-left:6px solid {color};">
                <div class="metric-title">{icon} Beta</div>
                <div class="metric-value">{Beta:.2f}</div>
                <div class="metric-desc">{desc}</div>
                <div class="metric-int">{interpret}</div>
            </div>
            """, unsafe_allow_html=True)

        # =====================================================
        # 4️⃣  CARD SHARPE 
        # =====================================================
        st.markdown("### Sharpe, Treynor & Sortino Ratio")
        color, icon, interpret, desc = interpret_card(
            "Sharpe", Sharpe,
            Sharpe >= 1, Sharpe < 0.5,
            "Portofolio efisien, memberikan imbal hasil tinggi terhadap risiko total.",
            "Portofolio tidak efisien, risiko terlalu tinggi dibanding imbal hasil.",
            "Sharpe Ratio adalah ukuran yang menunjukkan seberapa efisien sebuah portofolio saham dalam menghasilkan keuntungan dibandingkan dengan risiko yang diambil. Rasio ini membandingkan selisih antara tingkat pengembalian portofolio dan tingkat bebas risiko dengan besar fluktuasi atau volatilitas portofolio tersebut. Nilai Sharpe Ratio yang tinggi menunjukkan bahwa portofolio memberikan imbal hasil yang lebih baik dengan risiko yang relatif kecil, sedangkan nilai yang rendah atau negatif menandakan bahwa risiko yang ditanggung tidak sebanding dengan keuntungan yang diperoleh. Dengan demikian, Sharpe Ratio digunakan untuk menilai kualitas portofolio secara keseluruhan dalam hal keseimbangan antara risiko dan pengembalian."
        )

        with st.container():
            st.markdown(f"""
            <div class="metric-card" style="border-left:6px solid {color};">
                <div class="metric-title">{icon} Sharpe Ratio</div>
                <div class="metric-value">{Sharpe:.2f}</div>
                <div class="metric-desc">{desc}</div>
                <div class="metric-int">{interpret}</div>
            </div>
            """, unsafe_allow_html=True)

        # =====================================================
        # 5️⃣  CARD TREYNOR & SORTINO (BERSAMPINGAN)
        # =====================================================
        colA, colB = st.columns(2)

        # Treynor
        color, icon, interpret, desc = interpret_card(
            "Treynor", Treynor,
            Treynor > 0, Treynor < 0,
            "Memberikan kompensasi return yang baik terhadap risiko pasar.",
            "Return tidak cukup untuk menutupi risiko sistematis.",
            "Treynor Ratio adalah ukuran kinerja portofolio yang menunjukkan seberapa besar imbal hasil tambahan yang diperoleh dibandingkan dengan risiko pasar yang diambil oleh portofolio tersebut. Berbeda dengan Sharpe Ratio yang menggunakan total risiko (volatilitas), Treynor Ratio hanya memperhitungkan risiko sistematis atau risiko pasar yang diukur dengan nilai beta. Rasio ini dihitung dengan membagi selisih antara return portofolio dan tingkat bebas risiko dengan nilai beta portofolio. Nilai Treynor Ratio yang tinggi menunjukkan bahwa portofolio memberikan imbal hasil yang lebih besar untuk setiap unit risiko pasar yang diambil, sehingga semakin tinggi nilainya, semakin efisien portofolio tersebut dalam memanfaatkan pergerakan pasar untuk menghasilkan keuntungan."
        )
        with colA:
            st.markdown(f"""
            <div class="metric-card" style="border-left:6px solid {color};">
                <div class="metric-title">{icon} Treynor Ratio</div>
                <div class="metric-value">{Treynor:.2f}</div>
                <div class="metric-desc">{desc}</div>
                <div class="metric-int">{interpret}</div>
            </div>
            """, unsafe_allow_html=True)

        # Sortino
        color, icon, interpret, desc = interpret_card(
            "Sortino", Sortino,
            Sortino >= 1, Sortino < 0.5,
            "Return proporsional terhadap risiko negatif (downside).",
            "Return tidak sebanding dengan risiko penurunan.",
            "Sortino Ratio adalah ukuran kinerja portofolio yang digunakan untuk menilai seberapa baik portofolio menghasilkan imbal hasil dibandingkan dengan risiko penurunan (downside risk) yang diambil. Berbeda dengan Sharpe Ratio yang memperhitungkan semua fluktuasi, Sortino Ratio hanya fokus pada risiko negatif, yaitu ketika return portofolio berada di bawah target atau tingkat bebas risiko. Rasio ini dihitung dengan membagi selisih antara return portofolio dan tingkat bebas risiko dengan standar deviasi dari return negatif tersebut. Nilai Sortino Ratio yang tinggi menunjukkan bahwa portofolio mampu memberikan imbal hasil yang baik dengan risiko kerugian yang relatif kecil, sehingga semakin tinggi nilainya, semakin efisien portofolio tersebut dalam mengelola potensi penurunan nilai investasi."
        )
        with colB:
            st.markdown(f"""
            <div class="metric-card" style="border-left:6px solid {color};">
                <div class="metric-title">{icon} Sortino Ratio</div>
                <div class="metric-value">{Sortino:.2f}</div>
                <div class="metric-desc">{desc}</div>
                <div class="metric-int">{interpret}</div>
            </div>
            """, unsafe_allow_html=True)


    # --- TAB 2: RISK & COMPOSITION ---
    with tab2:
        st.subheader("Analisa Risiko")

        # =========================================================
        # BAGIAN 1 — VOLATILITAS
        # =========================================================
        st.markdown("### 📈 Volatilitas Portofolio")
        volatility_annual = result['Volatility']  # std(Rp_daily) * sqrt(252)
        st.metric("Volatilitas Tahunan (Annualized)", f"{volatility_annual*100:.2f}%")
        # =========================================================
        # BAGIAN 2 — DRAWDOWN + CALMAR RATIO
        # =========================================================
        st.markdown("### 📉 Drawdown & Calmar Ratio")

        range_dd = st.selectbox("Rentang waktu Drawdown:", ["All", "1Y", "6M", "3M", "1M", "7D"], key="dd_range")

        drawdown_series_full = result['DrawdownSeries']
        days_map_dd = {"1Y":252, "6M":126, "3M":63, "1M":21, "7D":7}
        days_dd = None if range_dd == "All" else days_map_dd[range_dd]

        # hitung ulang max drawdown + calmar via helper
        max_drawdown_period, calmar_period = compute_period_drawdown_and_calmar(
            result['Rp_daily'], drawdown_series_full, days_dd
        )

        # subset untuk grafik tetap sama seperti sebelumnya
        drawdown_series = drawdown_series_full if days_dd is None else drawdown_series_full.tail(days_dd)

        # tampilkan scorecard berdampingan (dalam kotak card terpisah)
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"""
            <div style='background-color:#1E1E1E; padding:18px 20px; border-radius:12px;
                        box-shadow:0 2px 6px rgba(0,0,0,0.4); margin-bottom:10px;
                        border-left:6px solid #FF6B6B;'>
                <div style='font-size:18px; font-weight:bold; color:#00BFFF;'>📉 Max Drawdown ({range_dd})</div>
                <div style='font-size:26px; font-weight:700; color:white; margin-top:5px;'>
                    {max_drawdown_period*100:.2f}%
                </div>
                <p style='color:#AAAAAA; font-size:13px; margin-top:6px;'>
                    🔻 <b>Drawdown</b> menunjukkan penurunan maksimum nilai portofolio dari titik puncak
                    ke titik terendah dalam periode analisis. Semakin kecil nilainya, semakin stabil portofolio.
                </p>
            </div>
            """, unsafe_allow_html=True)

        with col2:
            st.markdown(f"""
            <div style='background-color:#1E1E1E; padding:18px 20px; border-radius:12px;
                        box-shadow:0 2px 6px rgba(0,0,0,0.4); margin-bottom:10px;
                        border-left:6px solid #3CB371;'>
                <div style='font-size:18px; font-weight:bold; color:#00BFFF;'>⚖️ Calmar Ratio ({range_dd})</div>
                <div style='font-size:26px; font-weight:700; color:white; margin-top:5px;'>
                    {calmar_period:.2f}
                </div>
                <p style='color:#AAAAAA; font-size:13px; margin-top:6px;'>
                    ⚖️ <b>Calmar Ratio</b> membandingkan return tahunan dengan risiko penurunan terbesar (drawdown).
                    Semakin tinggi nilainya, semakin efisien portofolio dalam mengelola risiko terhadap imbal hasil.
                </p>
            </div>
            """, unsafe_allow_html=True)


        # grafik drawdown
        fig_dd = px.area(
            x=drawdown_series.index, y=drawdown_series.values,
            title=f"Drawdown Portofolio ({range_dd})",
            labels={'x': 'Tanggal', 'y': 'Drawdown'}
        )
        fig_dd.update_traces(line_color='red', fillcolor='rgba(255,99,99,0.4)')
        fig_dd.update_layout(template='plotly_dark', height=300, yaxis_tickformat='.0%')
        st.plotly_chart(fig_dd, use_container_width=True)

        st.divider()

        # =========================================================
        # BAGIAN 3 — VALUE AT RISK (VaR)
        # =========================================================
        st.markdown("### Value at Risk (VaR) ")

        # --- Deskripsi VaR (bergaya seperti Efficient Frontier) ---
        st.markdown("""\
        <div style='background-color:#1E1E1E; padding:25px 30px; border-radius:15px; 
                    margin-bottom:20px; box-shadow:0 2px 8px rgba(0,0,0,0.4);
                    border-left:6px solid #00BFFF;'>

        <h3 style='color:#00BFFF; margin-top:0;'>Apa itu Value at Risk (VaR)?</h3>

        <p style='color:#DDDDDD; font-size:15px; text-align:justify;'>
            <b>Value at Risk (VaR)</b> adalah ukuran statistik yang digunakan untuk memperkirakan 
            <b>kerugian maksimum potensial</b> dari sebuah portofolio dalam periode waktu tertentu 
            dengan tingkat keyakinan tertentu (misalnya 95% atau 99%). 
            VaR menjawab pertanyaan: <i>“Seberapa besar kemungkinan saya rugi dalam kondisi pasar normal?”</i>
        </p>

        <p style='color:#CCCCCC; font-size:15px; text-align:justify;'>
            Misalnya, VaR 95% sebesar 3% berarti bahwa dalam satu hari perdagangan, 
            terdapat kemungkinan 5% portofolio akan mengalami kerugian yang melebihi 3%.
            Dengan kata lain, VaR mengukur <b>batas aman</b> kerugian di bawah kondisi pasar normal.
        </p>

        <hr style='border: 0.5px solid #333; margin: 18px 0;'>

        <h4 style='color:#FFD700;'>Metode Umum Perhitungan VaR:</h4>
        <ul style='color:#CCCCCC; font-size:14px; line-height:1.6;'>
            <li><b>Parametric (Normal) VaR:</b> Mengasumsikan return portofolio berdistribusi normal.</li>
            <li><b>Historical VaR:</b> Berdasarkan data return historis tanpa asumsi distribusi.</li>
        </ul>

        <p style='color:#DDDDDD; font-size:15px; text-align:justify;'>
            VaR banyak digunakan oleh lembaga keuangan dan manajer risiko untuk 
            <b>mengukur risiko pasar</b> dan menentukan jumlah modal minimum 
            yang perlu disiapkan untuk mengantisipasi kerugian besar.
        </p>
        </div>
        """, unsafe_allow_html=True)


        # Ambil hasil perhitungan VaR dari functions.py
        VaR_95_normal = result['VaR_Normal_95']
        VaR_99_normal = result['VaR_Normal_99']
        VaR_95_hist = result['VaR_Hist_95']
        VaR_99_hist = result['VaR_Hist_99']
        p_value = result['Normality_pvalue']
        status = result.get("VaR_CVaR_Status", {})
        n_obs  = status.get("n_obs", 0)
        min95  = status.get("min_95", 0)
        min99  = status.get("min_99", 0)
        can95  = status.get("can_95", True)
        can99  = status.get("can_99", True)
        tail_pos_95 = status.get("tail_positive_95", False)
        tail_pos_99 = status.get("tail_positive_99", False)

        if (not can95) and (not can99):
            st.warning(
                f"Perhitungan VaR/CVaR tidak dapat dilakukan karena data return terlalu sedikit. "
                f"Jumlah data: {n_obs} hari. Minimal VaR 95%: {min95} hari, minimal VaR 99%: {min99} hari."
            )
        elif can95 and (not can99):
            st.warning(
                f"VaR/CVaR 99% tidak dihitung karena data kurang. "
                f"Jumlah data: {n_obs} hari, minimal untuk 99%: {min99} hari. "
                f"VaR/CVaR 95% tetap ditampilkan."
            )

        # Nominal investasi dari session state (jika ada)
        nominal = st.session_state.get('nominal', 0.0)

        # --- Hitung interpretasi nominal VaR ---
        def var_to_nominal(var_pct):
            return nominal * var_pct if nominal > 0 else np.nan

        VaR_95n_nom = var_to_nominal(VaR_95_normal)
        VaR_99n_nom = var_to_nominal(VaR_99_normal)
        VaR_95h_nom = var_to_nominal(VaR_95_hist)
        VaR_99h_nom = var_to_nominal(VaR_99_hist)

        # --- Tampilkan hasil uji normalitas ---
        if np.isfinite(p_value):
            pval_text = f"{p_value:.4f}"
            normal_text = (
                "✅ Data return terdistribusi normal — Parametric VaR valid."
                if p_value >= 0.05
                else "⚠️ Data return tidak normal — gunakan Historical VaR hasil lebih akurat."
            )
        else:
            pval_text = "N/A"
            normal_text = "ℹ️ Uji normalitas tidak ditampilkan karena data belum mencukupi."
        st.markdown(f"""
        <div style='background-color:#1E1E1E; padding:15px 20px; border-radius:10px;
                    box-shadow:0 2px 6px rgba(0,0,0,0.4); margin-bottom:15px;
                    border-left:6px solid #00BFFF;'>
            <div style='font-size:18px; font-weight:bold; color:#00BFFF;'>Uji Normalitas Return (Jarque–Bera)</div>
            <div style='font-size:15px; color:#CCCCCC; margin-top:6px;'>
                p-value = <b>{pval_text}</b><br>
                {normal_text}
            </div>
        </div>
        """, unsafe_allow_html=True)

        # --- 3 kolom untuk menampilkan VaR ---
        col1, col2 = st.columns(2)

        with col1:
            extra_nom = ""
            if nominal > 0:
                extra_nom = (
                    f"<div style='color:#1E90FF; font-size:14px; margin-top:5px;'>"
                    f"→ Setara dengan potensi kerugian harian sebesar "
                    f"<b>Rp {VaR_95n_nom:,.0f}</b> (95%) atau <b>Rp {VaR_99n_nom:,.0f}</b> (99%)."
                    f"</div>"
                )

            st.markdown(
                f"""
        <div style='background-color:#1E1E1E; padding:18px 20px; border-radius:12px;
                    border-left:6px solid #1E90FF; box-shadow:0 2px 6px rgba(0,0,0,0.4);
                    margin-bottom:10px;'>
        <div style='font-size:18px; font-weight:bold; color:#1E90FF;'>
            📊 Parametric (Normal) VaR
        </div>
        <div style='font-size:24px; font-weight:700; color:white; margin-top:6px;'>
            95%: {VaR_95_normal*100:.2f}%<br>99%: {VaR_99_normal*100:.2f}%
        </div>
        {extra_nom}
        <div style='color:#AAAAAA; font-size:13px; margin-top:6px;'>
            Berdasarkan asumsi distribusi normal dari return portofolio.
            Cocok bila hasil uji normalitas menunjukkan data terdistribusi normal.
        </div>
        </div>
        """,
                unsafe_allow_html=True,
            )

        with col2:
            extra_nom = ""
            if nominal > 0:
                extra_nom = (
                    f"<div style='color:#3CB371; font-size:14px; margin-top:5px;'>"
                    f"→ Berdasarkan data historis, potensi kerugian mencapai "
                    f"<b>Rp {VaR_95h_nom:,.0f}</b> (95%) atau <b>Rp {VaR_99h_nom:,.0f}</b> (99%)."
                    f"</div>"
                )

            st.markdown(
                f"""
        <div style='background-color:#1E1E1E; padding:18px 20px; border-radius:12px;
                    border-left:6px solid #3CB371; box-shadow:0 2px 6px rgba(0,0,0,0.4);
                    margin-bottom:10px;'>
        <div style='font-size:18px; font-weight:bold; color:#3CB371;'>
            📈 Historical VaR
        </div>
        <div style='font-size:24px; font-weight:700; color:white; margin-top:6px;'>
            95%: {VaR_95_hist*100:.2f}%<br>99%: {VaR_99_hist*100:.2f}%
        </div>
        {extra_nom}
        <div style='color:#AAAAAA; font-size:13px; margin-top:6px;'>
            Dihitung langsung dari data historis tanpa asumsi distribusi.
            Mencerminkan kondisi nyata yang pernah terjadi di pasar.
        </div>
        </div>
        """,
                unsafe_allow_html=True,
            )
        if tail_pos_95:
            st.info(
                "Pada periode yang dipilih, kuantil 5% return masih bernilai positif. "
                "Artinya, bahkan skenario terburuk (berdasarkan data historis) tidak menunjukkan kerugian, "
                "sehingga VaR/CVaR 95% ditampilkan 0."
            )

        if tail_pos_99:
            st.info(
                "Pada periode yang dipilih, kuantil 1% return masih bernilai positif. "
                "Sehingga VaR/CVaR 99% ditampilkan 0."
            )

        # --- Interpretasi tambahan ---
        st.markdown(f"""
        <div style='background-color:#111; padding:15px 20px; border-radius:10px;
                    margin-top:10px; border-left:6px solid #00BFFF;'>
            <b style='color:#00BFFF;'>📘 Interpretasi Umum:</b><br>
            Dengan tingkat keyakinan 95%, terdapat kemungkinan <b>5%</b> bahwa portofolio akan
            mengalami kerugian lebih besar dari nilai VaR yang tertera dalam 1 hari perdagangan.
            <br><span style='color:#AAAAAA; font-size:13px;'>
            Semakin besar nilai VaR, semakin tinggi potensi risiko kerugian ekstrem portofolio Anda.
            </span>
        </div>
        """, unsafe_allow_html=True)

        st.divider()

        # =========================================================
        # VISUALISASI DISTRIBUSI RETURN + GARIS VAR (INTERAKTIF)
        # =========================================================
        st.markdown("### 📊 Visualisasi Distribusi Return & Zona Risiko (VaR)")

        import plotly.graph_objects as go
        import plotly.figure_factory as ff

        data_returns = result['Rp_daily'].dropna()
        hist_data = [data_returns]
        group_labels = ['Return Harian Portofolio']

        # --- Histogram + KDE ---
        fig_var = ff.create_distplot(
            hist_data, group_labels, colors=['#00BFFF'],
            show_hist=True, show_rug=False
        )

        # =========================================================
        # 1️⃣ Tambahkan area berisiko (kiri VaR 95% Historical)
        # =========================================================
        VaR_left = -result['VaR_Hist_95']
        x_fill = np.linspace(data_returns.min(), VaR_left, 200)
        y_fill = np.exp(-((x_fill - data_returns.mean())**2) / (2 * data_returns.std()**2))
        y_fill /= y_fill.max() / 30  # normalisasi agar proporsional dengan density

        fig_var.add_trace(go.Scatter(
            x=np.concatenate([x_fill, [VaR_left]]),
            y=np.concatenate([y_fill, [0]]),
            fill='tozeroy',
            mode='none',
            fillcolor='rgba(255, 99, 71, 0.35)',  # merah transparan
            name='Zona Risiko (Kiri VaR 95% Hist.)',
            hoverinfo='skip'
        ))

        # =========================================================
        # 2️⃣ Tambahkan 4 garis vertikal dengan tooltip interaktif
        # =========================================================
        var_lines = [
            (result['VaR_Normal_95'], "VaR 95% Normal", "#1E90FF"),
            (result['VaR_Normal_99'], "VaR 99% Normal", "#104E8B"),
            (result['VaR_Hist_95'], "VaR 95% Historical", "#3CB371"),
            (result['VaR_Hist_99'], "VaR 99% Historical", "#2E8B57"),
        ]

        for val, name, color in var_lines:
            fig_var.add_trace(go.Scatter(
                x=[-val, -val],
                y=[0, 35],
                mode='lines+text',
                line=dict(color=color, width=2.5, dash='dash'),
                name=name,
                hovertemplate=f"<b>{name}</b><br>Nilai: {-val*100:.2f}%<extra></extra>",
            ))

        # =========================================================
        # Layout
        # =========================================================
        fig_var.update_layout(
            title="Distribusi Return Harian & Batas Value at Risk (VaR)",
            template="plotly_dark",
            xaxis_title="Return Harian",
            yaxis_title="Kepadatan (Density)",
            height=450,
            legend=dict(bgcolor='rgba(0,0,0,0)', font=dict(color='white')),
            margin=dict(l=40, r=40, t=60, b=40),
            hoverlabel=dict(bgcolor="black", font_size=12, font_color="white")
        )

        st.plotly_chart(fig_var, use_container_width=True)

        # =========================================================
        # 3️⃣ Interpretasi visual tambahan
        # =========================================================
        st.markdown(f"""
        <div style='background-color:#1A1A1A; padding:15px 20px; border-radius:10px; margin-top:10px;
                    border-left:6px solid #00BFFF; box-shadow:0 2px 6px rgba(0,0,0,0.4);'>
            <b style='color:#00BFFF;'>📈 Interpretasi Visual:</b><br>
            <ul style='color:#CCCCCC; font-size:13px; line-height:1.5;'>
                <li>Garis vertikal menunjukkan batas <b>VaR</b> dari dua pendekatan berbeda (Normal dan Historical).</li>
                <li>Area <b>merah transparan</b> di kiri menandakan peluang sekitar <b>5%</b> kerugian yang bisa melebihi batas VaR 95% Historical.</li>
                <li>Saat Anda arahkan kursor ke setiap garis, muncul <b>nilai persentase VaR</b> — semakin jauh ke kiri, semakin besar risiko ekstrem.</li>
                <li>Jika semua garis berdekatan, risiko terukur secara stabil. Jika berjauhan, metode tertentu mendeteksi risiko lebih tinggi.</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

        st.divider()

        # =========================================================
        # BAGIAN 4 — CONDITIONAL VALUE AT RISK (CVaR / Expected Shortfall)
        # =========================================================
        st.markdown("###  Conditional Value at Risk (CVaR) / Expected Shortfall")

        # --- Deskripsi CVaR  ---
        st.markdown("""\
        <div style='background-color:#1E1E1E; padding:25px 30px; border-radius:15px; 
                    margin-bottom:20px; box-shadow:0 2px 8px rgba(0,0,0,0.4);
                    border-left:6px solid #FF6347;'>

        <h3 style='color:#FF6347; margin-top:0;'>Apa itu Conditional Value at Risk (CVaR)?</h3>

        <p style='color:#DDDDDD; font-size:15px; text-align:justify;'>
            <b>Conditional Value at Risk (CVaR)</b> atau disebut juga <b>Expected Shortfall</b> 
            adalah ukuran risiko yang menunjukkan <b>rata-rata kerugian</b> 
            ketika kerugian sudah melewati batas <b>VaR</b>. 
            CVaR memperkirakan seberapa parah kerugian yang mungkin terjadi dalam skenario terburuk.
        </p>

        <p style='color:#CCCCCC; font-size:15px; text-align:justify;'>
            Jika VaR memberi tahu “seberapa jauh Anda bisa jatuh”, 
            maka CVaR menjelaskan “seberapa dalam jurang itu”. 
            CVaR lebih konservatif karena tidak hanya memperhatikan batas probabilitas (seperti VaR),
            tapi juga memperhitungkan semua kerugian ekstrem di luar batas tersebut.
        </p>

        <hr style='border: 0.5px solid #333; margin: 18px 0;'>

        <h4 style='color:#FFD700;'>Kegunaan dan Kelebihan CVaR:</h4>
        <ul style='color:#CCCCCC; font-size:14px; line-height:1.6;'>
            <li>Memberikan gambaran risiko yang lebih <b>realistis</b> dalam kondisi ekstrem (tail risk).</li>
            <li>Dapat digunakan sebagai <b>metode pelengkap VaR</b> untuk penilaian risiko total portofolio.</li>
            <li>Sering digunakan dalam <b>stress testing</b> dan <b>simulasi krisis pasar</b>.</li>
            <li>Menjadi indikator penting dalam pengambilan keputusan konservatif oleh manajer risiko.</li>
        </ul>

        <p style='color:#DDDDDD; font-size:15px; text-align:justify;'>
            Dengan demikian, CVaR membantu memahami seberapa besar potensi kerugian rata-rata 
            ketika pasar benar-benar memasuki kondisi <b>ekstrem atau crash</b>.
        </p>
        </div>
        """, unsafe_allow_html=True)


        # Hitung ulang CVaR 
        result_cvar = result

        # Ambil hasil CVaR dari functions.py
        CVaR_95 = result_cvar['CVaR_95']
        CVaR_99 = result_cvar['CVaR_99']

        # --- Hitung interpretasi nominal CVaR ---
        def cvar_to_nominal(cvar_pct):
            return nominal * cvar_pct if nominal > 0 else np.nan

        CVaR_95_nom = cvar_to_nominal(CVaR_95)
        CVaR_99_nom = cvar_to_nominal(CVaR_99)

        # --- Dua kolom untuk CVaR (95% dan 99%) ---
        col1, col2 = st.columns(2)

        with col1:
            extra_nom = ""
            if nominal > 0:
                extra_nom = (
                    f"<div style='color:#FF6347; font-size:14px; margin-top:5px;'>"
                    f"→ Jika kerugian ekstrem terjadi, rata-rata kerugian bisa mencapai sekitar "
                    f"<b>Rp {CVaR_95_nom:,.0f}</b>."
                    f"</div>"
                )

            st.markdown(
                f"""
        <div style='background-color:#1E1E1E; padding:18px 20px; border-radius:12px;
                    border-left:6px solid #FF6347; box-shadow:0 2px 6px rgba(0,0,0,0.4);
                    margin-bottom:10px;'>
        <div style='font-size:18px; font-weight:bold; color:#FF6347;'>
            CVaR 95% (Expected Shortfall)
        </div>
        <div style='font-size:24px; font-weight:700; color:white; margin-top:6px;'>
            {CVaR_95*100:.2f}%
        </div>
        {extra_nom}
        <div style='color:#AAAAAA; font-size:13px; margin-top:6px;'>
            <b>CVaR 95%</b> memperkirakan rata-rata kerugian di luar batas VaR 95%.
            Menggambarkan seberapa parah kerugian dalam 5% skenario terburuk.
        </div>
        </div>
        """,
                unsafe_allow_html=True,
            )

        with col2:
            extra_nom = ""
            if nominal > 0:
                extra_nom = (
                    f"<div style='color:#FF4500; font-size:14px; margin-top:5px;'>"
                    f"→ Dalam kondisi ekstrem paling parah (1% kasus terburuk), rata-rata kerugian "
                    f"bisa mencapai sekitar <b>Rp {CVaR_99_nom:,.0f}</b>."
                    f"</div>"
                )

            st.markdown(
                f"""
        <div style='background-color:#1E1E1E; padding:18px 20px; border-radius:12px;
                    border-left:6px solid #FF4500; box-shadow:0 2px 6px rgba(0,0,0,0.4);
                    margin-bottom:10px;'>
        <div style='font-size:18px; font-weight:bold; color:#FF4500;'>
            CVaR 99% (Expected Shortfall)
        </div>
        <div style='font-size:24px; font-weight:700; color:white; margin-top:6px;'>
            {CVaR_99*100:.2f}%
        </div>
        {extra_nom}
        <div style='color:#AAAAAA; font-size:13px; margin-top:6px;'>
            <b>CVaR 99%</b> memperlihatkan rata-rata kerugian ketika pasar benar-benar crash.
            Lebih konservatif dibandingkan VaR karena memperhitungkan seluruh ekor distribusi.
        </div>
        </div>
        """,
                unsafe_allow_html=True,
            )



        # --- Interpretasi tambahan ---
        st.markdown(f"""
        <div style='background-color:#111; padding:15px 20px; border-radius:10px;
                    margin-top:10px; border-left:6px solid #FF6347;'>
            <b style='color:#FF6347;'>Interpretasi Umum CVaR:</b><br>
            <ul style='color:#CCCCCC; font-size:13px; line-height:1.5;'>
                <li><b>CVaR</b> (Expected Shortfall) mengukur <b>rata-rata kerugian</b> ketika kerugian sudah melewati batas VaR.</li>
                <li>Jika VaR adalah “batas aman”, maka CVaR menunjukkan “kedalaman jurang” jika batas itu dilewati.</li>
                <li>Nilai CVaR yang tinggi menandakan potensi kerugian ekstrem yang besar dan perlu diwaspadai dalam manajemen risiko.</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

        st.divider()

        # =========================================================
        # VISUALISASI CVaR / EXPECTED SHORTFALL
        # =========================================================
        st.markdown("### 📊 Visualisasi Zona Risiko Ekstrem (CVaR)")

        import plotly.graph_objects as go
        import plotly.figure_factory as ff

        data_returns = result['Rp_daily'].dropna()
        hist_data = [data_returns]
        group_labels = ['Return Harian Portofolio']

        # === Histogram + KDE ===
        fig_cvar = ff.create_distplot(
            hist_data, group_labels, colors=['#00BFFF'],
            show_hist=True, show_rug=False
        )

        # --- Ambil nilai batas ---
        VaR_95  = result['VaR_Hist_95']
        VaR_99  = result['VaR_Hist_99']
        CVaR_95 = result['CVaR_95']
        CVaR_99 = result['CVaR_99']
        # --- Area VaR (zona merah muda) ---
        VaR_left = -VaR_95
        x_fill_var = np.linspace(data_returns.min(), VaR_left, 200)
        y_fill_var = np.exp(-((x_fill_var - data_returns.mean())**2) / (2 * data_returns.std()**2))
        y_fill_var /= y_fill_var.max() / 30

        fig_cvar.add_trace(go.Scatter(
            x=np.concatenate([x_fill_var, [VaR_left]]),
            y=np.concatenate([y_fill_var, [0]]),
            fill='tozeroy',
            mode='none',
            fillcolor='rgba(255, 99, 71, 0.35)',
            name='Zona VaR (≤5%)',
            hoverinfo='skip'
        ))

        # --- Area CVaR (zona merah tua) ---
        CVaR_left = -CVaR_95
        x_fill_cvar = np.linspace(data_returns.min(), CVaR_left, 200)
        y_fill_cvar = np.exp(-((x_fill_cvar - data_returns.mean())**2) / (2 * data_returns.std()**2))
        y_fill_cvar /= y_fill_cvar.max() / 30

        fig_cvar.add_trace(go.Scatter(
            x=np.concatenate([x_fill_cvar, [CVaR_left]]),
            y=np.concatenate([y_fill_cvar, [0]]),
            fill='tozeroy',
            mode='none',
            fillcolor='rgba(255, 69, 0, 0.45)',
            name='Zona CVaR (Expected Shortfall)',
            hoverinfo='skip'
        ))

        # --- Garis vertikal untuk VaR dan CVaR ---
        cvar_lines = [
            (VaR_95,  "VaR 95% (Hist)",  "#FFA500", "dash"),
            (VaR_99,  "VaR 99% (Hist)",  "#FF8C00", "dot"),
            (CVaR_95, "CVaR 95%",        "#FF4500", "solid"),
            (CVaR_99, "CVaR 99%",        "#B22222", "solid"),
        ]

        for val, name, color, dash in cvar_lines:
            fig_cvar.add_trace(go.Scatter(
                x=[-val, -val],
                y=[0, 35],
                mode='lines',
                line=dict(color=color, width=2.5, dash=dash),
                name=f"{name} = {-val*100:.2f}%",
                hovertemplate=f"<b>{name}</b><br>Nilai: {-val*100:.2f}%<extra></extra>",
            ))

        # --- Layout ---
        fig_cvar.update_layout(
            title="Distribusi Return & Zona Kerugian Ekstrem (CVaR)",
            template="plotly_dark",
            xaxis_title="Return Harian",
            yaxis_title="Kepadatan (Density)",
            height=450,
            legend=dict(bgcolor='rgba(0,0,0,0)', font=dict(color='white')),
            margin=dict(l=40, r=40, t=60, b=40),
            hoverlabel=dict(bgcolor="black", font_size=12, font_color="white")
        )

        st.plotly_chart(fig_cvar, use_container_width=True)

        # --- Interpretasi visual ---
        st.markdown(f"""
        <div style='background-color:#1A1A1A; padding:15px 20px; border-radius:10px; margin-top:10px;
                    border-left:6px solid #FF4500; box-shadow:0 2px 6px rgba(0,0,0,0.4);'>
            <b style='color:#FF6347;'>📈 Interpretasi Visual:</b><br>
            <ul style='color:#CCCCCC; font-size:13px; line-height:1.5;'>
                <li>Area <b>merah muda</b> menunjukkan wilayah return yang berada di bawah <b>VaR 95%</b> (ekor 5%).</li>
                <li>Area <b>merah tua</b> menunjukkan zona kerugian ekstrem yang merepresentasikan <b>Expected Shortfall (CVaR)</b>.</li>
                <li>Grafik menampilkan garis batas <b>VaR 95% dan VaR 99%</b>, serta garis <b>CVaR 95% dan CVaR 99%</b>. Semakin jauh garis ke kiri, semakin besar potensi kerugian ekstrem.</li>
                <li>Semakin dominan area merah tua, semakin besar risiko kerugian ekstrem (*tail risk*) yang dihadapi portofolio.</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

