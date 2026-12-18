# ShopEase – E-Commerce Web Application

A beginner-friendly full-stack online store built with **Python Flask, MySQL, HTML, CSS and JavaScript**.

## Features
- Product catalogue and product search
- Shopping cart and checkout
- User registration and login (hashed passwords)
- Admin/user role-based access
- Admin product add/delete management
- Order history and order tracking
- Admin can update order status
- MySQL database tables are created automatically

## 1. Requirements
- Python 3.10 or newer
- MySQL Server 8.x running on your computer

## 2. Open the project folder
Extract the ZIP file. Open Command Prompt inside the `ecommerce_web_app` folder.

## 3. Create and activate a virtual environment (Windows)
```bat
python -m venv venv
venv\Scripts\activate
```

## 4. Install packages
```bat
pip install -r requirements.txt
```

## 5. Configure MySQL
Make sure MySQL Server is running. The app creates the `ecommerce_db` database automatically.
By default it connects using:
- Host: `localhost`
- User: `root`
- Password: empty

If your MySQL root account has a password, set it before starting the app:

**Command Prompt**
```bat
set DB_PASSWORD=your_mysql_password
```

You can also set `DB_USER`, `DB_HOST` and `DB_NAME` in the same way.

## 6. Run the application
```bat
python app.py
```
Open this address in your browser: **http://127.0.0.1:5000**

## Admin login
- Email: `admin@example.com`
- Password: `Admin@123`

Change this demo password before using the project beyond local testing. New registrations are always normal user accounts; users cannot register themselves as admins.

## How to test
1. Log in with the admin account.
2. Add a product from the Admin dashboard.
3. Log out and create a normal user account.
4. Add products to cart and checkout.
5. Open **My Orders** to track the order.
6. Log in again as admin and change the order status.

## Project structure
```text
ecommerce_web_app/
├── app.py
├── requirements.txt
├── README.md
├── .env.example
├── templates/
│   └── index.html
└── static/
    ├── app.js
    └── style.css
```

## Important note
This is an educational project starter. Before public deployment, change the secret key and demo admin password, use HTTPS, add CSRF protection, validate uploaded images safely, and configure production settings (do not run Flask debug mode in production).
