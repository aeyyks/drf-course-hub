import stripe
from django.conf import settings

stripe.api_key = settings.STRIPE_SECRET_KEY


def create_stripe_product(course):
    """Создает продукт в Stripe на основе курса."""
    product = stripe.Product.create(
        name=course.title,
    )
    return product.id


def create_stripe_price(amount, product_id):
    """Создает цену в Stripe (сумма передается в копейках/центах)."""
    price = stripe.Price.create(
        currency='usd',
        unit_amount=int(round(amount * 100)),
        product=product_id,
    )
    return price.id


def create_stripe_session(price_id):
    """Создает сессию оплаты в Stripe и возвращает ID сессии и ссылку на оплату."""
    session = stripe.checkout.Session.create(
        success_url='http://127.0.0.1:8000/api/redoc/',
        line_items=[{'price': price_id, 'quantity': 1}],
        mode='payment',
    )
    return session.id, session.url
