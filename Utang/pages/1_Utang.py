import streamlit as st
import difflib
from db_helper import connect_db

st.set_page_config(layout="centered", page_title="Utang Management")
st.title("💸 Pamamahala ng Utang")
st.write("---")

# Kunin ang connection mula sa ating helper
db = connect_db()
cursor = db.cursor(dictionary=True)

# ==========================================
# READ: Kunin lahat ng Kliyente na under sa "Utang"
# ==========================================
cursor.execute("SELECT id, pangalan FROM kliyente WHERE kategorya = 'Utang'")
mga_kliyente = cursor.fetchall()

# Ihanda ang dropdown options (Tablet-friendly buttons and selects)
opsyon_pangalan = ["-- Pumili ng Pangalan --", "➕ Magdagdag ng Bagong Tao"]
for k in mga_kliyente:
    opsyon_pangalan.append(k['pangalan'])

piling_opsyon = st.selectbox("Pangalan ng Kliyente:", opsyon_pangalan)

# ==========================================
# CREATE: Mag-add ng Bagong Tao
# ==========================================
if piling_opsyon == "➕ Magdagdag ng Bagong Tao":
    bagong_pangalan = st.text_input("Pangalan ng bagong kliyente:")

    if st.button("I-save ang Kliyente", use_container_width=True):
        if bagong_pangalan:
            # Kunin lang ang mga pangalan mula sa dictionary list natin
            mga_kasalukuyang_pangalan = [k['pangalan'] for k in mga_kliyente]

            # Hanapin kung may kamukhang pangalan (70% similarity match)
            kamukha = difflib.get_close_matches(bagong_pangalan, mga_kasalukuyang_pangalan, n=1, cutoff=0.7)

            if kamukha:
                # Kung may kamukha, maglabas ng warning
                st.warning(f"⚠️ TEKA LANG! May katunog o kamukha nang nakalista: **{kamukha[0]}**.")
                st.info("Kung parehas lang sila, huwag na i-save at hanapin na lang ang pangalan sa dropdown.")

                # Bigyan ng override button kung magkapangalan lang talaga pero magkaibang tao
                if st.button("I-save pa rin (Magkaibang tao ito)"):
                    cursor.execute("INSERT INTO kliyente (pangalan, kategorya) VALUES (%s, %s)",
                                   (bagong_pangalan, 'Utang'))
                    db.commit()
                    st.success(f"Naidagdag si {bagong_pangalan} sa listahan!")
                    st.rerun()
            else:
                # Kung walang kamukha, diretso save agad
                cursor.execute("INSERT INTO kliyente (pangalan, kategorya) VALUES (%s, %s)", (bagong_pangalan, 'Utang'))
                db.commit()
                st.success(f"Naidagdag si {bagong_pangalan} sa listahan!")
                st.rerun()

# ==========================================
# READ, UPDATE, & DELETE: Loob ng Profile ng Kliyente
# ==========================================
# ==========================================
# READ, UPDATE, & DELETE: Loob ng Profile ng Kliyente
# ==========================================
elif piling_opsyon != "-- Pumili ng Pangalan --":
    # Hanapin ang ID ng napiling tao
    kliyente_id = next((k['id'] for k in mga_kliyente if k['pangalan'] == piling_opsyon), None)

    st.write("---")
    st.subheader(f"📄 Impormasyon ni {piling_opsyon}")

    # READ: Kunin lahat ng transaksyon niya
    cursor.execute("SELECT * FROM transaksyon WHERE kliyente_id = %s ORDER BY petsa DESC", (kliyente_id,))
    transaksyons = cursor.fetchall()

    # Kalkulahin ang Balance (Total Inutang - Total Bayad)
    total_utang = sum([float(t['halaga']) for t in transaksyons if t['uri_ng_transaksyon'] == 'Inutang'])
    total_bayad = sum([float(t['halaga']) for t in transaksyons if t['uri_ng_transaksyon'] == 'Bayad'])
    balance = total_utang - total_bayad

    st.metric(label="Kabuuhang Balance", value=f"₱{balance:,.2f}")

    # --- BAGONG CODE: LISTAHAN NG INUTANG (FIFO ALLOCATION LOGIC) ---
    st.write("**📝 Status ng mga Inutang:**")

    # UI Toggle para itago/ipakita ang bayad na
    ipakita_history = st.toggle("👁️ Ipakita ang mga bayad na (History)")

    # Kunin at i-sort ang inutang mula pinakaluma hanggang pinakabago (FIFO)
    mga_inutang = sorted([t for t in transaksyons if t['uri_ng_transaksyon'] == 'Inutang'], key=lambda x: x['petsa'])

    # Gagamitin natin ang total_bayad para unti-unting ibawas sa mga utang
    remaining_bayad = total_bayad

    if mga_inutang:
        for utang in mga_inutang:
            petsa_lang = utang['petsa'].strftime("%b %d, %Y")
            halaga = float(utang['halaga'])

            if remaining_bayad >= halaga:
                # FULLY PAID: Kulay Green at may Strikethrough
                if ipakita_history:
                    st.markdown(
                        f"~:green[• **{utang['deskripsyon']}** — ₱{halaga:,.2f} *( {petsa_lang} )* - **BAYAD NA**]~")
                remaining_bayad -= halaga  # Ibawas sa pondo

            elif remaining_bayad > 0:
                # PARTIALLY PAID: Kulay Orange kung kulang ang binayad
                balanse_nito = halaga - remaining_bayad
                st.markdown(
                    f":orange[• **{utang['deskripsyon']}** — ₱{halaga:,.2f} *( {petsa_lang} )* - **Kulang ₱{balanse_nito:,.2f}**]")
                remaining_bayad = 0  # Ubos na ang ibinayad

            else:
                # UNPAID: Kulay Red kung hindi pa umaabot yung bayad dito
                st.markdown(f":red[• **{utang['deskripsyon']}** — ₱{halaga:,.2f} *( {petsa_lang} )*]")
    else:
        st.info("Walang nakatalang inutang na items. Clean record!")
    # ----------------------------------------------------------------

    st.write("---")
    col1, col2 = st.columns(2)

    # UPDATE: Magbayad (Nabawasan ang Utang)
    # UPDATE: Magbayad (Nabawasan ang Utang)
    with col1:
        # Nilagyan natin ng max_value=float(balance) para hindi sumobra
        bayad = st.number_input("Magbayad ng Utang (₱):", min_value=0.0, max_value=float(balance), step=10.0)

        # Ang Confirmation Gate
        kumpirma = st.checkbox("Kumpirmahin ang halaga")

        if st.button("I-proseso ang Bayad", use_container_width=True):
            if not kumpirma:
                st.warning("⚠️ Paki-check ang box para kumpirmahin ang bayad.")
            elif bayad <= 0:
                st.error("❌ Maglagay ng tamang halaga ng bayad.")
            else:
                cursor.execute(
                    "INSERT INTO transaksyon (kliyente_id, uri_ng_transaksyon, halaga, deskripsyon) VALUES (%s, %s, %s, %s)",
                    (kliyente_id, 'Bayad', bayad, 'Nagbayad ng bahagi ng utang'))
                db.commit()
                st.success(f"Naiproseso ang bayad na ₱{bayad}.")
                st.rerun()

    # UPDATE: Bagong Utang (Nadagdagan ang Utang)
    with col2:
        with st.expander("➕ Uutang Ulit?"):
            item_utang = st.text_input("Pangalan ng item:")
            presyo_utang = st.number_input("Presyo (₱):", min_value=0.0, step=1.0)
            if st.button("I-save ang Utang", use_container_width=True):
                if item_utang and presyo_utang > 0:
                    cursor.execute(
                        "INSERT INTO transaksyon (kliyente_id, uri_ng_transaksyon, halaga, deskripsyon) VALUES (%s, %s, %s, %s)",
                        (kliyente_id, 'Inutang', presyo_utang, item_utang))
                    db.commit()
                    st.success(f"Naitala ang {item_utang}.")
                    st.rerun()




# Isara ang connection kapag tapos na mag-load ang page
cursor.close()
db.close()