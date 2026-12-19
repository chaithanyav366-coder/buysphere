# BuySphere – Smart Online Shopping & E-Commerce Web Application

**Stack:** HTML, CSS, JavaScript (frontend) · Python Django (backend) · SQLite (database) · Razorpay test mode (payments)

## 1. Setup (Windows)
```powershell
cd buysphere
py -3.11 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py makemigrations store
python manage.py migrate
python manage.py seed_data
python manage.py createsuperuser
python manage.py runserver
```
Open http://127.0.0.1:8000/ (shop) and http://127.0.0.1:8000/admin/ (admin panel).

## 2. Razorpay test mode (optional)
Without keys the app uses a built-in **demo gateway**. For real Razorpay test mode:
1. Create a free Razorpay account, switch the dashboard to **Test Mode**, and generate API keys.
2. In the same terminal, before `runserver`:
```powershell
$env:RAZORPAY_KEY_ID="rzp_test_xxxxxxxx"
$env:RAZORPAY_KEY_SECRET="your_test_secret"
```
3. Test card: `4111 1111 1111 1111`, any future expiry, any CVV, any OTP.

## 3. Architecture
- **Frontend**: Django templates (`templates/store/*.html`) + `static/css/style.css` + `static/js/main.js`.
- **Backend**: `store/views.py` (logic), `store/models.py` (tables), `store/urls.py` (routes).
- **Database**: SQLite file `db.sqlite3`, managed through the Django ORM (`makemigrations` + `migrate`).
- **Connection flow**: Browser → URL (`urls.py`) → View (`views.py`) → Model/SQLite → Template → HTML response.

## 4. Database tables
Category, Product, Banner, Profile, CartItem, WishlistItem, Order, OrderItem (+ Django's User).

## 5. Features → where implemented
| Feature | View / URL |
|---|---|
| Home (banners, categories, featured) | `home` `/` |
| Products, search, filter, sort, pagination | `product_list` `/products/`, `/category/<slug>/` |
| Product details | `product_detail` |
| Register / Login / Logout | `register`, Django `LoginView`/`LogoutView` |
| Profile | `profile` `/profile/` |
| Cart (add/update/remove/total) | `cart_*` `/cart/` |
| Wishlist | `wishlist`, `wishlist_toggle` |
| Checkout + address | `checkout` `/checkout/` |
| Payment (COD + Razorpay test) | `payment`, `payment_verify` |
| Order history + tracking + cancel | `order_list`, `order_detail`, `order_cancel` |
| Admin dashboard | `/dashboard/` (stats) and `/admin/` (CRUD, orders, status, customers) |

## 6. Security
Passwords hashed (PBKDF2) with validators · CSRF tokens on every form · login required for cart/orders · server-side prices (never trusted from browser) · Razorpay signature verification.

## 7. Test checklist
1. Register a user → auto login, name appears in navbar.
2. Logout → login again; wrong password shows an error.
3. Home shows banners, categories, featured products.
4. Search "watch"; filter by price; sort; open a category.
5. Open a product → add to cart; change quantity; remove; check total.
6. Wishlist: click ♥ on a product → appears on /wishlist/; click again → removed.
7. Checkout with invalid phone/pincode → validation errors.
8. COD order → success page, stock reduced, cart emptied, order in My Orders.
9. Online order → payment page → pay → status Paid.
10. Admin: add/edit/delete product; change order status in /admin/store/order/ → customer tracking updates.
11. Cancel a "Placed" order → status Cancelled, stock restored.
12. Resize the browser/phone width → responsive menu and grid.

## 8. Next steps
Product reviews, coupons, email notifications, PostgreSQL + deployment (Render/Railway) with `DJANGO_DEBUG=0`, AI recommendations.
