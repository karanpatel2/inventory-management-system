from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Product

products_bp = Blueprint('products', __name__)

@products_bp.route('/')
@login_required
def list_products():
    search = request.args.get('search', '')
    page = request.args.get('page', 1, type=int)
    
    query = Product.query
    if search:
        query = query.filter(Product.name.ilike(f'%{search}%'))
    
    products = query.order_by(Product.created_at.desc()).paginate(page=page, per_page=20)
    return render_template('products.html', products=products, search=search)

@products_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_product():
    if request.method == 'POST':
        # Check duplicate SKU
        existing = Product.query.filter_by(sku=request.form['sku']).first()
        if existing:
            flash('Product with this SKU already exists!', 'danger')
            return redirect(url_for('products.add_product'))
        
        product = Product(
            sku=request.form['sku'],
            name=request.form['name'],
            description=request.form.get('description'),
            category=request.form.get('category'),
            price=float(request.form['price']),
            stock_quantity=int(request.form.get('stock_quantity', 0))
        )
        
        db.session.add(product)
        db.session.commit()
        flash('Product added successfully!', 'success')
        return redirect(url_for('products.list_products'))
    
    return render_template('product_form.html')

@products_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_product(id):
    product = Product.query.get_or_404(id)
    
    if request.method == 'POST':
        product.name = request.form['name']
        product.description = request.form.get('description')
        product.category = request.form.get('category')
        product.price = float(request.form['price'])
        product.stock_quantity = int(request.form.get('stock_quantity', 0))
        
        db.session.commit()
        flash('Product updated successfully!', 'success')
        return redirect(url_for('products.list_products'))
    
    return render_template('product_form.html', product=product)

@products_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete_product(id):
    if not current_user.is_admin():
        flash('Admin access required!', 'danger')
        return redirect(url_for('products.list_products'))
    
    product = Product.query.get_or_404(id)
    db.session.delete(product)
    db.session.commit()
    flash('Product deleted successfully!', 'success')
    return redirect(url_for('products.list_products'))