"""Registration, login, token refresh and the user’s own profile."""

from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.status import HTTP_200_OK, HTTP_201_CREATED
from rest_framework.viewsets import ViewSet
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from apps.auths.constants import ACCESS_TOKEN_HEADER, REFRESH_TOKEN_HEADER
from apps.auths.serializers import (
    LoginSerializer,
    RegisterSerializer,
    UserSerializer,
)
from apps.common.mixins import ValidationMixin

class UserViewSet(ValidationMixin, ViewSet):
    """register and login are open to everyone, me needs a token."""

    @action(
        detail=False,
        methods=["post"],
        permission_classes=[AllowAny],
        authentication_classes=[],
    )
    def register(self, request: Request) -> Response:
        serializer = self.get_valid_serializer(RegisterSerializer, request.data)
        serializer.save()
        return Response(serializer.data, status=HTTP_201_CREATED)

    @action(
        detail=False,
        methods=["post"],
        permission_classes=[AllowAny],
        authentication_classes=[],
    )
    def login(self, request: Request) -> Response:
        serializer = self.get_valid_serializer(LoginSerializer, request.data)
        user = serializer.validated_data["user"]
        refresh = RefreshToken.for_user(user)
        headers = {
            ACCESS_TOKEN_HEADER: str(refresh.access_token),
            REFRESH_TOKEN_HEADER: str(refresh),
        }
        return Response(
            UserSerializer(user).data, status=HTTP_200_OK, headers=headers
        )

    @action(detail=False, methods=["get", "patch"])
    def me(self, request: Request) -> Response:
        if request.method == "GET":
            return Response(UserSerializer(request.user).data, status=HTTP_200_OK)
        serializer = self.get_valid_serializer(
            UserSerializer, request.data, instance=request.user, partial=True
        )
        serializer.save()
        return Response(serializer.data, status=HTTP_200_OK)

class TokenRefreshHeaderView(TokenRefreshView):
    """Like TokenRefreshView, but the new access token goes into a header."""

    def post(self, request: Request, *args, **kwargs) -> Response:
        response = super().post(request, *args, **kwargs)
        response[ACCESS_TOKEN_HEADER] = response.data.pop("access")
        return response