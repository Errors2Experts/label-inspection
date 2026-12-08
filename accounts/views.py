import logging

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.contrib.auth import authenticate, get_user_model, login, logout, update_session_auth_hash
from django.db.models import Q
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from . import crypto
from .models import Role
from .permissions import IsAdmin
from .serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    ProfileSerializer,
    SetPasswordSerializer,
    UserCreateSerializer,
    UserSerializer,
)

User = get_user_model()
logger = logging.getLogger('lip.accounts')

INVALID_CREDENTIALS = 'Invalid username/email or password.'  # never reveal which part was wrong


# --- Authentication (FR-AUTH-001) -------------------------------------------------


class CSRFView(APIView):
    """GET /api/auth/csrf/ - sets the csrftoken cookie for the front end."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @method_decorator(ensure_csrf_cookie)
    def get(self, request):
        return Response({'csrfToken': get_token(request)})


@method_decorator(csrf_protect, name='dispatch')
class LoginView(APIView):
    """POST /api/auth/login/  {identifier, password}  -> session cookie + user/role."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'

    def post(self, request):
        ser = LoginSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        identifier = ser.validated_data['identifier'].strip()
        password = ser.validated_data['password']

        user = authenticate(request, username=identifier, password=password)
        if user is None:  # also covers inactive accounts (ModelBackend rejects them)
            logger.warning('Failed login attempt')  # identifier deliberately not logged (may be a mistyped password)
            return Response({'detail': INVALID_CREDENTIALS}, status=status.HTTP_401_UNAUTHORIZED)

        login(request, user)
        logger.info('Login success user=%s role=%s', user.username, user.role)
        return Response({'detail': 'Login successful.', 'user': ProfileSerializer(user).data})


class LogoutView(APIView):
    """POST /api/auth/logout/"""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        logger.info('Logout user=%s', request.user.username)
        logout(request)
        return Response({'detail': 'Logged out.'})


# --- User / inspector management (FR-AUTH-004) -----------------------------------


class UserViewSet(viewsets.ModelViewSet):
    """/api/users/ - Admin: full access. Supervisor: read-only (FDS 'Limited'). Inspector: none.

    DELETE does not remove the row; it deactivates the account (FR-AUTH-004).
    Filters: ?role=inspector  ?is_active=true  ?q=<username/name/email/employee id>
    """

    queryset = User.objects.all()
    http_method_names = ['get', 'post', 'put', 'patch', 'delete', 'head', 'options']

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated()]  # what each role can see is decided in get_queryset
        return [IsAdmin()]

    def get_serializer_class(self):
        return UserCreateSerializer if self.action == 'create' else UserSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        me = self.request.user
        if me.role == Role.SUPERVISOR:
            qs = qs.filter(Q(pk=me.pk) | Q(role=Role.INSPECTOR))
        elif me.role == Role.INSPECTOR:
            qs = qs.filter(pk=me.pk)
        p = self.request.query_params
        if p.get('role') in Role.values:
            qs = qs.filter(role=p['role'])
        if p.get('is_active') in ('true', 'false'):
            qs = qs.filter(is_active=p['is_active'] == 'true')
        q = p.get('q', '').strip()
        if q:
            qs = qs.filter(
                Q(username__icontains=q)
                | Q(email__icontains=q)
                | Q(first_name__icontains=q)
                | Q(last_name__icontains=q)
                | Q(employee_id__icontains=q)
            )
        return qs

    def _guard_self(self, request, target, data=None):
        """Stop an admin from locking themselves out."""
        if target.pk != request.user.pk:
            return None
        data = data or {}
        if data.get('is_active') in (False, 'false', 'False', 0) or request.method == 'DELETE':
            return 'You cannot deactivate your own account.'
        if 'role' in data and data['role'] != target.role:
            return 'You cannot change your own role.'
        return None

    def update(self, request, *args, **kwargs):
        error = self._guard_self(request, self.get_object(), request.data)
        if error:
            return Response({'detail': error}, status=status.HTTP_400_BAD_REQUEST)
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        user = self.get_object()
        error = self._guard_self(request, user)
        if error:
            return Response({'detail': error}, status=status.HTTP_400_BAD_REQUEST)
        user.is_active = False
        user.save(update_fields=['is_active', 'updated_at'])
        logger.info('User deactivated user=%s by=%s', user.username, request.user.username)
        return Response(UserSerializer(user).data)

    @action(detail=True, methods=['post'], url_path='set-password')
    def set_password(self, request, pk=None):
        """POST /api/users/<id>/set-password/ {new_password} - Admin sets a new password for a user who forgot theirs.

        Replaces the old e-mailed reset link: the admin tells the person the new password in person.
        """
        user = self.get_object()  # the user whose password is being set (NOT request.user)
        ser = SetPasswordSerializer(data=request.data, context={'target': user})
        ser.is_valid(raise_exception=True)
        new_password = ser.validated_data['new_password']
        user.set_password(new_password)  # hashed copy used for login
        user.password_enc = crypto.encrypt(new_password)  # reversible copy so the admin can view it
        user.save(update_fields=['password', 'password_enc', 'updated_at'])
        if user.pk == request.user.pk:
            update_session_auth_hash(request, user)  # an admin changing their own password stays signed in
        logger.info('Password set by admin user=%s by=%s', user.username, request.user.username)
        return Response({'detail': f'Password updated for {user.username}.'})

    @action(detail=True, methods=['post'], url_path='reveal-password')
    def reveal_password(self, request, pk=None):
        """POST /api/users/<id>/reveal-password/ - Admin views a user's current password."""
        user = self.get_object()
        logger.warning('Password viewed user=%s by=%s', user.username, request.user.username)
        plain = crypto.decrypt(user.password_enc) if user.password_enc else None
        response = Response({'password': plain})
        response['Cache-Control'] = 'no-store'
        return response

    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        user = self.get_object()
        user.is_active = True
        user.save(update_fields=['is_active', 'updated_at'])
        logger.info('User activated user=%s by=%s', user.username, request.user.username)
        return Response(UserSerializer(user).data)


# --- Profile (FR-AUTH-005) --------------------------------------------------------


class ProfileView(APIView):
    """GET/PUT/PATCH /api/profile/ - the logged-in user's own profile."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(ProfileSerializer(request.user).data)

    def put(self, request):
        return self._update(request, partial=False)

    def patch(self, request):
        return self._update(request, partial=True)

    def _update(self, request, partial):
        ser = ProfileSerializer(request.user, data=request.data, partial=partial)
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(ser.data)


class ChangePasswordView(APIView):
    """POST /api/profile/change-password/  {old_password, new_password}"""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        ser = ChangePasswordSerializer(data=request.data, context={'request': request})
        ser.is_valid(raise_exception=True)
        user = request.user
        new_password = ser.validated_data['new_password']
        user.set_password(new_password)
        user.password_enc = crypto.encrypt(new_password)  # keep the admin-viewable copy in step
        user.save(update_fields=['password', 'password_enc', 'updated_at'])
        update_session_auth_hash(request, user)  # keep this session logged in
        return Response({'detail': 'Password changed.'})


# --- Profile frontend page ------------------------------------------------

@login_required
def profile_page(request):
    return render(request, "accounts/profile.html")