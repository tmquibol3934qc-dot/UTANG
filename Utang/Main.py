import streamlit as st
from db_helper import connect_db

# Setup ng page config (May icon na para astig sa browser tab)
st.set_page_config(layout="centered", page_title="System Dashboard", page_icon="📊")

st.title("📊 Pangkalahatang Dashboard")
st.write("---")

st.markdown("### Kumusta, Boss!")
st.write("Ito ang buod ng takbo ng ating system. Siguraduhing nakatago ang tablet kung may mga uutang na nakatingin! 👀")

# ==========================================
# KUMUHA NG LIVE DATA MULA SA DATABASE
# ==========================================
try:
    db = connect_db()
    cursor = db.cursor(dictionary=True)

    # 1. Bilangin ang mga kliyente per kategorya
    cursor.execute("SELECT kategorya, COUNT(id) as bilang FROM kliyente GROUP BY kategorya")
    kliyente_counts = {row['kategorya']: row['bilang'] for row in cursor.fetchall()}

    bilang_utang = kliyente_counts.get('Utang', 0)
    bilang_bumbay = kliyente_counts.get('5-6', 0)
    bilang_rent = kliyente_counts.get('Rent', 0)

    # 2. Kalkulahin ang total balance ng Utang sa Tindahan
    cursor.execute(
        "SELECT SUM(halaga) as total FROM transaksyon t JOIN kliyente k ON t.kliyente_id = k.id WHERE k.kategorya = 'Utang' AND t.uri_ng_transaksyon = 'Inutang'")
    utang_inutang = float(cursor.fetchone()['total'] or 0)

    cursor.execute(
        "SELECT SUM(halaga) as total FROM transaksyon t JOIN kliyente k ON t.kliyente_id = k.id WHERE k.kategorya = 'Utang' AND t.uri_ng_transaksyon = 'Bayad'")
    utang_bayad = float(cursor.fetchone()['total'] or 0)

    total_utang_balance = utang_inutang - utang_bayad

    # 3. Kalkulahin ang total balance ng 5-6 Lending
    cursor.execute(
        "SELECT SUM(halaga) as total FROM transaksyon t JOIN kliyente k ON t.kliyente_id = k.id WHERE k.kategorya = '5-6' AND t.uri_ng_transaksyon = 'Inutang'")
    bumbay_inutang = float(cursor.fetchone()['total'] or 0)

    cursor.execute(
        "SELECT SUM(halaga) as total FROM transaksyon t JOIN kliyente k ON t.kliyente_id = k.id WHERE k.kategorya = '5-6' AND t.uri_ng_transaksyon = 'Hulog'")
    bumbay_hulog = float(cursor.fetchone()['total'] or 0)

    total_bumbay_balance = bumbay_inutang - bumbay_hulog

    cursor.close()
    db.close()

except Exception as e:
    st.error(f"⚠️ May problema sa database connection: {e}")
    total_utang_balance = 0
    total_bumbay_balance = 0
    bilang_utang = bilang_bumbay = bilang_rent = 0

# ==========================================
# UI PRESENTATION NG MGA METRICS
# ==========================================
st.write("---")
st.markdown("#### 💰 Mga Pera sa Labas (Receivables)")

# Ginawang 3 columns para pantay-pantay sa tablet
col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        label="💸 Tindahan (Utang)",
        value=f"₱{total_utang_balance:,.2f}",
        delta=f"{bilang_utang} Kliyente",
        delta_color="off"
    )

with col2:
    st.metric(
        label="📈 5-6 (Lending)",
        value=f"₱{total_bumbay_balance:,.2f}",
        delta=f"{bilang_bumbay} Kliyente",
        delta_color="off"
    )

with col3:
    st.metric(
        label="🏠 Rentahan",
        value=f"{bilang_rent} Umuupa",
        delta="Active List",
        delta_color="off"
    )

st.write("---")

# Quick Navigation Guide
st.info("""
💡 **Paano Gamitin ang System:**
1. Pindutin ang **Menu (≡)** sa itaas na kaliwang bahagi ng screen.
2. Pumili ng kategorya: **Utang**, **5-6**, o **Rent**.
3. Kapag magdadagdag ng tao, i-type muna ang unang mga letra ng pangalan para iwas doble.
""")

st.success("Tandaan: Ingatan ang pag-record ng data. Magandang araw at maraming benta! 📊")