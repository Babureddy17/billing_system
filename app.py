import streamlit as st
from datetime import datetime
from database import BillingDatabase
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
import io
import base64
# Page configuration
st.set_page_config(
    page_title="Billing System",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)
# Initialize database
@st.cache_resource
def init_database():
    return BillingDatabase()

db = init_database()



# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .success-message {
        background-color: #d4edda;
        color: #155724;
        padding: 0.75rem;
        border-radius: 0.25rem;
        border: 1px solid #c3e6cb;
    }
    .error-message {
        background-color: #f8d7da;
        color: #721c24;
        padding: 0.75rem;
        border-radius: 0.25rem;
        border: 1px solid #f5c6cb;
    }
    .data-table {
        border-collapse: collapse;
        width: 100%;
        margin: 1rem 0;
    }
    .data-table th, .data-table td {
        border: 1px solid #ddd;
        padding: 8px;
        text-align: left;
    }
    .data-table th {
        background-color: #f2f2f2;
        font-weight: bold;
    }
    .data-table tr:nth-child(even) {
        background-color: #f9f9f9;
    }
</style>
""", unsafe_allow_html=True)

# Sidebar navigation
st.sidebar.title("🏢 Billing System")
page = st.sidebar.selectbox(
    "Navigate to:",
    ["Dashboard", "Customers", "Products", "Create Invoice", "Invoice History"]
)

def display_table(data, headers):
    """Display data in a simple HTML table"""
    if not data:
        st.info("No data to display")
        return
    
    table_html = '<table class="data-table">'
    
    # Headers
    table_html += '<tr>'
    for header in headers:
        table_html += f'<th>{header}</th>'
    table_html += '</tr>'
    
    # Data rows
    for row in data:
        table_html += '<tr>'
        for header in headers:
            value = row.get(header, '')
            if isinstance(value, float):
                value = f"{value:.2f}"
            table_html += f'<td>{value}</td>'
        table_html += '</tr>'
    
    table_html += '</table>'
    st.markdown(table_html, unsafe_allow_html=True)

def generate_pdf_invoice(invoice_data):
    """Generate PDF invoice"""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    # Title
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        spaceAfter=30,
        alignment=1  # Center alignment
    )
    story.append(Paragraph("INVOICE", title_style))
    
    # Invoice details
    invoice_info = [
        ['Invoice Number:', invoice_data['invoice_number']],
        ['Date:', invoice_data['created_at'][:10]],
        ['Status:', invoice_data['status'].upper()]
    ]
    
    invoice_table = Table(invoice_info, colWidths=[2*inch, 3*inch])
    invoice_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 12),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
    ]))
    story.append(invoice_table)
    story.append(Spacer(1, 20))
    
    # Customer details
    story.append(Paragraph("Bill To:", styles['Heading2']))
    customer_info = f"""
    {invoice_data['customer_name']}<br/>
    {invoice_data['customer_email']}<br/>
    {invoice_data['customer_phone']}<br/>
    {invoice_data['customer_address']}
    """
    story.append(Paragraph(customer_info, styles['Normal']))
    story.append(Spacer(1, 20))
    
    # Items table
    items_data = [['Product', 'Quantity', 'Unit Price', 'Total']]
    for item in invoice_data['items']:
        items_data.append([
            item['product_name'],
            str(item['quantity']),
            f"${item['unit_price']:.2f}",
            f"${item['total_price']:.2f}"
        ])
    
    items_table = Table(items_data, colWidths=[3*inch, 1*inch, 1.5*inch, 1.5*inch])
    items_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 14),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    story.append(items_table)
    story.append(Spacer(1, 20))
    
    # Totals
    totals_data = [
        ['Subtotal:', f"${invoice_data['subtotal']:.2f}"],
        [f'Discount ({invoice_data["discount_rate"]}%):', f"-${invoice_data['discount_amount']:.2f}"],
        [f'Tax ({invoice_data["tax_rate"]}%):', f"${invoice_data['tax_amount']:.2f}"],
        ['Total:', f"${invoice_data['total_amount']:.2f}"]
    ]
    
    totals_table = Table(totals_data, colWidths=[4*inch, 2*inch])
    totals_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, -1), (-1, -1), 14),
        ('LINEABOVE', (0, -1), (-1, -1), 2, colors.black),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
    ]))
    story.append(totals_table)
    
    doc.build(story)
    buffer.seek(0)
    return buffer

def download_pdf_link(pdf_buffer, filename):
    """Create download link for PDF"""
    b64 = base64.b64encode(pdf_buffer.read()).decode()
    href = f'<a href="data:application/pdf;base64,{b64}" download="{filename}">Download PDF Invoice</a>'
    return href

# Dashboard Page
if page == "Dashboard":
    st.markdown('<h1 class="main-header">📊 Dashboard</h1>', unsafe_allow_html=True)
    
    # Get statistics
    customers = db.get_customers()
    products = db.get_products()
    invoices = db.get_invoices()
    
    total_revenue = sum(invoice['total_amount'] for invoice in invoices)
    pending_invoices = len([inv for inv in invoices if inv['status'] == 'pending'])
    
    # Metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Customers", len(customers))
    
    with col2:
        st.metric("Total Products", len(products))
    
    with col3:
        st.metric("Total Invoices", len(invoices))
    
    with col4:
        st.metric("Total Revenue", f"${total_revenue:.2f}")
    
    # Recent invoices
    if invoices:
        st.subheader("Recent Invoices")
        recent_invoices = invoices[:5]
        display_table(recent_invoices, ['invoice_number', 'customer_name', 'total_amount', 'status', 'created_at'])

# Customers Page
elif page == "Customers":
    st.markdown('<h1 class="main-header">👥 Customer Management</h1>', unsafe_allow_html=True)
    
    tab1, tab2 = st.tabs(["View Customers", "Add Customer"])
    
    with tab1:
        customers = db.get_customers()
        if customers:
            display_table(customers, ['id', 'name', 'email', 'phone', 'address', 'created_at'])
            
            # Delete customer
            st.subheader("Delete Customer")
            customer_to_delete = st.selectbox(
                "Select customer to delete:",
                options=[f"{c['name']} ({c['email']})" for c in customers],
                key="delete_customer"
            )
            
            if st.button("Delete Customer", type="secondary"):
                customer_id = next(c['id'] for c in customers if f"{c['name']} ({c['email']})" == customer_to_delete)
                if db.delete_customer(customer_id):
                    st.success("Customer deleted successfully!")
                    st.rerun()
                else:
                    st.error("Cannot delete customer with existing invoices!")
        else:
            st.info("No customers found. Add your first customer!")
    
    with tab2:
        with st.form("add_customer"):
            st.subheader("Add New Customer")
            name = st.text_input("Name*", placeholder="Enter customer name")
            email = st.text_input("Email*", placeholder="Enter email address")
            phone = st.text_input("Phone", placeholder="Enter phone number")
            address = st.text_area("Address", placeholder="Enter address")
            
            if st.form_submit_button("Add Customer", type="primary"):
                if name and email:
                    try:
                        db.add_customer(name, email, phone, address)
                        st.success(f"Customer '{name}' added successfully!")
                        st.rerun()
                    except ValueError as e:
                        st.error(str(e))
                else:
                    st.error("Name and email are required!")

# Products Page
elif page == "Products":
    st.markdown('<h1 class="main-header">📦 Product Management</h1>', unsafe_allow_html=True)
    
    tab1, tab2 = st.tabs(["View Products", "Add Product"])
    
    with tab1:
        products = db.get_products()
        if products:
            display_table(products, ['id', 'name', 'description', 'price', 'created_at'])
            
            # Delete product
            st.subheader("Delete Product")
            product_to_delete = st.selectbox(
                "Select product to delete:",
                options=[f"{p['name']} - ${p['price']:.2f}" for p in products],
                key="delete_product"
            )
            
            if st.button("Delete Product", type="secondary"):
                product_id = next(p['id'] for p in products if f"{p['name']} - ${p['price']:.2f}" == product_to_delete)
                if db.delete_product(product_id):
                    st.success("Product deleted successfully!")
                    st.rerun()
                else:
                    st.error("Cannot delete product used in invoices!")
        else:
            st.info("No products found. Add your first product!")
    
    with tab2:
        with st.form("add_product"):
            st.subheader("Add New Product")
            name = st.text_input("Product Name*", placeholder="Enter product name")
            description = st.text_area("Description", placeholder="Enter product description")
            price = st.number_input("Price*", min_value=0.01, step=0.01, format="%.2f")
            
            if st.form_submit_button("Add Product", type="primary"):
                if name and price > 0:
                    db.add_product(name, description, price)
                    st.success(f"Product '{name}' added successfully!")
                    st.rerun()
                else:
                    st.error("Product name and valid price are required!")

# Create Invoice Page
elif page == "Create Invoice":
    st.markdown('<h1 class="main-header">📄 Create Invoice</h1>', unsafe_allow_html=True)
    
    customers = db.get_customers()
    products = db.get_products()
    
    if not customers:
        st.warning("Please add customers before creating invoices!")
        st.stop()
    
    if not products:
        st.warning("Please add products before creating invoices!")
        st.stop()
    
    with st.form("create_invoice"):
        # Customer selection
        customer_options = [f"{c['name']} ({c['email']})" for c in customers]
        selected_customer = st.selectbox("Select Customer*", customer_options)
        customer_id = next(c['id'] for c in customers if f"{c['name']} ({c['email']})" == selected_customer)
        
        # Invoice items
        st.subheader("Invoice Items")
        
        # Initialize session state for items
        if 'invoice_items' not in st.session_state:
            st.session_state.invoice_items = []
        
        # Add item section
        col1, col2, col3 = st.columns([3, 1, 1])
        
        with col1:
            product_options = [f"{p['name']} - ${p['price']:.2f}" for p in products]
            selected_product = st.selectbox("Select Product", product_options, key="product_select")
        
        with col2:
            quantity = st.number_input("Quantity", min_value=1, value=1, key="quantity_input")
        
        with col3:
            if st.form_submit_button("Add Item", type="secondary"):
                product_id = next(p['id'] for p in products if f"{p['name']} - ${p['price']:.2f}" == selected_product)
                product = next(p for p in products if p['id'] == product_id)
                
                item = {
                    'product_id': product_id,
                    'product_name': product['name'],
                    'quantity': quantity,
                    'unit_price': product['price'],
                    'total_price': quantity * product['price']
                }
                st.session_state.invoice_items.append(item)
        
        # Display current items
        if st.session_state.invoice_items:
            st.subheader("Current Items")
            display_table(st.session_state.invoice_items, ['product_name', 'quantity', 'unit_price', 'total_price'])
            
            if st.form_submit_button("Clear All Items", type="secondary"):
                st.session_state.invoice_items = []
                st.rerun()
        
        # Tax and discount
        col1, col2 = st.columns(2)
        with col1:
            tax_rate = st.number_input("Tax Rate (%)", min_value=0.0, max_value=100.0, value=0.0, step=0.1)
        
        with col2:
            discount_rate = st.number_input("Discount Rate (%)", min_value=0.0, max_value=100.0, value=0.0, step=0.1)
        
        # Create invoice
        if st.form_submit_button("Create Invoice", type="primary"):
            if st.session_state.invoice_items:
                try:
                    invoice_number = db.create_invoice(
                        customer_id=customer_id,
                        items=st.session_state.invoice_items,
                        tax_rate=tax_rate,
                        discount_rate=discount_rate
                    )
                    st.success(f"Invoice {invoice_number} created successfully!")
                    st.session_state.invoice_items = []
                    st.rerun()
                except Exception as e:
                    st.error(f"Error creating invoice: {str(e)}")
            else:
                st.error("Please add at least one item to the invoice!")

# Invoice History Page
elif page == "Invoice History":
    st.markdown('<h1 class="main-header">📋 Invoice History</h1>', unsafe_allow_html=True)
    
    invoices = db.get_invoices()
    
    if invoices:
        # Display invoices table
        display_table(invoices, ['invoice_number', 'customer_name', 'subtotal', 'tax_amount', 'discount_amount', 'total_amount', 'status', 'created_at'])
        
        # Invoice details and PDF generation
        st.subheader("Invoice Details")
        invoice_options = [f"{inv['invoice_number']} - {inv['customer_name']}" for inv in invoices]
        selected_invoice = st.selectbox("Select Invoice for Details", invoice_options)
        
        if selected_invoice:
            invoice_id = next(inv['id'] for inv in invoices if f"{inv['invoice_number']} - {inv['customer_name']}" == selected_invoice)
            invoice_details = db.get_invoice_details(invoice_id)
            
            if invoice_details:
                # Display invoice details
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write("**Invoice Information:**")
                    st.write(f"Invoice Number: {invoice_details['invoice_number']}")
                    st.write(f"Date: {invoice_details['created_at'][:10]}")
                    st.write(f"Status: {invoice_details['status']}")
                    
                    st.write("**Customer Information:**")
                    st.write(f"Name: {invoice_details['customer_name']}")
                    st.write(f"Email: {invoice_details['customer_email']}")
                    st.write(f"Phone: {invoice_details['customer_phone']}")
                    st.write(f"Address: {invoice_details['customer_address']}")
                
                with col2:
                    st.write("**Financial Summary:**")
                    st.write(f"Subtotal: ${invoice_details['subtotal']:.2f}")
                    st.write(f"Discount ({invoice_details['discount_rate']}%): -${invoice_details['discount_amount']:.2f}")
                    st.write(f"Tax ({invoice_details['tax_rate']}%): ${invoice_details['tax_amount']:.2f}")
                    st.write(f"**Total: ${invoice_details['total_amount']:.2f}**")
                
                # Display items
                st.write("**Invoice Items:**")
                display_table(invoice_details['items'], ['product_name', 'quantity', 'unit_price', 'total_price'])
                
                # Generate PDF
                if st.button("Generate PDF", type="primary"):
                    pdf_buffer = generate_pdf_invoice(invoice_details)
                    st.markdown(
                        download_pdf_link(pdf_buffer, f"{invoice_details['invoice_number']}.pdf"),
                        unsafe_allow_html=True
                    )
    else:
        st.info("No invoices found. Create your first invoice!")

# Footer
st.markdown("---")
st.markdown(
    "<div style='text-align: center; color: #666;'>Built with Streamlit 💰 Billing System</div>",
    unsafe_allow_html=True
)
