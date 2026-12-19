from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User

from .models import Banner, CartItem, Category, Order, OrderItem, Product, Profile, WishlistItem


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "stock", "is_featured", "created")
    list_editable = ("price", "stock", "is_featured")
    list_filter = ("category", "is_featured")
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ("title", "subtitle", "is_active")
    list_editable = ("is_active",)


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "name", "price", "quantity")
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "full_name", "total", "payment_method", "payment_status", "status", "created")
    list_editable = ("status", "payment_status")
    list_filter = ("status", "payment_method", "payment_status")
    search_fields = ("id", "full_name", "user__username", "phone")
    inlines = [OrderItemInline]
    actions = ["mark_confirmed", "mark_shipped", "mark_out_for_delivery", "mark_delivered"]

    def _set(self, request, queryset, status):
        updated = queryset.update(status=status)
        self.message_user(request, f"{updated} order(s) marked as {status}.")

    @admin.action(description="Mark selected as Confirmed")
    def mark_confirmed(self, request, queryset):
        self._set(request, queryset, "Confirmed")

    @admin.action(description="Mark selected as Shipped")
    def mark_shipped(self, request, queryset):
        self._set(request, queryset, "Shipped")

    @admin.action(description="Mark selected as Out for Delivery")
    def mark_out_for_delivery(self, request, queryset):
        self._set(request, queryset, "Out for Delivery")

    @admin.action(description="Mark selected as Delivered")
    def mark_delivered(self, request, queryset):
        self._set(request, queryset, "Delivered")


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False


class CustomUserAdmin(UserAdmin):
    inlines = [ProfileInline]
    list_display = ("username", "first_name", "email", "is_staff", "is_active", "date_joined")


admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)
admin.site.register(WishlistItem)
admin.site.register(CartItem)
