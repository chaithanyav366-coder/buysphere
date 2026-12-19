from django.db.models import Sum

from .models import CartItem, Category, WishlistItem


def shop(request):
    ctx = {"nav_categories": Category.objects.all(), "cart_count": 0, "wishlist_ids": set(), "wishlist_count": 0}
    if request.user.is_authenticated:
        ctx["cart_count"] = CartItem.objects.filter(user=request.user).aggregate(n=Sum("quantity"))["n"] or 0
        ids = set(WishlistItem.objects.filter(user=request.user).values_list("product_id", flat=True))
        ctx["wishlist_ids"] = ids
        ctx["wishlist_count"] = len(ids)
    return ctx
