from rest_framework import serializers

from apps.menu.models import SysMenu, SysRoleMenu
# from django.db.models import Q


class SysMenuSerializer(serializers.ModelSerializer):
    children = serializers.SerializerMethodField()

    def get_children(self, obj):
        # print("111")
        if hasattr(obj, "children"):
            serializerMenuList: list[SysMenuSerializer2] = list()
            for sysMenu in obj.children:
                serializerMenuList.append(SysMenuSerializer2(sysMenu).data)
            return serializerMenuList

    class Meta:
        model = SysMenu
        fields = '__all__'


class SysMenuSerializer2(serializers.ModelSerializer):
    class Meta:
        model = SysMenu
        fields = '__all__'


class SysRoleMenuSerializer(serializers.ModelSerializer):
    class Meta:
        model = SysRoleMenu
        fields = '__all__'

class CreateMenuSerializer(serializers.ModelSerializer):
    class Meta:
        model = SysMenu
        fields = ('id', 'name', 'icon', 'parent_id', 'order_num', 'path', 'component', 'menu_type', 'perms', 'remark')
        extra_kwargs = {
            'name': {
                'required': True,
                'error_messages': {
                    'required': '菜单名称不能为空',
                    'blank': '菜单名称不能为空',
                }
            },
            'parent_id': {
                'required': True,
                'error_messages': {
                    'required': '父菜单ID不能为空',
                }
            }
        }

    def validate_name(self, value):
        if SysMenu.objects.filter(name=value).exists():
            raise serializers.ValidationError("菜单名称已存在")
        return value

    def validate_parent_id(self, value):
        if value is None:
            raise serializers.ValidationError("父菜单ID不能为空")
        if value != 0 and not SysMenu.objects.filter(id=value).exists():
            raise serializers.ValidationError("父菜单不存在")
        return value

    def validate_menu_type(self, value):
        if value and value not in ('M', 'C', 'F'):
            raise serializers.ValidationError("菜单类型只能是 M/C/F")
        return value

class UpdateMenuSerializer(serializers.ModelSerializer):
    class Meta:
        model = SysMenu
        fields = ('id', 'name', 'icon', 'parent_id', 'order_num', 'path', 'component', 'menu_type', 'perms', 'remark')

    def validate(self, attrs):
        menu_id = attrs.get('id') or (self.instance.id if getattr(self, 'instance', None) else None)
        name = attrs.get('name')
        parent_id = attrs.get('parent_id')
        if menu_id is None or not SysMenu.objects.filter(id=menu_id).exists():
            raise serializers.ValidationError("菜单不存在")
        if name and SysMenu.objects.filter(name=name).exclude(id=menu_id).exists():
            raise serializers.ValidationError("菜单名称已存在")
        if parent_id is not None and parent_id != 0 and not SysMenu.objects.filter(id=parent_id).exists():
            raise serializers.ValidationError("父菜单不存在")
        return attrs
