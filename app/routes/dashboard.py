from flask import Blueprint, render_template
from flask_login import login_required
from app.models import Product, Order
from datetime import datetime, timedelta

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/')
@login_required
def index():
    # Stats
    total_products = Product.query.count()
    low_stock = Product.query.filter(Product.stock_quantity <= Product.low_stock_threshold).count()
    total_orders = Order.query.count()
    pending_orders = Order.query.filter_by(status='pending').count()
    
    # Recent orders
    recent_orders = Order.query.order_by(Order.order_date.desc()).limit(10).all()
    
    # Low stock products
    low_stock_products = Product.query.filter(
        Product.stock_quantity <= Product.low_stock_threshold
    ).limit(10).all()
    
    return render_template('dashboard.html',
                         total_products=total_products,
                         low_stock=low_stock,
                         total_orders=total_orders,
                         pending_orders=pending_orders,
                         recent_orders=recent_orders,
                         low_stock_products=low_stock_products)