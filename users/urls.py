from django.urls import path
from users.apps import UsersConfig
from users.views import UserRetrieveAPIView, UserUpdateAPIView, PaymentListAPIView

app_name = UsersConfig.name


urlpatterns = [
    path('<int:pk>/', UserRetrieveAPIView.as_view(), name='user-detail'),
    path('update/<int:pk>/', UserUpdateAPIView.as_view(), name='user-update'),
    path('payments/', PaymentListAPIView.as_view(), name='payment-list'),
]
