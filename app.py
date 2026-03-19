from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'restaurant_secret_key'

# Database Configuration (SQLite)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///restaurant.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# --- DATABASE MODELS ---
class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    date_created = db.Column(db.DateTime, default=datetime.utcnow)
    subtotal = db.Column(db.Float, nullable=False)
    tax = db.Column(db.Float, nullable=False)
    total = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(50), nullable=False)
    # Relationship to get items belonging to this order
    items = db.relationship('OrderItem', backref='order', lazy=True)

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    item_name = db.Column(db.String(100), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)

# Initialize Database
with app.app_context():
    db.create_all()

# --- MENU DATA ---
MENU = {
    "Burger": 10.99, "Pizza": 12.50, "Pasta": 9.00,
    "Salad": 7.50, "Coke": 2.50, "Coffee": 3.00
}

@app.route('/')
def index():
    if 'cart' not in session:
        session['cart'] = {}
    return render_template('index.html', menu=MENU, cart=session['cart'])

@app.route('/add/<item_name>')
def add_to_cart(item_name):
    cart = session.get('cart', {})
    cart[item_name] = cart.get(item_name, 0) + 1
    session['cart'] = cart
    return redirect(url_for('index'))

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    cart = session.get('cart', {})
    if not cart: return redirect(url_for('index'))

    subtotal = sum(MENU[item] * qty for item, qty in cart.items())
    tax = subtotal * 0.05
    total = subtotal + tax

    if request.method == 'POST':
        payment_method = request.form.get('payment_method')
        
        # 1. Save Main Order
        new_order = Order(
            subtotal=subtotal,
            tax=tax,
            total=total,
            payment_method=payment_method
        )
        db.session.add(new_order)
        db.session.flush() # This gets us the order ID before committing

        # 2. Save Individual Items
        for item_name, qty in cart.items():
            order_item = OrderItem(
                order_id=new_order.id,
                item_name=item_name,
                quantity=qty,
                price=MENU[item_name]
            )
            db.session.add(order_item)
        
        db.session.commit()
        session.pop('cart', None)
        return render_template('success.html', total=total, method=payment_method)

    return render_template('checkout.html', cart=cart, menu=MENU, subtotal=subtotal, tax=tax, total=total)

# New Route to view all orders
@app.route('/orders')
def view_orders():
    all_orders = Order.query.order_by(Order.date_created.desc()).all()
    return render_template('orders.html', orders=all_orders)

if __name__ == '__main__':
    app.run(debug=True)