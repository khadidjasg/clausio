from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.views import TokenObtainPairView

from .serializers import RegisterSerializer, UserSerializer
from .social_auth import GithubAuthSerializer, GoogleAuthSerializer, _tokens_for


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class EmailTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Le frontend envoie {email, password} : pas de champ username visible
    côté client, donc le login s'authentifie sur l'email plutôt que sur le
    username technique généré automatiquement à l'inscription."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # On remplace le champ username généré par défaut (basé sur
        # User.USERNAME_FIELD) par un champ "email" explicite.
        self.fields.pop(self.username_field, None)
        from rest_framework import serializers as drf_serializers

        self.fields["email"] = drf_serializers.EmailField()

    def validate(self, attrs):
        from django.contrib.auth import authenticate, get_user_model
        from rest_framework_simplejwt.exceptions import AuthenticationFailed

        User = get_user_model()
        email = attrs.get("email", "")
        password = attrs.get("password", "")

        try:
            candidate = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            candidate = None

        user = (
            authenticate(username=candidate.username, password=password)
            if candidate is not None
            else None
        )
        if user is None:
            raise AuthenticationFailed("Email ou mot de passe incorrect.", "no_active_account")

        refresh = self.get_token(user)
        return {"refresh": str(refresh), "access": str(refresh.access_token)}


class EmailTokenObtainPairView(TokenObtainPairView):
    serializer_class = EmailTokenObtainPairSerializer


class GoogleAuthView(generics.GenericAPIView):
    """POST {id_token} -> verifie aupres de Google, connecte ou cree le compte."""

    serializer_class = GoogleAuthSerializer
    permission_classes = [permissions.AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user, created = serializer.save()
        return Response(
            {**_tokens_for(user), "user": UserSerializer(user).data, "created": created},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class GithubAuthView(generics.GenericAPIView):
    """POST {code} -> echange aupres de GitHub, connecte ou cree le compte."""

    serializer_class = GithubAuthSerializer
    permission_classes = [permissions.AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user, created = serializer.save()
        return Response(
            {**_tokens_for(user), "user": UserSerializer(user).data, "created": created},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )
