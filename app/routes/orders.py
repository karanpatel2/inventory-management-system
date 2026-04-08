from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Order, OrderItem, Product
from datetime import datetime
import random

orders_bp = Blueprint('orders', __name__)

def generate_order_number():
    return f"ORD-{datetime.now().strftime('%Y%m%d')}-{random.randint(1000,9999)}"

@orders_bp.route('/')
@login_required
def list_orders():
    status = request.args.get('status', '')
    page = request.args.get('page', 1, type=int)
    
    query = Order.query
    if status:
        query = query.filter_by(status=status)
    
    orders = query.order_by(Order.order_date.desc()).paginate(page=page, per_page=20)
    return render_template('orders.html', orders=orders, status=status)

@orders_bp.route('/view/<int:id>')
@login_required
def view_order(id):
    order = Order.query.get_or_404(id)
    return render_template('order_view.html', order=order)

@orders_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_order():
    if request.method == 'POST':
        order = Order(
            order_number=generate_order_number(),
            customer_name=request.form['customer_name'],
            customer_email=request.form.get('customer_email'),
            total_amount=0,
            status='pending'
        )
        db.session.add(order)
        db.session.flush()
        
        total = 0
        products = request.form.getlist('product_id[]')
        quantities = request.form.getlist('quantity[]')
        
        for i, product_id in enumerate(products):
            product = Product.query.get(int(product_id))
            qty = int(quantities[i])
            
            if product.stock_quantity < qty:
                flash(f'Insufficient stock for {product.name}!', 'danger')
                db.session.rollback()
                return redirect(url_for('orders.create_order'))
            
            item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                quantity=qty,
                unit_price=float(product.price),
                total_price=float(product.price) * qty
            )
            total += item.total_price
            db.session.add(item)
            
            # Reduce stock
            product.stock_quantity -= qty
        
        order.total_amount = total
        db.session.commit()
        flash('Order created successfully!', 'success')
        return redirect(url_for('orders.view_order', id=order.id))
    
    products = Product.query.filter(Product.stock_quantity > 0).all()
    return render_template('order_form.html', products=products)

@orders_bp.route('/update-status/<int:id>', methods=['POST'])
@login_required
def update_status(id):
    order = Order.query.get_or_404(id)
    new_status = request.form.get('status')
    
    order.status = new_status
    db.session.commit()
    flash(f'Order status updated to {new_status}', 'success')
    return redirect(url_for('orders.view_order', id=order.id))