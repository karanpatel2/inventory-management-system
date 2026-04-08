from app import create_app
from app.models import db, User
import os

app = create_app(os.environ.get('FLASK_ENV', 'development'))

@app.cli.command('init-db')
def init_db():
    """Initialize database with admin user"""
    db.create_all()
    
    if not User.query.filter_by(username='admin').first():
        admin = User(
            username='admin',
            email='admin@example.com',
            role='admin'
        )
        admin.set_password('Admin@123')
        db.session.add(admin)
        db.session.commit()
        print("=" * 50)
        print("✅ Admin user created!")
        print("Username: admin")
        print("Password: Admin@123")
        print("=" * 50)
    else:
        print("Admin user already exists")
    
    print("✅ Database initialized successfully")

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)