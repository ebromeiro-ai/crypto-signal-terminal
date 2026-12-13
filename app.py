with tab_risk:
    st.markdown(f"#### 🛡️ RESUMO DE EXECUÇÃO & SIZING — {selected_label} ({entry_origin})")
    risk_usd = capital_usd * (risk_pct / 100.0)
    qty_units = risk_usd / sl_dist if sl_dist > 0 else 0.0
    position_notional = qty_units * entry_price
    profit_tp_usd = qty_units * tp_dist
    profit_exp_usd = qty_units * exp_dist
    leverage_req = position_notional / capital_usd if capital_usd > 0 else 0.0

    dir_color = "#EF4444" if is_short else "#10B981"
    dir_arrow = "▼" if is_short else "▲"
    sl_dir_arrow = "▲" if is_short else "▼"
    tp_dir_arrow = "▼" if is_short else "▲"

    r1, r2, r3, r4 = st.columns(4)
    with r1:
        st.markdown(
            f"""
            <div class="kpi-card" style="border-left: 3px solid {dir_color};">
                <div class="kpi-label">DIREÇÃO & ENTRADA</div>
                <div class="kpi-value" style="color:{dir_color};">{dir_arrow} {side_label}</div>
                <div style="font-family:'JetBrains Mono',monospace; font-size:0.80rem; color:{dir_color}; margin-top:4px;">
                    {dir_arrow} Entrada: ${entry_price:,.4f}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with r2:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">STOP LOSS (RISCO MÁX)</div>
                <div class="kpi-value">${sl_price:,.4f}</div>
                <div class="kpi-delta-neg">{sl_dir_arrow} -${risk_usd:,.2f} (-{sl_dist:,.4f} pts)</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with r3:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">STOP GAIN (ALVO 1)</div>
                <div class="kpi-value">${tp_price:,.4f}</div>
                <div class="kpi-delta-pos">{tp_dir_arrow} +${profit_tp_usd:,.2f} ({pts_to_tp:+,.4f} pts)</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with r4:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">EXPANSÃO (ALVO 2)</div>
                <div class="kpi-value">${exp_price:,.4f}</div>
                <div class="kpi-delta-gold">{tp_dir_arrow} +${profit_exp_usd:,.2f} ({pts_to_exp:+,.4f} pts)</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
    st.info(
        f"**Tamanho Recomendado da Posição:** `{qty_units:,.4f}` unidades de `{symbol}` | "
        f"**Exposição Total:** `${position_notional:,.2f} USD` | "
        f"**Alavancagem Efetiva:** `{leverage_req:.2f}x` sobre a banca de `${capital_usd:,.2f} USD` "
        f"(Risco máximo de **${risk_usd:,.2f} USD** no Stop Loss)."
    )
