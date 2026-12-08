from rest_framework import serializers
from materials.serializers import CourseSerializer, LessonSerializer
from users.models import User, Payment


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = '__all__'
        read_only_fields = ('user', 'payment_date', 'session_id', 'payment_link', 'payment_status')


class PaymentDetailSerializer(serializers.ModelSerializer):
    paid_course = CourseSerializer(read_only=True)
    paid_lesson = LessonSerializer(read_only=True)

    class Meta:
        model = Payment
        fields = '__all__'
        read_only_fields = ('user', 'payment_date', 'session_id', 'payment_link', 'payment_status')


class UserRegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ('id', 'email', 'password', 'first_name', 'last_name', 'phone', 'city', 'avatar')

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class UserSerializer(serializers.ModelSerializer):
    payments = PaymentDetailSerializer(many=True, read_only=True)

    class Meta:
        model = User
        fields = ('id', 'email', 'phone', 'city', 'avatar', 'first_name', 'last_name', 'payments')


class UserPublicSerializer(serializers.ModelSerializer):
    """Сериализатор для просмотра чужого профиля (без фамилии, пароля и истории платежей)."""

    class Meta:
        model = User
        fields = ('id', 'email', 'phone', 'city', 'avatar', 'first_name')
