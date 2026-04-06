from flask import Flask, render_template, session, redirect, url_for, request
import sqlite3
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os

app = Flask(__name__)
app.secret_key = 'luka_secret_key'

# --- 1. إعدادات الإيميل (حط بياناتك هنا) ---
MY_EMAIL = "ososaraby@gmail.com"  # ايميلك الجيميل
APP_PASSWORD = "ugbn pdlw seqn oipb"  # الـ App Password المكون من 16 حرف

# --- 2. دالة إرسال الإيميل ---
def send_order_email(name, phone, address, total):
    msg = MIMEMultipart()
    msg['From'] = MY_EMAIL
    msg['To'] = MY_EMAIL
    msg['Subject'] = f"طلب جديد من: {name} 🛍️"

    body = f"""
    جالك أوردر جديد يا لوكا! 🥳
    --------------------------
    الاسم: {name}
    الموبايل: {phone}
    العنوان: {address}
    إجمالي المبلغ: {total} ج.م
    --------------------------
    راجع لوحة التحكم للتفاصيل.
    """
    msg.attach(MIMEText(body, 'plain', 'utf-8'))
    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(MY_EMAIL, APP_PASSWORD)
        server.send_message(msg)
        server.quit()
    except Exception as e:
        print(f"Error sending email: {e}")

# --- 3. إعدادات قاعدة البيانات ---
def get_db_connection():
    conn = sqlite3.connect('luka_care.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    conn.execute('CREATE TABLE IF NOT EXISTS Products (ID INTEGER PRIMARY KEY AUTOINCREMENT, Name TEXT, Category TEXT, Price REAL)')
    conn.execute('CREATE TABLE IF NOT EXISTS Orders (OrderID INTEGER PRIMARY KEY AUTOINCREMENT, CustomerName TEXT, Phone TEXT, Address TEXT, TotalPrice REAL, OrderDate DATETIME DEFAULT CURRENT_TIMESTAMP)')
    
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM Products')
    if cursor.fetchone()[0] == 0:
        products = [
            ('كريم لوكا المرطب', 'ترطيب', 150),
            ('سيروم فيتامين سي', 'سيروم', 400),
            ('واقي شمس لوكا', 'حماية', 420),
            ('غسول وجه عميق', 'منظفات', 190),
            ('مرطب شفاه فراولة', 'عناية شفاه', 45)
        ]
        cursor.executemany('INSERT INTO Products (Name, Category, Price) VALUES (?, ?, ?)', products)
    conn.commit()
    conn.close()

init_db()

# --- 4. المسارات (Routes) ---

@app.route('/')
def home():
    conn = get_db_connection()
    products = conn.execute('SELECT * FROM Products').fetchall()
    conn.close()
    return render_template('index.html', products=products)

@app.route('/categories')
def categories():
    return render_template('cat.html')

@app.route('/add_to_cart/<int:product_id>')
def add_to_cart(product_id):
    if 'cart' not in session:
        session['cart'] = []
    conn = get_db_connection()
    product = conn.execute('SELECT * FROM Products WHERE ID = ?', (product_id,)).fetchone()
    conn.close()
    if product:
        session['cart'].append({'id': product['ID'], 'name': product['Name'], 'price': product['Price']})
        session.modified = True
    return redirect(url_for('home'))

@app.route('/cart')
def cart():
    cart_items = session.get('cart', [])
    total = sum(item['price'] for item in cart_items)
    return render_template('cart.html', items=cart_items, total=total)

@app.route('/checkout')
def checkout():
    cart_items = session.get('cart', [])
    if not cart_items: return redirect(url_for('home'))
    total = sum(item['price'] for item in cart_items)
    return render_template('checkout.html', total=total)

@app.route('/process_payment', methods=['POST'])
def process_payment():
    name = request.form.get('customer_name')
    phone = request.form.get('phone')
    address = request.form.get('address')
    cart_items = session.get('cart', [])
    total = sum(item['price'] for item in cart_items)
    
    # حفظ في الداتابيز
    conn = get_db_connection()
    conn.execute('INSERT INTO Orders (CustomerName, Phone, Address, TotalPrice) VALUES (?, ?, ?, ?)',
                 (name, phone, address, total))
    conn.commit()
    conn.close()

    # إرسال إيميل تنبيه
    send_order_email(name, phone, address, total)

    session.pop('cart', None)
    return render_template('success.html', total=total)

@app.route('/clear_cart')
def clear_cart():
    session.pop('cart', None)
    return redirect(url_for('cart'))

# لوحة تحكم بسيطة لمشاهدة الطلبات
@app.route('/admin/orders')
def view_orders():
    conn = get_db_connection()
    orders = conn.execute('SELECT * FROM Orders ORDER BY OrderDate DESC').fetchall()
    conn.close()
    return render_template('admin_orders.html', orders=orders)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)