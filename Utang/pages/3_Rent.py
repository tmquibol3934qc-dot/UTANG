import streamlit as st
from db_helper import connect_db
import difflib
import datetime

st.set_page_config(layout="centered", page_title="Rent Tracker")
st.title("🏠 Pamamahala ng Rentahan")
st.write("---")

db = connect_db()
cursor = db.cursor(dictionary=True)

# READ: Kunin lahat ng Kliyente na under sa "Rent"
cursor.execute("SELECT id, pangalan FROM kliyente WHERE kategorya = 'Rent'")
mga_kliyente = cursor.fetchall()

opsyon_pangalan = ["-- Pumili ng Pangalan/Kwarto --", "➕ Magdagdag ng Bagong Umuupa"]
for k in mga_kliyente:
    opsyon_pangalan.append(k['pangalan'])

piling_opsyon = st.selectbox("Kwarto o Pangalan:", opsyon_pangalan)

# ==========================================
# CREATE: Mag-add ng Bagong Umuupa (May Anti-Duplicate)
# ==========================================
if piling_opsyon == "➕ Magdagdag ng Bagong Umuupa":
    bagong_pangalan = st.text_input("Pangalan ng Umuupa (e.g., Room 3 - Cardo):")

    if st.button("I-save ang Umuupa", use_container_width=True):
        if bagong_pangalan:
            mga_kasalukuyang_pangalan = [k['pangalan'] for k in mga_kliyente]
            kamukha = difflib.get_close_matches(bagong_pangalan, mga_kasalukuyang_pangalan, n=1, cutoff=0.7)

            if kamukha:
                st.warning(f"⚠️ TEKA LANG! May katunog o kamukha nang nakalista: **{kamukha[0]}**.")
                st.info("Kung parehas lang sila, huwag na i-save at hanapin na lang sa dropdown.")

                if st.button("I-save pa rin (Magkaibang kwarto/tao ito)"):
                    cursor.execute("INSERT INTO kliyente (pangalan, kategorya) VALUES (%s, %s)",
                                   (bagong_pangalan, 'Rent'))
                    db.commit()
                    st.success(f"Naidagdag ang {bagong_pangalan} sa rentahan!")
                    st.rerun()
            else:
                cursor.execute("INSERT INTO kliyente (pangalan, kategorya) VALUES (%s, %s)", (bagong_pangalan, 'Rent'))
                db.commit()
                st.success(f"Naidagdag ang {bagong_pangalan} sa rentahan!")
                st.rerun()

# ==========================================
# READ & UPDATE: IMPORMASYON NG UMUUPA
# ==========================================
elif piling_opsyon != "-- Pumili ng Pangalan/Kwarto --":
    kliyente_id = next((k['id'] for k in mga_kliyente if k['pangalan'] == piling_opsyon), None)

    # --- PAGE RESETTER PARA SA PAGINATION ---
    if 'active_client_rent' not in st.session_state or st.session_state.active_client_rent != kliyente_id:
        st.session_state.active_client_rent = kliyente_id
        st.session_state.page_rent = 0
    # -----------------------------------------------

    st.write("---")
    st.subheader(f"📄 Impormasyon ng {piling_opsyon}")

    # Kunin lahat ng history ng bayad
    cursor.execute(
        "SELECT * FROM transaksyon WHERE kliyente_id = %s AND uri_ng_transaksyon = 'Bayad' ORDER BY petsa DESC",
        (kliyente_id,))
    history_bayad = cursor.fetchall()

    # --- FORM NG PAGBABAYAD ---
    bayad = st.number_input("Halaga ng Bayad sa Renta (₱):", min_value=0.0, step=500.0)

    st.write("**Para sa anong buwan at taon ang bayad?**")
    col_buwan, col_taon = st.columns(2)

    with col_buwan:
        listahan_ng_buwan = [
            "January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November", "December"
        ]
        # Pwedeng kunin agad ang current month para default, pero okay na 'tong naka-Enero muna or manual select
        kasalukuyang_buwan_idx = datetime.datetime.now().month - 1
        piling_buwan = st.selectbox("Buwan:", listahan_ng_buwan, index=kasalukuyang_buwan_idx)

    with col_taon:
        kasalukuyang_taon = datetime.datetime.now().year
        # Maglagay tayo ng 3 taon: Nakaraan, Ngayon, at Susunod na taon
        listahan_ng_taon = [str(kasalukuyang_taon - 1), str(kasalukuyang_taon), str(kasalukuyang_taon + 1)]
        # Naka-default na sa gitna (index 1) which is ang current year
        piling_taon = st.selectbox("Taon:", listahan_ng_taon, index=1)

    # Pagsasamahin natin yung dalawang napili bago i-save sa database
    buwan_sakop = f"{piling_buwan} {piling_taon}"

    # Ang Confirmation Gate para iwas double/wrong input nina Papa at Mama
    kumpirma = st.checkbox("Kumpirmahin ang bayad at buwan")

    if st.button("I-save ang Bayad sa Renta", use_container_width=True):
        if not kumpirma:
            st.warning("⚠️ Paki-check ang box para kumpirmahin ang bayad.")
        elif bayad > 0 and buwan_sakop:
            deskripsyon = f"Bayad para sa {buwan_sakop}"
            cursor.execute(
                "INSERT INTO transaksyon (kliyente_id, uri_ng_transaksyon, halaga, deskripsyon) VALUES (%s, %s, %s, %s)",
                (kliyente_id, 'Bayad', bayad, deskripsyon))
            db.commit()
            st.success(f"Naitala ang ₱{bayad:,.2f} na bayad para sa {buwan_sakop}.")
            st.rerun()
        else:
            st.error("❌ Maglagay ng tamang halaga at kung para sa anong buwan ang bayad.")

    st.write("---")
    st.write("**Kasaysayan ng Bayad sa Renta:**")

    # --- PAGINATED RENT HISTORY DISPLAY ---
    if history_bayad:
        items_per_page = 10
        total_pages = (len(history_bayad) - 1) // items_per_page + 1

        start_idx = st.session_state.page_rent * items_per_page
        end_idx = start_idx + items_per_page
        rent_display = history_bayad[start_idx:end_idx]

        # Scrollable container para malinis
        with st.container(height=250):
            for transaksyon in rent_display:
                petsa_format = transaksyon['petsa'].strftime("%B %d, %Y")
                st.markdown(
                    f"• **{petsa_format}** — ₱{float(transaksyon['halaga']):,.2f} *( {transaksyon['deskripsyon']} )*")

        # UI ng Pagination Buttons (Nakaraan / Susunod)
        if total_pages > 1:
            col_prev, col_page, col_next = st.columns([1, 2, 1])
            with col_prev:
                if st.session_state.page_rent > 0:
                    if st.button("⬅️ Nakaraan", key="prev_rent", use_container_width=True):
                        st.session_state.page_rent -= 1
                        st.rerun()
            with col_page:
                st.markdown(
                    f"<div style='text-align: center; padding-top: 10px;'>Pahina {st.session_state.page_rent + 1} / {total_pages}</div>",
                    unsafe_allow_html=True)
            with col_next:
                if st.session_state.page_rent < total_pages - 1:
                    if st.button("Susunod ➡️", key="next_rent", use_container_width=True):
                        st.session_state.page_rent += 1
                        st.rerun()
    else:
        st.error("🚨 BABALA: Walang nakatalang bayad para sa umuupang ito!")
    # ---------------------------------------------





cursor.close()
db.close()