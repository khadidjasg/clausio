from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.views import TokenObtainPairView

from .serializers import RegisterSerializer, UserSerializer
from .social_auth import GithubAuthSerializer, GoogleAuthSerializer, _tokens_for
from .throttling import AuthRateThrottle


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthRateThrottle]

    def perform_create(self, serializer):
        from .email_verification import send_verification_email

        user = serializer.save()
        send_verification_email(user)


class VerifyEmailView(generics.GenericAPIView):
    """POST {email, code} -> confirme l'email avec le code recu (valable 5 min)."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthRateThrottle]

    def post(self, request, *args, **kwargs):
        from .email_verification import verify_code

        email = request.data.get("email", "")
        code = request.data.get("code", "")
        user = verify_code(email, code)
        if user is None:
            return Response(
                {"detail": "Code invalide ou expire."}, status=status.HTTP_400_BAD_REQUEST
            )
        return Response({"detail": "Email verifie avec succes.", "email": user.email})


class ResendVerificationEmailView(generics.GenericAPIView):
    """POST {email} -> renvoie un nouveau code si un compte local non verifie existe.
    Reponse volontairement identique dans tous les cas (compte inexistant,
    deja verifie, ou code envoye) pour ne jamais reveler si un email est
    enregistre chez nous (anti enumeration de comptes)."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthRateThrottle]

    GENERIC_MESSAGE = {
        "detail": "Si un compte non verifie existe pour cet email, un code vient d'etre envoye."
    }

    def post(self, request, *args, **kwargs):
        from django.contrib.auth import get_user_model

        from .email_verification import send_verification_email

        User = get_user_model()
        email = request.data.get("email", "")
        try:
            user = User.objects.get(email__iexact=email, auth_provider=User.AuthProvider.LOCAL)
            if not user.email_verified:
                send_verification_email(user)
        except User.DoesNotExist:
            pass

        return Response(self.GENERIC_MESSAGE, status=status.HTTP_200_OK)


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class ForgotPasswordView(generics.GenericAPIView):
    """POST {email} -> envoie un code de reinitialisation si un compte local
    existe. Meme reponse generique dans tous les cas (anti enumeration)."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthRateThrottle]

    GENERIC_MESSAGE = {
        "detail": (
            "Si un compte existe pour cet email, un code de reinitialisation "
            "vient d'etre envoye."
        )
    }

    def post(self, request, *args, **kwargs):
        from django.contrib.auth import get_user_model

        from .email_verification import send_password_reset_email

        User = get_user_model()
        email = request.data.get("email", "")
        try:
            user = User.objects.get(email__iexact=email, auth_provider=User.AuthProvider.LOCAL)
            send_password_reset_email(user)
        except User.DoesNotExist:
            pass

        return Response(self.GENERIC_MESSAGE, status=status.HTTP_200_OK)


class ResetPasswordView(generics.GenericAPIView):
    """POST {email, code, newPassword, confirmNewPassword} -> change le mot
    de passe si le code est valide (5 min, comme la verification d'email)."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthRateThrottle]

    def post(self, request, *args, **kwargs):
        from django.contrib.auth.password_validation import validate_password
        from django.core.exceptions import ValidationError as DjangoValidationError

        from .email_verification import reset_password

        email = request.data.get("email", "")
        code = request.data.get("code", "")
        new_password = request.data.get("newPassword", "")
        confirm_password = request.data.get("confirmNewPassword", "")

        if new_password != confirm_password:
            return Response(
                {"confirmNewPassword": "Les deux mots de passe ne correspondent pas."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            validate_password(new_password)
        except DjangoValidationError as exc:
            return Response({"newPassword": exc.messages}, status=status.HTTP_400_BAD_REQUEST)

        user = reset_password(email, code, new_password)
        if user is None:
            return Response(
                {"detail": "Code invalide ou expire."}, status=status.HTTP_400_BAD_REQUEST
            )
        return Response({"detail": "Mot de passe reinitialise avec succes."})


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
        from datetime import timedelta

        from django.contrib.auth import authenticate, get_user_model
        from rest_framework.exceptions import PermissionDenied
        from rest_framework_simplejwt.exceptions import AuthenticationFailed

        User = get_user_model()
        email = attrs.get("email", "")
        password = attrs.get("password", "")
        remember_me = bool(self.initial_data.get("rememberMe", False))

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

        if user.auth_provider == User.AuthProvider.LOCAL and not user.email_verified:
            raise PermissionDenied(
                {
                    "detail": "Confirme ton adresse email avant de te connecter.",
                    "code": "email_not_verified",
                }
            )

        refresh = self.get_token(user)
        # "Se souvenir de moi" coche -> session longue (30j) ; sinon courte (1j).
        # Sans ce choix explicite, tout le monde aurait la meme duree par defaut,
        # ce qui rend la case a cocher inutile cote frontend.
        refresh.set_exp(lifetime=timedelta(days=30) if remember_me else timedelta(days=1))
        return {"refresh": str(refresh), "access": str(refresh.access_token)}


class EmailTokenObtainPairView(TokenObtainPairView):
    serializer_class = EmailTokenObtainPairSerializer
    throttle_classes = [AuthRateThrottle]


class GoogleAuthView(generics.GenericAPIView):
    """POST {id_token} -> verifie aupres de Google, connecte ou cree le compte."""

    serializer_class = GoogleAuthSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthRateThrottle]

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
    throttle_classes = [AuthRateThrottle]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user, created = serializer.save()
        return Response(
            {**_tokens_for(user), "user": UserSerializer(user).data, "created": created},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )
