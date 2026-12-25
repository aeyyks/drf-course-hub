import stripe
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.filters import OrderingFilter
from rest_framework.permissions import AllowAny
from rest_framework.permissions import IsAuthenticated

from users.models import Payment
from users.models import User
from users.permissions import IsSelf
from users.serializers import PaymentSerializer
from users.serializers import UserSerializer, UserRegisterSerializer
from users.services import (
    create_stripe_price,
    create_stripe_product,
    create_stripe_session,
)


class PaymentListAPIView(generics.ListAPIView):
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ('paid_course', 'paid_lesson', 'payment_method')
    ordering_fields = ('payment_date',)


class UserCreateAPIView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserRegisterSerializer
    permission_classes = (AllowAny,)


class UserListAPIView(generics.ListAPIView):
    serializer_class = UserSerializer
    queryset = User.objects.all()


class UserRetrieveAPIView(generics.RetrieveAPIView):
    serializer_class = UserSerializer
    queryset = User.objects.all()


class UserUpdateAPIView(generics.UpdateAPIView):
    serializer_class = UserSerializer
    queryset = User.objects.all()
    permission_classes = (IsAuthenticated, IsSelf)


class UserDestroyAPIView(generics.DestroyAPIView):
    serializer_class = UserSerializer
    queryset = User.objects.all()
    permission_classes = (IsAuthenticated, IsSelf)


class PaymentCreateAPIView(generics.CreateAPIView):
    serializer_class = PaymentSerializer
    queryset = Payment.objects.all()
    permission_classes = (IsAuthenticated,)

    @extend_schema(
        summary='Создание платежа и получение ссылки Stripe',
        description='Создает продукт, цену и платежную сессию в Stripe,'
                    ' сохраняет платеж в БД и возвращает ссылку на оплату.',
        responses={
            201: PaymentSerializer,
            400: OpenApiResponse(description='Ошибка валидации данных или ошибка при обращении к API Stripe'),
        },
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)

    def perform_create(self, serializer):
        payment = serializer.save(user=self.request.user)
        product_item = payment.paid_course or payment.paid_lesson

        if not product_item:
            raise ValidationError({'detail': 'Необходимо указать оплачиваемый курс или урок.'})

        try:
            product_id = create_stripe_product(product_item)
            price_id = create_stripe_price(payment.amount, product_id)
            session_id, payment_url = create_stripe_session(price_id)
        except stripe.error.StripeError as e:
            # Если Stripe вернул ошибку, удаляем незавершенный платеж из БД и возвращаем 400
            payment.delete()
            raise ValidationError({'stripe_error': str(e.user_message or e)})

        payment.session_id = session_id
        payment.payment_url = payment_url
        payment.save()
