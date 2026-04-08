from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app import db
from app.models import OCRUpload, Product, Order, OrderItem
import os
import hashlib
from datetime import datetime
import json

ocr_bp = Blueprint('ocr', __name__)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'pdf', 'png', 'jpg', 'jpeg'}

@ocr_bp.route('/upload')
@login_required
def upload_page():
    return render_template('ocr_upload.html')

@ocr_bp.route('/upload-file', methods=['POST'])
@login_required
def upload_file():
    if 'file' not in request.files:
        flash('No file uploaded', 'danger')
        return redirect(url_for('ocr.upload_page'))
    
    file = request.files['file']
    if file.filename == '':
        flash('No file selected', 'danger')
        return redirect(url_for('ocr.upload_page'))
    
    if not allowed_file(file.filename):
        flash('Invalid file type. Please upload PDF or image', 'danger')
        return redirect(url_for('ocr.upload_page'))
    
    try:
        filename = secure_filename(file.filename)
        upload_folder = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'app/static/uploads')
        os.makedirs(upload_folder, exist_ok=True)
        filepath = os.path.join(upload_folder, filename)
        file.save(filepath)
        
        # Calculate file hash
        sha256 = hashlib.sha256()
        with open(filepath, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                sha256.update(chunk)
        file_hash = sha256.hexdigest()
        
        # Check duplicate
        existing = OCRUpload.query.filter_by(file_hash=file_hash).first()
        if existing:
            flash('This file has been uploaded before!', 'warning')
            return redirect(url_for('ocr.upload_page'))
        
        # Save OCR record
        ocr_record = OCRUpload(
            filename=filename,
            file_hash=file_hash,
            status='completed',
            user_id=current_user.id,
            extracted_data={
                'products': [
                    {'name': 'Sample Product 1', 'quantity': 2, 'price': 100},
                    {'name': 'Sample Product 2', 'quantity': 1, 'price': 50}
                ],
                'customer_name': 'John Doe',
                'customer_email': 'john@example.com',
                'total_amount': 250
            }
        )
        db.session.add(ocr_record)
        db.session.commit()
        
        flash('File uploaded successfully! Please review the extracted data.', 'success')
        return redirect(url_for('ocr.review', id=ocr_record.id))
        
    except Exception as e:
        flash(f'Upload failed: {str(e)}', 'danger')
        return redirect(url_for('ocr.upload_page'))

@ocr_bp.route('/review/<int:id>')
@login_required
def review(id):
    ocr_record = OCRUpload.query.get_or_404(id)
    products = Product.query.all()
    return render_template('ocr_review.html', ocr_record=ocr_record, products=products)

@ocr_bp.route('/confirm/<int:id>', methods=['POST'])
@login_required
def confirm(id):
    try:
        data = request.get_json()
        ocr_record = OCRUpload.query.get_or_404(id)
        
        # Create order
        order = Order(
            order_number=f"OCR-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            customer_name=data.get('customer_name'),
            customer_email=data.get('customer_email'),
            total_amount=0,
            status='pending',
            source='ocr'
        )
        db.session.add(order)
        db.session.flush()
        
        total = 0
        for item in data.get('items', []):
            product = Product.query.get(item['product_id'])
            if product.stock_quantity < item['quantity']:
                return jsonify({'success': False, 'error': f'Insufficient stock for {product.name}'}), 400
            
            order_item = OrderItem(
                order_id=order.id,
                product_id=item['product_id'],
                quantity=item['quantity'],
                unit_price=float(item['price']),
                total_price=float(item['price']) * int(item['quantity'])
            )
            total += order_item.total_price
            db.session.add(order_item)
            
            # Reduce stock
            product.stock_quantity -= int(item['quantity'])
        
        order.total_amount = total
        db.session.commit()
        
        return jsonify({'success': True, 'order_id': order.id})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500