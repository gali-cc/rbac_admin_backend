from rest_framework import serializers
from .models import SysRole, SysUserRole
from apps.menu.models import SysRoleMenu
from apps.menu.models import SysMenu


class SysRoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = SysRole
        fields = '__all__'

class CreateRoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = SysRole
        fields = ('id', 'name', 'code', 'remark')
        extra_kwargs = {
            'name': {
                'required': True,
                'error_messages': {
                    'required': '角色名称不能为空',
                    'blank': '角色名称不能为空',
                }
            }
        }

    def validate_name(self, value):
        if SysRole.objects.filter(name=value).exists():
            raise serializers.ValidationError("角色名称已存在")
        return value

    def validate_code(self, value):
        if value and SysRole.objects.filter(code=value).exists():
            raise serializers.ValidationError("角色权限字符串已存在")
        return value

class UpdateRoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = SysRole
        fields = ('id', 'name', 'code', 'remark')
        extra_kwargs = {
            'name': {
                'required': True,
                'error_messages': {
                    'required': '角色名称不能为空',
                    'blank': '角色名称不能为空',
                }
            }
        }

    def validate(self, attrs):
        role_id = attrs.get('id') or (self.instance.id if getattr(self, 'instance', None) else None)
        name = attrs.get('name')
        code = attrs.get('code')
        if role_id is None or not SysRole.objects.filter(id=role_id).exists():
            raise serializers.ValidationError("角色不存在")
        if name and SysRole.objects.filter(name=name).exclude(id=role_id).exists():
            raise serializers.ValidationError("角色名称已存在")
        if code and SysRole.objects.filter(code=code).exclude(id=role_id).exists():
            raise serializers.ValidationError("角色权限字符串已存在")
        return attrs

class SysUserRoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = SysUserRole
        fields = '__all__'

class BatchDeleteRoleSerializer(serializers.Serializer):
    ids = serializers.ListField(child=serializers.IntegerField(), allow_empty=False, required=True,
                                error_messages={'required': '参数不能为空', 'empty': 'ID 列表不能为空'})
    def validate(self, attrs):
        ids = attrs.get('ids') or []
        exists = set(SysRole.objects.filter(id__in=ids).values_list('id', flat=True))
        missing = [i for i in ids if i not in exists]
        if missing:
            raise serializers.ValidationError(f"以下角色ID不存在: {','.join(map(str, missing))}")
        return attrs

class AssignMenusSerializer(serializers.Serializer):
    menuIds = serializers.ListField(child=serializers.IntegerField(), allow_empty=False, required=True,
                                    error_messages={'required': '参数不能为空', 'empty': '菜单ID 列表不能为空'})
    def validate(self, attrs):
        menu_ids = attrs.get('menuIds') or []
        exists = set(SysMenu.objects.filter(id__in=menu_ids).values_list('id', flat=True))
        missing = [i for i in menu_ids if i not in exists]
        if missing:
            raise serializers.ValidationError(f"以下菜单ID不存在: {','.join(map(str, missing))}")
        return attrs
