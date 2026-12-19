from django.core.management.base import BaseCommand

from store.models import Banner, Category, Product


def img(label, bg="EEF2FF", fg="4F46E5"):
    return f"https://placehold.co/600x600/{bg}/{fg}?text={label.replace(' ', '+')}"


DATA = {
    "Watches": [
        ("Classic Analog Watch", 1499, 1999, "Stainless steel case, leather strap, water resistant up to 30m.", True),
        ("Smart Fitness Band", 2299, 2999, "Heart-rate tracking, sleep monitor, 7-day battery.", True),
        ("Minimal Black Watch", 1799, None, "Slim matte-black dial with a mesh strap.", False),
    ],
    "Bags": [
        ("Canvas Backpack", 1299, 1699, "Spacious backpack with padded laptop compartment.", True),
        ("Leather Sling Bag", 1599, None, "Compact crossbody sling in genuine leather.", False),
        ("Travel Duffel", 1999, 2499, "Water-resistant duffel with shoe compartment.", False),
    ],
    "Wallets": [
        ("Leather Bi-fold Wallet", 699, 999, "Genuine leather, 6 card slots, RFID safe.", True),
        ("Slim Card Holder", 399, None, "Ultra-slim cardholder that fits any pocket.", False),
    ],
    "Earphones": [
        ("Wireless Earbuds", 1999, 2999, "Bluetooth 5.3, 20-hour battery with case.", True),
        ("Neckband Headset", 1199, 1499, "Magnetic neckband, deep bass, 30-hour playback.", False),
    ],
    "Sunglasses": [
        ("Aviator Sunglasses", 899, 1299, "UV400 protection, metal frame.", True),
        ("Wayfarer Sunglasses", 799, None, "Classic wayfarer look, polarized lenses.", False),
    ],
    "Jewellery": [
        ("Silver Bracelet", 1099, 1499, "925-style silver-plated adjustable bracelet.", False),
        ("Pendant Necklace", 1299, None, "Elegant pendant on a fine chain.", True),
    ],
}

BANNERS = [
    ("Mega Accessories Sale", "Up to 40% off on watches, bags & more", "#4f46e5", "/products/"),
    ("New Arrivals", "Fresh styles added every week", "#0f766e", "/products/?sort=new"),
    ("Free Delivery", "Cash on Delivery available across India", "#be185d", "/products/"),
]


class Command(BaseCommand):
    help = "Load sample categories, products and banners."

    def handle(self, *args, **options):
        for cat_name, products in DATA.items():
            cat, _ = Category.objects.get_or_create(name=cat_name)
            for name, price, old, desc, featured in products:
                Product.objects.get_or_create(
                    name=name,
                    defaults=dict(category=cat, price=price, old_price=old, description=desc,
                                  image_url=img(name), stock=25, is_featured=featured),
                )
        if not Banner.objects.exists():
            for title, sub, color, link in BANNERS:
                Banner.objects.create(title=title, subtitle=sub, color=color, link=link)
        self.stdout.write(self.style.SUCCESS("Sample data loaded."))
