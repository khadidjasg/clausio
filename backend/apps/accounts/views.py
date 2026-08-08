from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
    inline_serializer,
)
from rest_framework import generics, permissions, serializers, status
from rest_framework.response import Response
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.views import TokenObtainPairView

from .email_verification import confirm_email_change, send_email_change_verification
from .serializers import (
    ChangePasswordSerializer,
    ConfirmEmailChangeSerializer,
    DeleteAccountSerializer,
    RegisterSerializer,
    RequestEmailChangeSerializer,
    UserSerializer,
)
from .social_auth import GithubAuthSerializer, GoogleAuthSerializer, _tokens_for
from .throttling import AuthRateThrottle

DetailResponseSerializer = inline_serializer("DetailResponse", {"detail": serializers.CharField()})


@extend_schema(
    tags=["Authentication"],
    summary="Register a new account",
    description=(
        "Creates a local account and sends a 6-digit verification code to the "
        "provided email address. The account cannot log in until the email is "
        "verified via `POST /auth/verify-email/`."
    ),
    responses={
        201: UserSerializer,
        400: OpenApiResponse(
            description="Validation error (e.g. email already used, weak password)."
        ),
    },
)
class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthRateThrottle]

    def perform_create(self, serializer):
        from .email_verification import send_verification_email

        user = serializer.save()
        send_verification_email(user)


@extend_schema(
    tags=["Authentication"],
    summary="Verify an email address",
    description=(
        "Confirms a local account's email using the 6-digit code sent at "
        "registration. The code expires after 5 minutes."
    ),
    request=inline_serializer(
        "VerifyEmailRequest",
        {"email": serializers.EmailField(), "code": serializers.CharField(max_length=6)},
    ),
    responses={
        200: inline_serializer(
            "VerifyEmailResponse",
            {"detail": serializers.CharField(), "email": serializers.EmailField()},
        ),
        400: OpenApiResponse(
            response=DetailResponseSerializer, description="Invalid or expired code."
        ),
    },
    examples=[
        OpenApiExample(
            "Valid request",
            value={"email": "jane@example.com", "code": "482913"},
            request_only=True,
        )
    ],
)
class VerifyEmailView(generics.GenericAPIView):
    """POST {email, code} -> verifies the email (code valid 5 min)."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthRateThrottle]

    def post(self, request, *args, **kwargs):
        from .email_verification import verify_code

        email = request.data.get("email", "")
        code = request.data.get("code", "")
        user = verify_code(email, code)
        if user is None:
            return Response(
                {"detail": "Invalid or expired code."}, status=status.HTTP_400_BAD_REQUEST
            )
        return Response({"detail": "Email verified successfully.", "email": user.email})


@extend_schema(
    tags=["Authentication"],
    summary="Resend the email verification code",
    description=(
        "Resends a verification code if an unverified local account exists for "
        "this email. Always returns the same generic message, whether or not "
        "the account exists, to prevent account enumeration."
    ),
    request=inline_serializer("ResendVerificationRequest", {"email": serializers.EmailField()}),
    responses={200: DetailResponseSerializer},
)
class ResendVerificationEmailView(generics.GenericAPIView):
    """POST {email} -> resends a code if an unverified local account exists.
    Identical response in all cases to prevent account enumeration."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthRateThrottle]

    GENERIC_MESSAGE = {
        "detail": "If an unverified account exists for this email, a code has just been sent."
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


@extend_schema_view(
    get=extend_schema(
        tags=["Authentication"],
        summary="Get the current user's profile",
    ),
    put=extend_schema(
        tags=["Authentication"],
        summary="Replace the current user's profile",
        description="`email` cannot be changed here — use the dedicated email-change flow.",
    ),
    patch=extend_schema(
        tags=["Authentication"],
        summary="Partially update the current user's profile",
        description="`email` cannot be changed here — use the dedicated email-change flow.",
    ),
)
class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


@extend_schema(
    tags=["Authentication"],
    summary="Request an email address change",
    description=(
        "Sends a 6-digit code to the new address. `email` on the profile is "
        "only updated after confirmation via `POST /auth/confirm-email-change/`."
    ),
    responses={
        200: DetailResponseSerializer,
        400: OpenApiResponse(description="Validation error (e.g. email already used, unchanged)."),
    },
)
class RequestEmailChangeView(generics.GenericAPIView):
    """POST {newEmail} -> sends a 6-digit code to the new address.
    `email` is only updated after confirmation."""

    serializer_class = RequestEmailChangeSerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [AuthRateThrottle]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        new_email = serializer.validated_data["newEmail"]
        send_email_change_verification(request.user, new_email)
        return Response(
            {"detail": f"A verification code was sent to {new_email}."},
            status=status.HTTP_200_OK,
        )


@extend_schema(
    tags=["Authentication"],
    summary="Confirm a pending email address change",
    description=(
        "Applies the pending email change if the code is valid, and returns "
        "the updated profile."
    ),
    responses={
        200: UserSerializer,
        400: OpenApiResponse(
            response=DetailResponseSerializer, description="Invalid or expired code."
        ),
    },
)
class ConfirmEmailChangeView(generics.GenericAPIView):
    """POST {code} -> applies the pending email change."""

    serializer_class = ConfirmEmailChangeSerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [AuthRateThrottle]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        success = confirm_email_change(request.user, serializer.validated_data["code"])
        if not success:
            return Response(
                {"detail": "Invalid or expired code."}, status=status.HTTP_400_BAD_REQUEST
            )
        return Response(UserSerializer(request.user).data, status=status.HTTP_200_OK)


@extend_schema(
    tags=["Authentication"],
    summary="Request a password reset code",
    description=(
        "Sends a reset code if a local account exists for this email. Always "
        "returns the same generic message to prevent account enumeration."
    ),
    request=inline_serializer("ForgotPasswordRequest", {"email": serializers.EmailField()}),
    responses={200: DetailResponseSerializer},
)
class ForgotPasswordView(generics.GenericAPIView):
    """POST {email} -> sends a reset code if a local account exists.
    Generic response in all cases to prevent account enumeration."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [AuthRateThrottle]

    GENERIC_MESSAGE = {
        "detail": ("If an account exists for this email, a reset code has just been sent.")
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


@extend_schema(
    tags=["Authentication"],
    summary="Reset a forgotten password",
    description=(
        "Resets the password using the code sent by `POST /auth/forgot-password/` "
        "(valid 5 minutes)."
    ),
    request=inline_serializer(
        "ResetPasswordRequest",
        {
            "email": serializers.EmailField(),
            "code": serializers.CharField(max_length=6),
            "newPassword": serializers.CharField(write_only=True),
            "confirmNewPassword": serializers.CharField(write_only=True),
        },
    ),
    responses={
        200: DetailResponseSerializer,
        400: OpenApiResponse(
            description="Invalid/expired code, mismatched passwords, or weak password."
        ),
    },
)
class ResetPasswordView(generics.GenericAPIView):
    """POST {email, code, newPassword, confirmNewPassword} -> resets
    the password if the code is valid (5 min)."""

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
                {"confirmNewPassword": "The two passwords do not match."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            validate_password(new_password)
        except DjangoValidationError as exc:
            return Response({"newPassword": exc.messages}, status=status.HTTP_400_BAD_REQUEST)

        user = reset_password(email, code, new_password)
        if user is None:
            return Response(
                {"detail": "Invalid or expired code."}, status=status.HTTP_400_BAD_REQUEST
            )
        return Response({"detail": "Password reset successfully."})


@extend_schema(
    tags=["Authentication"],
    summary="Change the current password",
    description=(
        "Changes the password of the authenticated user. OAuth accounts "
        "(Google/GitHub) have no local password and will receive a 400 error."
    ),
    responses={
        200: DetailResponseSerializer,
        400: OpenApiResponse(
            description="Wrong current password, mismatched passwords, or OAuth account."
        ),
    },
)
class ChangePasswordView(generics.GenericAPIView):
    """POST {currentPassword, newPassword, confirmNewPassword} -> changes
    the password of the authenticated user. OAuth accounts have no local
    password to change."""

    serializer_class = ChangePasswordSerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [AuthRateThrottle]

    def post(self, request, *args, **kwargs):
        from django.contrib.auth import get_user_model

        User = get_user_model()
        if request.user.auth_provider != User.AuthProvider.LOCAL:
            return Response(
                {
                    "detail": (
                        "Your account uses "
                        f"{request.user.get_auth_provider_display()} to sign in and has "
                        "no local password to change."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = self.get_serializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["newPassword"])
        request.user.save(update_fields=["password"])
        return Response({"detail": "Password changed successfully."})


@extend_schema(
    tags=["Authentication"],
    summary="Permanently delete the current account",
    description=(
        "Deletes the authenticated user's account and every resource that "
        "belongs to it (clients, projects, specifications, activity, "
        "subscription/billing history, etc.), cascading through the "
        "database. This action is immediate and cannot be undone.\n\n"
        "Local accounts must supply their current password in `password` "
        "to confirm. OAuth accounts (Google/GitHub) have no local password, "
        "so the field is ignored for them."
    ),
    request=DeleteAccountSerializer,
    responses={
        204: OpenApiResponse(description="Account deleted."),
        400: OpenApiResponse(description="Missing or incorrect password."),
    },
)
class DeleteAccountView(generics.GenericAPIView):
    """DELETE {password?} -> permanently deletes the authenticated user
    and everything owned by them (CASCADE FKs handle the rest)."""

    serializer_class = DeleteAccountSerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [AuthRateThrottle]

    def delete(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        # Every user-owned model (clients, projects, activity, billing,
        # settings, editor drafts, ...) points to AUTH_USER_MODEL with
        # on_delete=CASCADE, so a single delete() here is enough to wipe
        # the account's entire footprint.
        request.user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class EmailTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Login by email instead of username. The frontend never exposes
    the technical username field."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Swap the username field for an explicit email field.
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
            raise AuthenticationFailed("Incorrect email or password.", "no_active_account")

        if user.auth_provider == User.AuthProvider.LOCAL and not user.email_verified:
            raise PermissionDenied(
                {
                    "detail": "Please confirm your email address before logging in.",
                    "code": "email_not_verified",
                }
            )

        refresh = self.get_token(user)
        # "Remember me" extends the refresh token lifetime to 30 days.
        refresh.set_exp(lifetime=timedelta(days=30) if remember_me else timedelta(days=1))
        return {"refresh": str(refresh), "access": str(refresh.access_token)}


TokenPairResponseSerializer = inline_serializer(
    "TokenPairResponse",
    {"refresh": serializers.CharField(), "access": serializers.CharField()},
)

SocialAuthResponseSerializer = inline_serializer(
    "SocialAuthResponse",
    {
        "refresh": serializers.CharField(),
        "access": serializers.CharField(),
        "user": UserSerializer(),
        "created": serializers.BooleanField(
            help_text="True if this call just created a new account."
        ),
    },
)


@extend_schema(
    tags=["Authentication"],
    summary="Log in with email and password",
    description=(
        "Authenticates a local account by email (instead of the technical "
        "username) and returns a JWT pair. `rememberMe: true` extends the "
        "refresh token lifetime to 30 days (1 day otherwise)."
    ),
    request=inline_serializer(
        "EmailLoginRequest",
        {
            "email": serializers.EmailField(),
            "password": serializers.CharField(write_only=True),
            "rememberMe": serializers.BooleanField(required=False, default=False),
        },
    ),
    responses={
        200: TokenPairResponseSerializer,
        401: OpenApiResponse(description="Incorrect email or password."),
        403: OpenApiResponse(description="Email not verified yet."),
    },
)
class EmailTokenObtainPairView(TokenObtainPairView):
    serializer_class = EmailTokenObtainPairSerializer
    throttle_classes = [AuthRateThrottle]


@extend_schema(
    tags=["Authentication"],
    summary="Log in / sign up with Google",
    description=(
        "Verifies the Google `id_token` and logs the user in, creating the "
        "account on first sign-in. Returns 201 when a new account was created, "
        "200 otherwise."
    ),
    responses={
        200: SocialAuthResponseSerializer,
        201: SocialAuthResponseSerializer,
        400: OpenApiResponse(description="Invalid or expired Google id_token."),
        401: OpenApiResponse(
            description=(
                "An account already exists with this email under a different "
                "sign-in method (code: email_already_registered)."
            )
        ),
    },
)
class GoogleAuthView(generics.GenericAPIView):
    """POST {id_token} -> verifies with Google, logs in or creates the account."""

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


@extend_schema(
    tags=["Authentication"],
    summary="Log in / sign up with GitHub",
    description=(
        "Exchanges the GitHub OAuth `code` and logs the user in, creating the "
        "account on first sign-in. Returns 201 when a new account was created, "
        "200 otherwise."
    ),
    responses={
        200: SocialAuthResponseSerializer,
        201: SocialAuthResponseSerializer,
        400: OpenApiResponse(description="Invalid or expired GitHub authorization code."),
        401: OpenApiResponse(
            description=(
                "An account already exists with this email under a different "
                "sign-in method (code: email_already_registered)."
            )
        ),
    },
)
class GithubAuthView(generics.GenericAPIView):
    """POST {code} -> exchanges with GitHub, logs in or creates the account."""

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
