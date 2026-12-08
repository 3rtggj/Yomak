import streamlit as st

st.set_page_config(page_title="يومك", page_icon="💪")
st.title("يومك - Yomak 💙")
st.write("تطبيقك اليومي للرياضة والصحة")

name = st.text_input("الاسم")
age = st.number_input("العمر", 5, 80, 15)
height = st.number_input("الطول بالسم", 100, 220, 150)
weight = st.number_input("الوزن بالكجم", 20, 150, 30)
goal = st.selectbox("هدفك", ["زيادة وزن", "ثبات", "نقصان وزن", "لياقة"])

if st.button("احسب خطتي"):
    ideal_min = round((height/100)**2 * 18.5, 1)
    ideal_max = round((height/100)**2 * 24.9, 1)
    st.success(f"أهلاً {name} - الوزن المثالي لك: من {ideal_min} إلى {ideal_max} كجم")
    st.subheader("تمارينك اليوم:")
    st.write("1. القرفصاء - 3 × 10")
    st.write("2. الضغط على الركبتين - 3 × 8")
    st.write("3. البلانك - 3 × 15-20 ثانية")
    st.write("4. الجسر - 3 × 12")
    st.write("5. الاندفاع الأمامي - 3 × 8 لكل رجل")
    st.write("6. الطائر والكلب - 3 × 10 لكل جهة")
    st.write("7. التعلق بالبار - 3 × 10-15 ثانية")
    st.write("8. رفع الركبة - 3 × 20 ثانية")
    st.subheader("أكلك اليوم:")
    st.write("فطور: بيض + خبز + حليب | غداء: رز + دجاج | عشاء: تونة + خبز")
    st.write("موية: 6-8 أكواب | نوم: 8-10 ساعات")
