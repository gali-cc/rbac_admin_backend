from django.conf import settings
from django.core.validators import FileExtensionValidator
from rest_framework import serializers

from apps.user.models import SysUser
from apps.role.models import SysRole


class SysUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = SysUser
        fields = ('id', 'username', 'avatar', 'email', 'phonenumber', 'login_date', 'status', 'create_time',
                  'update_time', 'remark')


class LoginUserSerializer(serializers.Serializer):
    username = serializers.CharField(required=True)
    password = serializers.CharField(required=True, min_length=6, max_length=64)

    def validate(self, attrs):
        username = attrs.get('username')
        password = attrs.get('password')

        if username and password:
            user = SysUser.objects.filter(username=username, password=password).first()
            if not user:
                raise serializers.ValidationError("请输入正确的用户名或密码！")

            # 节省查询次数， 把user放入attr
            attrs['user'] = user
        else:
            raise serializers.ValidationError("请输入用户名和密码！")
        return attrs


class SaveUserSerializer(serializers.Serializer):
    phonenumber = serializers.CharField(required=True, error_messages={'required': '手机号不能为空'})
    email = serializers.EmailField(required=True, error_messages={'required': '邮箱不能为空！',
                                                                  'invail': '邮箱格式不正确！'})

    def validate_phonenumber(self, value):
        if len(value) != 11:
            raise serializers.ValidationError("手机号必须是 11 位")
        if not value.isdigit():
            raise serializers.ValidationError("手机号只能包含数字")
        return value

    def validate(self, attrs):
        request = self.context.get('request')

        user = SysUser.objects.filter(id=request.user.id).first()
        attrs['user'] = user

        return attrs


class RsetPasswordSerializer(serializers.Serializer):
    oldPassword = serializers.CharField(required=True, min_length=6, max_length=64)
    newPassword = serializers.CharField(required=True, min_length=6, max_length=64)
    confirmPassword = serializers.CharField(required=True, min_length=6, max_length=64)

    def validate(self, attrs):
        oldPassword = attrs.get('oldPassword')
        newPassword = attrs.get('newPassword')
        confirmPassword = attrs.get('confirmPassword')

        if newPassword != confirmPassword:
            raise serializers.ValidationError("两次密码不一致！")

        request = self.context.get('request')
        user = SysUser.objects.filter(id=request.user.id).first()
        if user.password != oldPassword:
            raise serializers.ValidationError("旧密码错误！")

        attrs['user'] = user
        return attrs


class ImageSerializer(serializers.Serializer):
    image = serializers.ImageField(required=True,
                                   validators=[
                                       FileExtensionValidator(allowed_extensions=['png', 'jpg', 'jpeg', 'gif'])
                                   ],
                                   error_messages={'required': "请上传图片！", 'invalid_image': '请上传正确格式的图片！'})

    def validate_image(self, value):
        if value.size > 1024 * 1024 * 2:
            raise serializers.ValidationError("图片大小不能超过 2MB")
        return value


class CreateUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(required=True, min_length=6, max_length=64, write_only=True)

    class Meta:
        model = SysUser
        fields = (
            'id',
            'username',
            'password',
            'avatar',
            'email',
            'phonenumber',
            'status',
            'remark',
        )
        extra_kwargs = {
            'username': {
                'required': True,
                'error_messages': {
                    'required': '用户名不能为空',
                    'blank': '用户名不能为空',
                }
            },
            'phonenumber': {
                'required': True,
                'error_messages': {
                    'required': '手机号不能为空',
                    'blank': '手机号不能为空',
                }
            },
            'email': {
                'error_messages': {
                    'invalid': '邮箱格式不正确'
                }
            }
        }

    def validate_username(self, value):
        if SysUser.objects.filter(username=value).exists():
            raise serializers.ValidationError("用户名已存在")
        return value

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = SysUser(**validated_data)
        user.password = password
        user.avatar = settings.DEFAULT_AVATAR

        user.save()
        return user


class UpdateUserSerializer(serializers.ModelSerializer):
    username = serializers.CharField(read_only=True)
    phonenumber = serializers.CharField(required=True, error_messages={'required': '手机号不能为空'})
    email = serializers.EmailField(required=True, error_messages={'invalid': '邮箱格式不正确', 'required': '邮箱不能为空'})
    status = serializers.IntegerField(required=True, error_messages={'required': '状态不能为空'})

    class Meta:
        model = SysUser
        fields = (
            'id',
            'username',
            'avatar',
            'email',
            'phonenumber',
            'status',
            'remark',
        )

    def validate_phonenumber(self, value):
        if len(value) != 11:
            raise serializers.ValidationError("手机号必须是 11 位")
        if not value.isdigit():
            raise serializers.ValidationError("手机号只能包含数字")
        return value

    def validate_status(self, value):
        if value not in (0, 1):
            raise serializers.ValidationError("状态只能是 0 或 1")
        return value

    def validate(self, attrs):
        user_id = attrs.get('id') or (self.instance.id if getattr(self, 'instance', None) else None)
        # phone = attrs.get('phonenumber')
        # email = attrs.get('email')

        if user_id is None or not SysUser.objects.filter(id=user_id).exists():
            raise serializers.ValidationError("用户不存在")
        # if phone and SysUser.objects.filter(phonenumber=phone).exclude(id=user_id).exists():
        #     raise serializers.ValidationError("手机号已存在")
        # if email and SysUser.objects.filter(email=email).exclude(id=user_id).exists():
        #     raise serializers.ValidationError("邮箱已存在")
        return attrs


class CheckUsernameSerializer(serializers.Serializer):
    username = serializers.CharField(required=True, error_messages={'required': '用户名不能为空'})

class BatchDeleteSerializer(serializers.Serializer):
    ids = serializers.ListField(child=serializers.IntegerField(), allow_empty=False, required=True,
                                error_messages={'required': '参数不能为空', 'empty': 'ID 列表不能为空'})
    def validate(self, attrs):
        ids = attrs.get('ids') or []
        exists = set(SysUser.objects.filter(id__in=ids).values_list('id', flat=True))
        missing = [i for i in ids if i not in exists]
        if missing:
            raise serializers.ValidationError(f"以下用户ID不存在: {','.join(map(str, missing))}")
        return attrs

class ResetUserPasswordSerializer(serializers.Serializer):
    newPassword = serializers.CharField(required=True, min_length=6, max_length=64)

class UpdateUserStatusSerializer(serializers.Serializer):
    status = serializers.IntegerField(required=True)
    def validate_status(self, value):
        if value not in (0, 1):
            raise serializers.ValidationError("状态只能是 0 或 1")
        return value

class AssignRolesSerializer(serializers.Serializer):
    roleIds = serializers.ListField(child=serializers.IntegerField(), allow_empty=False, required=True,
                                    error_messages={'required': '参数不能为空', 'empty': '角色ID 列表不能为空'})
    def validate(self, attrs):
        role_ids = attrs.get('roleIds') or []
        exists = set(SysRole.objects.filter(id__in=role_ids).values_list('id', flat=True))
        missing = [i for i in role_ids if i not in exists]
        if missing:
            raise serializers.ValidationError(f"以下角色ID不存在: {','.join(map(str, missing))}")
        return attrs
