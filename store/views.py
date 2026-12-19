from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import F, Q, Sum
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import CheckoutForm, ProfileForm, RegisterForm, UserForm
from .models import Banner, CartItem, Category, Order, OrderItem, Product, Profile, WishlistItem


# ---------- helpers ----------
def _go_back(request, default="home"):
    nxt = request.POST.get("next") or request.META.get("HTTP_REFERER")
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return redirect(nxt)
    return redirect(default)


def _dec(value):
    try:
        return Decimal(value)
    except Exception:
        return None


def _int(value, default=1):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def finalize_order(order):
    """Deduct stock and clear the cart once an order is confirmed (COD placed / payment done)."""
    if order.finalized:
        return
    with transaction.atomic():
        for item in order.items.all():
            if item.product_id:
                Product.objects.filter(pk=item.product_id, stock__gte=item.quantity).update(
                    stock=F("stock") - item.quantity
                )
        CartItem.objects.filter(user=order.user).delete()
        order.finalized = True
        order.save(update_fields=["finalized"])


# ---------- catalogue ----------
def home(request):
    return render(request, "store/home.html", {
        "banners": Banner.objects.filter(is_active=True),
        "categories": Category.objects.all(),
        "featured": Product.objects.filter(is_featured=True)[:8],
        "latest": Product.objects.all()[:8],
    })


def product_list(request, slug=None):
    products = Product.objects.select_related("category")
    category = None
    if slug:
        category = get_object_or_404(Category, slug=slug)
        products = products.filter(category=category)

    q = request.GET.get("q", "").strip()
    if q:
        products = products.filter(
            Q(name__icontains=q) | Q(description__icontains=q) | Q(category__name__icontains=q)
        )
    min_price, max_price = _dec(request.GET.get("min", "")), _dec(request.GET.get("max", ""))
    if min_price is not None:
        products = products.filter(price__gte=min_price)
    if max_price is not None:
        products = products.filter(price__lte=max_price)

    sort = request.GET.get("sort", "new")
    products = products.order_by({"low": "price", "high": "-price", "name": "name"}.get(sort, "-created"))

    page = Paginator(products, 12).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    return render(request, "store/product_list.html", {
        "page": page, "category": category, "q": q, "sort": sort,
        "min": request.GET.get("min", ""), "max": request.GET.get("max", ""),
        "qs": params.urlencode(),
    })


def product_detail(request, slug):
    product = get_object_or_404(Product.objects.select_related("category"), slug=slug)
    related = Product.objects.filter(category=product.category).exclude(pk=product.pk)[:4]
    return render(request, "store/product_detail.html", {"product": product, "related": related})


# ---------- accounts ----------
def register(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        Profile.objects.get_or_create(user=user)
        login(request, user)
        messages.success(request, f"Welcome to BuySphere, {user.first_name}!")
        return redirect("home")
    return render(request, "store/register.html", {"form": form})


@login_required
def profile(request):
    prof, _ = Profile.objects.get_or_create(user=request.user)
    user_form = UserForm(request.POST or None, instance=request.user)
    profile_form = ProfileForm(request.POST or None, instance=prof)
    if request.method == "POST" and user_form.is_valid() and profile_form.is_valid():
        user_form.save()
        profile_form.save()
        messages.success(request, "Profile updated.")
        return redirect("profile")
    return render(request, "store/profile.html", {"user_form": user_form, "profile_form": profile_form})


# ---------- cart ----------
@login_required
def cart_view(request):
    items = CartItem.objects.filter(user=request.user).select_related("product")
    total = sum((i.subtotal for i in items), Decimal("0"))
    return render(request, "store/cart.html", {"items": items, "total": total})


@login_required
@require_POST
def cart_add(request):
    product = get_object_or_404(Product, pk=_int(request.POST.get("product_id"), 0))
    qty = max(1, _int(request.POST.get("quantity"), 1))
    if product.stock < 1:
        messages.error(request, "Sorry, this product is out of stock.")
        return _go_back(request)
    item, created = CartItem.objects.get_or_create(user=request.user, product=product, defaults={"quantity": 0})
    item.quantity = min(item.quantity + qty, product.stock)
    item.save()
    messages.success(request, f"“{product.name}” added to your cart.")
    return _go_back(request)


@login_required
@require_POST
def cart_update(request):
    item = get_object_or_404(CartItem, pk=_int(request.POST.get("item_id"), 0), user=request.user)
    qty = _int(request.POST.get("quantity"), 1)
    if qty <= 0:
        item.delete()
    else:
        item.quantity = min(qty, item.product.stock)
        item.save()
    return redirect("cart")


@login_required
@require_POST
def cart_remove(request):
    CartItem.objects.filter(pk=_int(request.POST.get("item_id"), 0), user=request.user).delete()
    messages.info(request, "Item removed from cart.")
    return redirect("cart")


# ---------- wishlist ----------
@login_required
def wishlist_view(request):
    items = WishlistItem.objects.filter(user=request.user).select_related("product")
    return render(request, "store/wishlist.html", {"items": items})


@login_required
@require_POST
def wishlist_toggle(request):
    product = get_object_or_404(Product, pk=_int(request.POST.get("product_id"), 0))
    obj, created = WishlistItem.objects.get_or_create(user=request.user, product=product)
    if created:
        messages.success(request, "Added to wishlist.")
    else:
        obj.delete()
        messages.info(request, "Removed from wishlist.")
    return _go_back(request, "wishlist")


# ---------- checkout & payment ----------
@login_required
def checkout(request):
    items = list(CartItem.objects.filter(user=request.user).select_related("product"))
    if not items:
        messages.info(request, "Your cart is empty.")
        return redirect("products")
    total = sum((i.subtotal for i in items), Decimal("0"))

    prof, _ = Profile.objects.get_or_create(user=request.user)
    initial = {
        "full_name": request.user.get_full_name(), "phone": prof.phone,
        "address": prof.address, "city": prof.city, "pincode": prof.pincode,
    }
    form = CheckoutForm(request.POST or None, initial=initial)

    if request.method == "POST" and form.is_valid():
        for i in items:
            if i.quantity > i.product.stock:
                messages.error(request, f"Only {i.product.stock} left of “{i.product.name}”. Please update your cart.")
                return redirect("cart")
        with transaction.atomic():
            order = form.save(commit=False)
            order.user = request.user
            order.total = total
            order.save()
            OrderItem.objects.bulk_create([
                OrderItem(order=order, product=i.product, name=i.product.name,
                          price=i.product.price, quantity=i.quantity) for i in items
            ])
        if order.payment_method == "COD":
            finalize_order(order)
            return redirect("order_success", order_id=order.pk)
        return redirect("payment", order_id=order.pk)

    return render(request, "store/checkout.html", {"form": form, "items": items, "total": total})


@login_required
def payment(request, order_id):
    order = get_object_or_404(Order, pk=order_id, user=request.user)
    if order.payment_status == "Paid" or order.payment_method != "ONLINE":
        return redirect("order_detail", order_id=order.pk)

    key_id, key_secret = settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET
    ctx = {"order": order, "gateway_configured": bool(key_id and key_secret)}
    if ctx["gateway_configured"]:
        import razorpay
        client = razorpay.Client(auth=(key_id, key_secret))
        amount = int(order.total * 100)  # paise
        if not order.razorpay_order_id:
            rp = client.order.create({"amount": amount, "currency": "INR", "receipt": f"BS{order.pk}"})
            order.razorpay_order_id = rp["id"]
            order.save(update_fields=["razorpay_order_id"])
        ctx.update({"key_id": key_id, "amount": amount})
    return render(request, "store/payment.html", ctx)


@login_required
@require_POST
def payment_verify(request, order_id):
    order = get_object_or_404(Order, pk=order_id, user=request.user)
    if order.payment_status == "Paid":
        return redirect("order_success", order_id=order.pk)

    key_id, key_secret = settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET
    if key_id and key_secret:
        import razorpay
        client = razorpay.Client(auth=(key_id, key_secret))
        rp_order = request.POST.get("razorpay_order_id", "")
        rp_payment = request.POST.get("razorpay_payment_id", "")
        try:
            if rp_order != order.razorpay_order_id:
                raise ValueError("Order id mismatch")
            client.utility.verify_payment_signature({
                "razorpay_order_id": rp_order,
                "razorpay_payment_id": rp_payment,
                "razorpay_signature": request.POST.get("razorpay_signature", ""),
            })
        except Exception:
            order.payment_status = "Failed"
            order.save(update_fields=["payment_status"])
            messages.error(request, "Payment verification failed. Please try again.")
            return redirect("payment", order_id=order.pk)
        order.razorpay_payment_id = rp_payment
    else:
        # Demo gateway (no Razorpay keys configured) - for local testing only
        if not request.POST.get("demo"):
            return HttpResponseBadRequest("Invalid request")
        order.razorpay_payment_id = f"demo_pay_{order.pk}"

    order.payment_status = "Paid"
    order.save()
    finalize_order(order)
    return redirect("order_success", order_id=order.pk)


# ---------- orders ----------
@login_required
def order_success(request, order_id):
    order = get_object_or_404(Order, pk=order_id, user=request.user)
    return render(request, "store/order_success.html", {"order": order})


@login_required
def order_list(request):
    orders = Order.objects.filter(user=request.user).prefetch_related("items")
    return render(request, "store/orders.html", {"orders": orders})


@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order.objects.prefetch_related("items"), pk=order_id, user=request.user)
    return render(request, "store/order_detail.html", {"order": order})


@login_required
@require_POST
def order_cancel(request, order_id):
    order = get_object_or_404(Order, pk=order_id, user=request.user)
    if order.status in ("Placed", "Confirmed"):
        if order.finalized:
            for item in order.items.all():
                if item.product_id:
                    Product.objects.filter(pk=item.product_id).update(stock=F("stock") + item.quantity)
        order.status = "Cancelled"
        order.save(update_fields=["status"])
        messages.info(request, f"Order #{order.pk} cancelled.")
    else:
        messages.error(request, "This order can no longer be cancelled.")
    return redirect("order_detail", order_id=order.pk)


# ---------- admin dashboard ----------
@staff_member_required
def dashboard(request):
    revenue = Order.objects.filter(Q(payment_status="Paid") | Q(status="Delivered")).exclude(
        status="Cancelled").aggregate(t=Sum("total"))["t"] or 0
    status_counts = {s: Order.objects.filter(status=s).count() for s, _ in Order.STATUS_CHOICES}
    return render(request, "store/dashboard.html", {
        "products": Product.objects.count(),
        "customers": User.objects.filter(is_staff=False).count(),
        "orders": Order.objects.count(),
        "revenue": revenue,
        "status_counts": status_counts,
        "low_stock": Product.objects.filter(stock__lte=5).order_by("stock")[:8],
        "recent": Order.objects.select_related("user")[:8],
    })
