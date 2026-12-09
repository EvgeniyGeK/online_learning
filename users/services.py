import stripe
from django.conf import settings

stripe.api_key = settings.STRIPE_API_KEY


def create_stripe_product(name: str) -> str:
    """Создаёт продукт в Stripe и возвращает его ID."""
    product = stripe.Product.create(name=name)
    return product.id


def create_stripe_price(amount, product_id: str) -> str:
    """Создаёт цену в Stripe (в копейках, умножая на 100) и возвращает ID цены."""
    price = stripe.Price.create(
        currency='rub',
        unit_amount=int(amount * 100),
        product=product_id,
    )
    return price.id


def create_stripe_session(price_id: str) -> tuple[str, str]:
    """Создаёт платёжную сессию в Stripe и возвращает (session_id, payment_url)."""
    session = stripe.checkout.Session.create(
        success_url='http://127.0.0',
        line_items=[{'price': price_id, 'quantity': 1}],
        mode='payment',
    )
    return session.id, session.url


def retrieve_stripe_session(session_id: str) -> dict:
    """Получает актуальные данные о сессии оплаты из Stripe по её ID."""
    session = stripe.checkout.Session.retrieve(session_id)
    return {
        'id': session.id,
        'status': session.status,
        'payment_status': session.payment_status,
    }
