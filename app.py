import io
from datetime import date
import streamlit as st
from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

st.set_page_config(page_title="Invoice Generator", layout="centered")

def money(x):
    return f"${x:,.2f}"

def wrap_text(text, max_chars=88):
    words = str(text).split()
    if not words:
        return [""]
    lines = []
    current = ""
    for word in words:
        test = f"{current} {word}".strip()
        if len(test) <= max_chars:
            current = test
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines

def new_page(pdf, height):
    pdf.showPage()
    return height - 50

def build_pdf(data, logo_bytes=None):
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=LETTER)
    width, height = LETTER

    y = height - 50

    if logo_bytes:
        try:
            logo = ImageReader(io.BytesIO(logo_bytes))
            pdf.drawImage(
                logo,
                40,
                y - 42,
                width=125,
                height=50,
                preserveAspectRatio=True,
                mask="auto"
            )
            y -= 58
        except Exception:
            pass

    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(40, y, data["company_name"])
    y -= 18

    pdf.setFont("Helvetica", 10)
    pdf.drawString(40, y, data["company_address"])
    y -= 14
    pdf.drawString(40, y, data["company_phone"])
    y -= 14
    pdf.drawString(40, y, data["company_email"])
    y -= 22

    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(40, y, f"Bill to: {data['bill_to']}")
    pdf.drawString(330, y, f"Invoice Date: {data['invoice_date']}")
    y -= 16

    pdf.drawString(40, y, f"Invoice #: {data['invoice_number']}")
    pdf.drawString(330, y, f"PO #: {data['po_number']}")
    y -= 24

    pdf.setFont("Helvetica", 10)
    for line in wrap_text(data["billing_address"], 75):
        pdf.drawString(40, y, line)
        y -= 14

    y -= 6
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(40, y, f"Job Location: {data['job_location']}")
    y -= 22

    pdf.setFont("Helvetica", 10)
    for i, item in enumerate(data["items"], start=1):
        if y < 85:
            y = new_page(pdf, height)
            pdf.setFont("Helvetica", 10)

        main_line = f"{item['date']}  {i}. {item['description']}"
        wrapped = wrap_text(main_line, 82)

        first_y = y
        for line in wrapped:
            pdf.drawString(40, y, line)
            y -= 14

        if item["price"] and item["price"] > 0:
            pdf.drawRightString(570, first_y, money(item["price"]))

    if data["materials_note"].strip():
        y -= 4
        if y < 85:
            y = new_page(pdf, height)
        pdf.setFont("Helvetica-Bold", 10)
        for line in wrap_text(data["materials_note"].strip().upper(), 82):
            pdf.drawString(40, y, line)
            y -= 14

    y -= 10
    if y < 85:
        y = new_page(pdf, height)

    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(40, y, f"Total amount: {money(data['total_amount'])}")

    pdf.save()
    buffer.seek(0)
    return buffer

st.title("Construction Invoice Generator")

st.subheader("Business Information")
company_name = st.text_input("Company name", "Bethesda Construction")
company_address = st.text_input("Company address", "3 Mid Circle Dr, Maryland Heights MO 63043")
company_phone = st.text_input("Company phone", "314-303-6842")
company_email = st.text_input("Company email", "Jvalladares1969@ymail.com")

st.subheader("Logo")
uploaded_logo = st.file_uploader("Upload company logo (optional)", type=["png", "jpg", "jpeg"])

st.subheader("Invoice Information")
bill_to = st.text_input("Bill to")
invoice_date = st.date_input("Invoice date", value=date.today())
invoice_number = st.text_input("Invoice #", value=date.today().strftime("%m%d%y01"))
po_number = st.text_input("PO #")
billing_address = st.text_input("Billing address")
job_location = st.text_input("Job location")

st.subheader("Work Items")
num_items = st.number_input("Number of work items", min_value=1, max_value=30, value=5, step=1)

items = []
for i in range(int(num_items)):
    st.markdown(f"**Item {i + 1}**")
    c1, c2, c3 = st.columns([1.1, 3.5, 1.1])
    with c1:
        item_date = st.date_input("Date", value=date.today(), key=f"date_{i}")
    with c2:
        description = st.text_input("Description", key=f"desc_{i}")
    with c3:
        price = st.number_input("Price", min_value=0.0, value=0.0, step=50.0, key=f"price_{i}")

    items.append({
        "date": item_date.strftime("%m/%d/%Y"),
        "description": description,
        "price": price
    })

materials_note = st.text_area(
    "Optional note",
    value="This includes labor, materials, and supervision"
)

use_auto_total = st.checkbox("Auto-calculate total from item prices", value=True)

if use_auto_total:
    total_amount = sum(item["price"] for item in items)
    st.write(f"**Total:** {money(total_amount)}")
else:
    total_amount = st.number_input("Manual total amount", min_value=0.0, value=1000.0, step=100.0)

if st.button("Generate Invoice PDF"):
    invoice_data = {
        "company_name": company_name,
        "company_address": company_address,
        "company_phone": company_phone,
        "company_email": company_email,
        "bill_to": bill_to,
        "invoice_date": invoice_date.strftime("%m/%d/%Y"),
        "invoice_number": invoice_number,
        "po_number": po_number,
        "billing_address": billing_address,
        "job_location": job_location,
        "items": items,
        "materials_note": materials_note,
        "total_amount": total_amount,
    }

    logo_bytes = uploaded_logo.read() if uploaded_logo else None
    pdf_file = build_pdf(invoice_data, logo_bytes=logo_bytes)

    safe_name = bill_to.strip().replace(" ", "_") if bill_to.strip() else "invoice"
    st.download_button(
        label="Download Invoice PDF",
        data=pdf_file,
        file_name=f"{safe_name}_invoice.pdf",
        mime="application/pdf"
    )
