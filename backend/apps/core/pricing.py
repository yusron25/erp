"""Resolusi harga jual bertingkat (per level pelanggan) + harga khusus pelanggan.

Urutan prioritas:
  1. CustomerProductPrice (harga khusus pelanggan-produk), bila ada.
  2. ProductPrice pada level pelanggan (partner.price_level), bila ada.
  3. product.sale_price (fallback harga default produk).
"""
from decimal import Decimal

ZERO = Decimal("0")


def resolve_price(partner, product):
    """Kembalikan harga jual (Decimal) untuk kombinasi partner+produk."""
    if product is None:
        return ZERO
    if partner is not None:
        special = product.customer_prices.filter(partner=partner).first()
        if special is not None:
            return special.price
        level = getattr(partner, "price_level", None) or 1
    else:
        level = 1
    tier = product.price_levels.filter(level=level).first()
    if tier is not None:
        return tier.price
    return product.sale_price or ZERO


def price_book(company):
    """Snapshot ringkas untuk frontend: {product_id: {level: price}} + default."""
    from .models import ProductPrice

    book = {}
    for pp in ProductPrice.objects.filter(company=company).values("product_id", "level", "price"):
        book.setdefault(pp["product_id"], {})[pp["level"]] = str(pp["price"])
    return book
