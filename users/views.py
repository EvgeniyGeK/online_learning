from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from users.models import User
from users.permissions import IsCurrentUser
from users.serializers import UserSerializer


class UserUpdateAPIView(generics.UpdateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsCurrentUser]

