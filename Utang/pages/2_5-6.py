import streamlit as st
import difflib
from db_helper import connect_db
from datetime import datetime

st.set_page_config(layout="centered", page_title="5-6 Lending")
st.title("📈 Pamamahala ng 5 - 6")
st.write("---")

db = connect_db()
cursor = db.cursor(dictionary=True)

# READ: Kunin lahat ng Kliyente na under sa "5-6"
cursor.execute("SELECT id, pangalan FROM kliyente WHERE kategorya = '5-6'")
mga_kliyente = cursor.fetchall()

opsyon_pangalan = ["-- Pumili ng Pangalan --", "➕ Magdagdag ng Bagong Tao"]
for k in mga_kliyente:
    opsyon_pangalan.append(k['pangalan'])

piling_opsyon = st.selectbox("Pangalan ng Kliyente:", opsyon_pangalan)

import difflib

# CREATE: Mag-add ng Bagong Tao (May Anti-Duplicate)
if piling_opsyon == "➕ Magdagdag ng Bagong Tao":
    bagong_pangalan = st.text_input("Pangalan ng bagong uutang:")

    if st.button("I-save ang Kliyente", use_container_width=True):
        if bagong_pangalan:
            mga_kasalukuyang_pangalan = [k['pangalan'] for k in mga_kliyente]
            kamukha = difflib.get_close_matches(bagong_pangalan, mga_kasalukuyang_pangalan, n=1, cutoff=0.7)

            if kamukha:
                st.warning(f"⚠️ TEKA LANG! May katunog o kamukha nang nakalista: **{kamukha[0]}**.")
                st.info("Kung parehas lang sila, huwag na i-save at hanapin na lang sa dropdown.")

                if st.button("I-save pa rin (Magkaibang tao ito)"):
                    cursor.execute("INSERT INTO kliyente (pangalan, kategorya) VALUES (%s, %s)",
                                   (bagong_pangalan, '5-6'))
                    db.commit()
                    st.success(f"Matagumpay na naidagdag si {bagong_pangalan} sa 5-6 list!")
                    st.rerun()
            else:
                cursor.execute("INSERT INTO kliyente (pangalan, kategorya) VALUES (%s, %s)", (bagong_pangalan, '5-6'))
                db.commit()
                st.success(f"Matagumpay na naidagdag si {bagong_pangalan} sa 5-6 list!")
                st.rerun()

elif piling_opsyon != "-- Pumili ng Pangalan --":
    kliyente_id = next((k['id'] for k in mga_kliyente if k['pangalan'] == piling_opsyon), None)

    # --- BAGONG CODE: PAGE RESETTER KUNG LUMIPAT NG TAO ---
    if 'active_client_56' not in st.session_state or st.session_state.active_client_56 != kliyente_id:
        st.session_state.active_client_56 = kliyente_id
        st.session_state.page_56 = 0
    # -------------------------------------------------------

    st.write("---")
    st.subheader(f"📄 Impormasyon ni {piling_opsyon}")

    cursor.execute("SELECT * FROM transaksyon WHERE kliyente_id = %s ORDER BY petsa DESC", (kliyente_id,))
    transaksyons = cursor.fetchall()

    total_loan = sum([float(t['halaga']) for t in transaksyons if t['uri_ng_transaksyon'] == 'Inutang'])
    total_hulog = sum([float(t['halaga']) for t in transaksyons if t['uri_ng_transaksyon'] == 'Hulog'])
    kasalukuyang_balance = total_loan - total_hulog

    st.metric(label="Kasalukuyang Balance", value=f"₱{kasalukuyang_balance:,.2f}")

    # --- BAGONG CODE: PAGINATED HULOG HISTORY ---
    st.write("**💸 Kasaysayan ng mga Hulog:**")
    mga_hulog = [t for t in transaksyons if t['uri_ng_transaksyon'] == 'Hulog']

    if mga_hulog:
        items_per_page = 10
        total_pages = (len(mga_hulog) - 1) // items_per_page + 1

        # Kunin lang ang 10 items para sa kasalukuyang page
        start_idx = st.session_state.page_56 * items_per_page
        end_idx = start_idx + items_per_page
        hulog_display = mga_hulog[start_idx:end_idx]

        with st.container(height=250):
            for hulog in hulog_display:
                petsa_oras = hulog['petsa'].strftime("%b %d, %Y - %I:%M %p")
                st.markdown(f"✅ Nagbayad ng **₱{float(hulog['halaga']):,.2f}** noong *( {petsa_oras} )*")

        # UI ng Pagination Buttons
        if total_pages > 1:
            col_prev, col_page, col_next = st.columns([1, 2, 1])
            with col_prev:
                if st.session_state.page_56 > 0:
                    if st.button("⬅️ Nakaraan", key="prev_56", use_container_width=True):
                        st.session_state.page_56 -= 1
                        st.rerun()
            with col_page:
                st.markdown(
                    f"<div style='text-align: center; padding-top: 10px;'>Pahina {st.session_state.page_56 + 1} / {total_pages}</div>",
                    unsafe_allow_html=True)
            with col_next:
                if st.session_state.page_56 < total_pages - 1:
                    if st.button("Susunod ➡️", key="next_56", use_container_width=True):
                        st.session_state.page_56 += 1
                        st.rerun()
    else:
        st.info("Wala pang nakatalang hulog ang kliyenteng ito. Singilin mo na!")
    # --------------------------------------------

    st.write("---")
    if kasalukuyang_balance > 0:
        # Naka-lock din ang max_value sa current balance
        hulog = st.number_input("Halaga ng Hulog ngayong araw (₱):", min_value=0.0,
                                max_value=float(kasalukuyang_balance), step=100.0)

        # Ang Confirmation Gate
        kumpirma = st.checkbox("Tama at siguradong halaga ito")

        if st.button("I-save ang Hulog", use_container_width=True):
            if not kumpirma:
                st.warning("⚠️ Paki-kumpirma muna bago i-save para iwas typo sa pera.")
            elif hulog <= 0:
                st.error("❌ Maglagay ng tamang halaga ng hulog.")
            else:
                cursor.execute(
                    "INSERT INTO transaksyon (kliyente_id, uri_ng_transaksyon, halaga, deskripsyon) VALUES (%s, %s, %s, %s)",
                    (kliyente_id, 'Hulog', hulog, 'Arawang hulog'))
                db.commit()
                st.success(f"Nakapag-hulog ng ₱{hulog:,.2f}.")
                st.rerun()
    else:
        st.success("🎉 Fully Paid na ang buong utang ng taong ito! Pwede na siya umutang ulit.")
        with st.expander("🔄 Mag-loan ng Bago?"):
            bagong_loan = st.number_input("Halaga ng Bagong Loan (₱):", min_value=0.0, step=500.0)
            if st.button("I-proseso ang Bagong Loan", use_container_width=True):
                if bagong_loan > 0:
                    cursor.execute(
                        "INSERT INTO transaksyon (kliyente_id, uri_ng_transaksyon, halaga, deskripsyon) VALUES (%s, %s, %s, %s)",
                        (kliyente_id, 'Inutang', bagong_loan, 'Bagong 5-6 Loan'))
                    db.commit()
                    st.success("Naitala na ang bagong loan.")
                    st.rerun()



cursor.close()
db.close()