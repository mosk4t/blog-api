«»»Serializers for registration, login and the user’s own profile.»»»

from django.contrib.auth import password_validation
from rest_framework import serializers

from apps.auths.constants import EMAIL_TAKEN_MESSAGE, INVALID_CREDENTIALS_MESSAGE
from apps.auths.models import User

class RegisterSerializer(serializers.ModelSerializer):
    «»»Creates a user. The password goes in, but never comes out.»»»

    class Meta:
        model = User
        fields = [«id», «email», «first_name», «last_name», «password»]
        extra_kwargs = {«password»: {«write_only»: True}}

    def validate_email(self, email: str) -> str:
        email = email.lower()
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError(EMAIL_TAKEN_MESSAGE)
        return email

    def validate_password(self, password: str) -> str:
        user = User(
            email=self.initial_data.get(«email», «»),
            first_name=self.initial_data.get(«first_name», «»),
            last_name=self.initial_data.get(«last_name», «»),
        )
        password_validation.validate_password(password, user=user)
        return password

    def create(self, validated_data: dict) -> User:
        return User.objects.create_user(**validated_data)

class LoginSerializer(serializers.Serializer):
    «»»Checks email and password. Every failure gives the same message.»»»

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs: dict) -> dict:
        user = User.objects.filter(email=attrs[«email»].lower()).first()
        if (
            user is None
            or not user.is_active
            or not user.check_password(attrs[«password»])
        ):
            raise serializers.ValidationError(INVALID_CREDENTIALS_MESSAGE)
        attrs[«user»] = user
        return attrs

class UserSerializer(serializers.ModelSerializer):
    «»»The user’s profile. Only first_name and last_name can change.»»»

    class Meta:
        model = User
        fields = [«id», «email», «first_name», «last_name»]
        read_only_fields = [«id», «email»]