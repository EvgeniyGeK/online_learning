from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.filters import OrderingFilter
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from users.models import User, Payment
from users.permissions import IsCurrentUser
from users.serializers import (
    UserRegisterSerializer,
    UserSerializer,
    UserPublicSerializer,
    PaymentSerializer,
)
from users.services import create_stripe_product, create_stripe_price, create_stripe_session, retrieve_stripe_session


class UserCreateAPIView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserRegisterSerializer
    permission_classes = [AllowAny]


class UserListAPIView(generics.ListAPIView):
    queryset = User.objects.all()
    serializer_class = UserPublicSerializer
    permission_classes = [IsAuthenticated]


class UserRetrieveAPIView(generics.RetrieveAPIView):
    queryset = User.objects.all()
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):

        if self.request.user.pk == self.kwargs.get('pk'):
            return UserSerializer
        return UserPublicSerializer


class UserUpdateAPIView(generics.UpdateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsCurrentUser]


class UserDestroyAPIView(generics.DestroyAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsCurrentUser]


class PaymentListAPIView(generics.ListAPIView):
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ('paid_course', 'paid_lesson', 'payment_method')
    ordering_fields = ('payment_date',)


class PaymentCreateAPIView(generics.CreateAPIView):
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        payment = serializer.save(user=self.request.user)
        if payment.payment_method == Payment.PAYMENT_TRANSFER:
            product_name = (
                payment.paid_course.title
                if payment.paid_course
                else (payment.paid_lesson.title if payment.paid_lesson else 'Оплата обучения')
            )
            product_id = create_stripe_product(product_name)
            price_id = create_stripe_price(payment.amount, product_id)
            session_id, payment_link = create_stripe_session(price_id)
            payment.session_id = session_id
            payment.payment_link = payment_link
            payment.save()


class PaymentStatusAPIView(APIView):
    """Дополнительное задание: проверка статуса платежа в Stripe по ID платежа в системе."""
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: PaymentSerializer})
    def get(self, request, pk, *args, **kwargs):
        payment = get_object_or_404(Payment, pk=pk, user=request.user)
        if not payment.session_id:
            return Response(
                {'detail': 'Для данного платежа не создана сессия Stripe.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        session_data = retrieve_stripe_session(payment.session_id)
        payment.payment_status = session_data.get('payment_status', payment.payment_status)
        payment.save()
        return Response({
            'payment_id': payment.pk,
            'session_id': payment.session_id,
            'session_status': session_data.get('status'),
            'payment_status': payment.payment_status,
        })
