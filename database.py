import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Optional

class BillingDatabase:
    def __init__(self, db_path: str = "billing.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize the database with required tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create customers table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                phone TEXT,
                address TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create products table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                price REAL NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create invoices table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                invoice_number TEXT UNIQUE NOT NULL,
                subtotal REAL NOT NULL,
                tax_rate REAL DEFAULT 0.0,
                tax_amount REAL DEFAULT 0.0,
                discount_rate REAL DEFAULT 0.0,
                discount_amount REAL DEFAULT 0.0,
                total_amount REAL NOT NULL,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (customer_id) REFERENCES customers (id)
            )
        ''')
        
        # Create invoice_items table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS invoice_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL,
                unit_price REAL NOT NULL,
                total_price REAL NOT NULL,
                FOREIGN KEY (invoice_id) REFERENCES invoices (id),
                FOREIGN KEY (product_id) REFERENCES products (id)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_customer(self, name: str, email: str, phone: str = "", address: str = "") -> int:
        """Add a new customer and return the customer ID"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO customers (name, email, phone, address)
                VALUES (?, ?, ?, ?)
            ''', (name, email, phone, address))
            customer_id = cursor.lastrowid
            conn.commit()
            return customer_id
        except sqlite3.IntegrityError:
            raise ValueError("Customer with this email already exists")
        finally:
            conn.close()
    
    def get_customers(self) -> List[Dict]:
        """Get all customers"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM customers ORDER BY name')
        customers = []
        for row in cursor.fetchall():
            customers.append({
                'id': row[0],
                'name': row[1],
                'email': row[2],
                'phone': row[3],
                'address': row[4],
                'created_at': row[5]
            })
        
        conn.close()
        return customers
    
    def add_product(self, name: str, description: str, price: float) -> int:
        """Add a new product and return the product ID"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO products (name, description, price)
            VALUES (?, ?, ?)
        ''', (name, description, price))
        product_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return product_id
    
    def get_products(self) -> List[Dict]:
        """Get all products"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM products ORDER BY name')
        products = []
        for row in cursor.fetchall():
            products.append({
                'id': row[0],
                'name': row[1],
                'description': row[2],
                'price': row[3],
                'created_at': row[4]
            })
        
        conn.close()
        return products
    
    def create_invoice(self, customer_id: int, items: List[Dict], tax_rate: float = 0.0, discount_rate: float = 0.0) -> str:
        """Create a new invoice and return the invoice number"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Generate invoice number
        invoice_number = f"INV-{datetime.now().strftime('%Y%m%d')}-{datetime.now().strftime('%H%M%S')}"
        
        # Calculate totals
        subtotal = sum(item['quantity'] * item['unit_price'] for item in items)
        discount_amount = subtotal * (discount_rate / 100)
        taxable_amount = subtotal - discount_amount
        tax_amount = taxable_amount * (tax_rate / 100)
        total_amount = taxable_amount + tax_amount
        
        try:
            # Insert invoice
            cursor.execute('''
                INSERT INTO invoices (customer_id, invoice_number, subtotal, tax_rate, tax_amount, 
                                    discount_rate, discount_amount, total_amount)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (customer_id, invoice_number, subtotal, tax_rate, tax_amount, 
                  discount_rate, discount_amount, total_amount))
            
            invoice_id = cursor.lastrowid
            
            # Insert invoice items
            for item in items:
                cursor.execute('''
                    INSERT INTO invoice_items (invoice_id, product_id, quantity, unit_price, total_price)
                    VALUES (?, ?, ?, ?, ?)
                ''', (invoice_id, item['product_id'], item['quantity'], 
                      item['unit_price'], item['quantity'] * item['unit_price']))
            
            conn.commit()
            return invoice_number
        finally:
            conn.close()
    
    def get_invoices(self) -> List[Dict]:
        """Get all invoices with customer information"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT i.*, c.name as customer_name, c.email as customer_email
            FROM invoices i
            JOIN customers c ON i.customer_id = c.id
            ORDER BY i.created_at DESC
        ''')
        
        invoices = []
        for row in cursor.fetchall():
            invoices.append({
                'id': row[0],
                'customer_id': row[1],
                'invoice_number': row[2],
                'subtotal': row[3],
                'tax_rate': row[4],
                'tax_amount': row[5],
                'discount_rate': row[6],
                'discount_amount': row[7],
                'total_amount': row[8],
                'status': row[9],
                'created_at': row[10],
                'customer_name': row[11],
                'customer_email': row[12]
            })
        
        conn.close()
        return invoices
    
    def get_invoice_details(self, invoice_id: int) -> Optional[Dict]:
        """Get detailed invoice information including items"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get invoice info
        cursor.execute('''
            SELECT i.*, c.name as customer_name, c.email as customer_email, 
                   c.phone as customer_phone, c.address as customer_address
            FROM invoices i
            JOIN customers c ON i.customer_id = c.id
            WHERE i.id = ?
        ''', (invoice_id,))
        
        invoice_row = cursor.fetchone()
        if not invoice_row:
            conn.close()
            return None
        
        # Get invoice items
        cursor.execute('''
            SELECT ii.*, p.name as product_name, p.description as product_description
            FROM invoice_items ii
            JOIN products p ON ii.product_id = p.id
            WHERE ii.invoice_id = ?
        ''', (invoice_id,))
        
        items = []
        for item_row in cursor.fetchall():
            items.append({
                'id': item_row[0],
                'product_id': item_row[2],
                'quantity': item_row[3],
                'unit_price': item_row[4],
                'total_price': item_row[5],
                'product_name': item_row[6],
                'product_description': item_row[7]
            })
        
        invoice = {
            'id': invoice_row[0],
            'customer_id': invoice_row[1],
            'invoice_number': invoice_row[2],
            'subtotal': invoice_row[3],
            'tax_rate': invoice_row[4],
            'tax_amount': invoice_row[5],
            'discount_rate': invoice_row[6],
            'discount_amount': invoice_row[7],
            'total_amount': invoice_row[8],
            'status': invoice_row[9],
            'created_at': invoice_row[10],
            'customer_name': invoice_row[11],
            'customer_email': invoice_row[12],
            'customer_phone': invoice_row[13],
            'customer_address': invoice_row[14],
            'items': items
        }
        
        conn.close()
        return invoice
    
    def delete_customer(self, customer_id: int) -> bool:
        """Delete a customer if they have no invoices"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Check if customer has invoices
        cursor.execute('SELECT COUNT(*) FROM invoices WHERE customer_id = ?', (customer_id,))
        invoice_count = cursor.fetchone()[0]
        
        if invoice_count > 0:
            conn.close()
            return False
        
        cursor.execute('DELETE FROM customers WHERE id = ?', (customer_id,))
        conn.commit()
        conn.close()
        return True
    
    def delete_product(self, product_id: int) -> bool:
        """Delete a product if it's not used in any invoice"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Check if product is used in invoices
        cursor.execute('SELECT COUNT(*) FROM invoice_items WHERE product_id = ?', (product_id,))
        usage_count = cursor.fetchone()[0]
        
        if usage_count > 0:
            conn.close()
            return False
        
        cursor.execute('DELETE FROM products WHERE id = ?', (product_id,))
        conn.commit()
        conn.close()
        return True
