import jwt
import time
from django.conf import settings
from rest_framework import exceptions, permissions
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.permissions import BasePermission

from apps.user.models import SysUser

User = SysUser


def generate_jwt_token(user):
    """
    生成 access token
    """
    timestamp = int(time.time()) + 60 * 60 * 24 * 7

    payload = {
        "user_id": user.id,
        'exp': timestamp,
    }
    return jwt.encode(payload=payload, key=settings.SECRET_KEY, algorithm='HS256')


class JWTAuthentication(BaseAuthentication):
    keyword = 'JWT'

    def authenticate(self, request):
        auth = get_authorization_header(request).split()
        # 因为 get_authorization_header() 返回的是 bytes，而不是 str 需要解码
        if not auth or auth[0].lower().decode() != self.keyword.lower():
            raise exceptions.AuthenticationFailed("请先登录！")

        if len(auth) == 1:
            raise exceptions.AuthenticationFailed("无效的 JWT token，缺少值。")
        elif len(auth) > 2:
            raise exceptions.AuthenticationFailed("JWT token 中间不应有空格。")

        try:
            jwt_token = auth[1].decode()
            jwt_info = jwt.decode(jwt_token, key=settings.SECRET_KEY, algorithms=['HS256'])
        except jwt.ExpiredSignatureError:
            raise exceptions.AuthenticationFailed("Token 已过期，请重新登录。")
        except jwt.InvalidTokenError:
            raise exceptions.AuthenticationFailed("无效的 Token。")

        user_id = jwt_info.get("user_id")
        if not user_id:
            raise exceptions.AuthenticationFailed("Token 中未包含用户信息。")

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            raise exceptions.AuthenticationFailed("用户不存在。")

        # 将 user 和 token 绑定到 request
        request.user = user
        request.auth = jwt_token
        return user, jwt_token


from rest_framework.permissions import BasePermission


class UserTokenAuthentication(BasePermission):
    """
    自定义权限
    """

    def has_permission(self, request, view):
        # 返回 True 表示允许访问
        # 返回 False 表示拒绝访问（HTTP 403）

        return (request.user and request.auth)

    # 可选：控制对象级权限
    def has_object_permission(self, request, view, obj):
        # 只有访问特定对象时会调用
        return True
