from adrf.viewsets import GenericViewSet
from django.core.serializers import serialize

from apps.role.models import SysRole
from apps.user.paginations import MyListPagination
from datetime import date

from rest_framework.response import Response
from rest_framework import status, mixins
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework.decorators import action
from django.conf import settings
from django.core.files.storage import FileSystemStorage
import uuid
from django.db import transaction

from apps.user.models import SysUser
from .authentications import generate_jwt_token
from .serializers import CheckUsernameSerializer, ImageSerializer, LoginUserSerializer, SysUserSerializer, SaveUserSerializer, \
    RsetPasswordSerializer, CreateUserSerializer, UpdateUserSerializer, BatchDeleteSerializer, \
    ResetUserPasswordSerializer, UpdateUserStatusSerializer, AssignRolesSerializer
from apps.role.serializers import SysRoleSerializer
from ..menu.models import SysMenu
from ..menu.serializers import SysMenuSerializer
from apps.role.models import SysUserRole




# Create your views here.

class LoginView(APIView):
    authentication_classes = ()
    permission_classes = (AllowAny,)

    def buildTreeMenu(self, sysMenuList):
        resultMenuList: list[SysMenu] = list()
        for sysMenu in sysMenuList:
            # 寻找子节点
            for menu in sysMenuList:
                if menu.parent_id == sysMenu.id:
                    if not hasattr(sysMenu, "children"):
                        setattr(sysMenu, "children", list())
                    sysMenu.children.append(menu)
            # 判断父节点， 添加到集合
            if sysMenu.parent_id == 0:
                resultMenuList.append(sysMenu)

        return resultMenuList

    def post(self, request, *args, **kwargs):
        serializer = LoginUserSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data.get('user')

            user.login_date = date.today()
            user.save()

            token = generate_jwt_token(user)

            # 构建权限菜单
            # 获取当前用户拥有的角色
            role_queryset = SysRole.objects.filter(user_links__user=user).values('id', 'name').distinct()
            role_list = list(role_queryset)
            role_list_ids = [role['id'] for role in role_list]
            role_list = [role['name'] for role in role_list]

            # 角色id在role_list的菜单
            menu_queryset = SysMenu.objects.filter(role_links__role__id__in=role_list_ids).distinct()

            sorted_menu = sorted(menu_queryset)
            sysMenuList: list[SysMenu] = self.buildTreeMenu(sorted_menu)

            serializerMenuList = list()
            for sysMenu in sysMenuList:
                serializerMenuList.append(SysMenuSerializer(sysMenu).data)

            # #######################
            # 序列化
            user_data = SysUserSerializer(user).data
            user_data['roles'] = role_list

            return Response({
                "token": token,
                "user": user_data,
                "menuList": serializerMenuList,
            }, status=status.HTTP_200_OK)
        else:
            print(serializer.errors)
            detail = list(serializer.errors.values())[0][0]
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)


class SaveView(APIView):

    def put(self, request, *args, **kwargs):
        serializer = SaveUserSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            phonenumber = serializer.validated_data.get('phonenumber')
            email = serializer.validated_data.get('email')
            user = serializer.validated_data.get('user')
            user.phonenumber = phonenumber
            user.email = email
            user.update_time = date.today()
            user.save()
            user_data = SysUserSerializer(user).data
            return Response(data={'user': user_data}, status=status.HTTP_200_OK)
        else:
            print(serializer.errors)
            detail = list(serializer.errors.values())[0][0]
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)


class ResetPasswordView(APIView):
    def put(self, request, *args, **kwargs):
        serializer = RsetPasswordSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            user = serializer.validated_data.get('user')
            newPassword = serializer.validated_data.get('newPassword')

            user.password = newPassword
            user.update_time = date.today()
            user.save()

            return Response(data={'detail': 'success'}, status=status.HTTP_200_OK)
        else:
            print(serializer.errors)
            detail = list(serializer.errors.values())[0][0]
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)


class ImageView(APIView):
    def post(self, request, *args, **kwargs):
        # 1. 参数校验（格式、大小、尺寸等在 ImageSerializer 中完成）
        serializer = ImageSerializer(data=request.data)
        if serializer.is_valid():
            image = serializer.validated_data.get('image')
            # 2. 解析扩展名（无扩展名时默认使用 jpg）
            ext = image.name.lower().rsplit(".", 1)[-1] if "." in image.name else "jpg"
            # 3. 构造存储器，保存到 MEDIA_ROOT/avatar，并设置可用 base_url
            fs = FileSystemStorage(location=str(settings.MEDIA_ROOT / "avatar"),
                                   base_url=str(settings.MEDIA_URL + "avatar/"))
            # 4. 生成唯一文件名，避免冲突
            new_name = f"{uuid.uuid4().hex}.{ext}"
            # 5. 保存文件到磁盘
            saved_name = fs.save(new_name, image)
            # 更新图片
            user = SysUser.objects.get(id=request.user.id)
            user.avatar = saved_name
            user.save()

            # 返回保存后的文件名（如需返回完整 URL，可改为返回 fs.url(saved_name)）
            return Response(data={'user': SysUserSerializer(user).data}, status=status.HTTP_200_OK)
        else:
            # 返回参数错误信息
            print(serializer.errors)
            detail = list(serializer.errors.values())[0][0]
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)


# 获取用户列表
class UserViewSet(GenericViewSet,
                  mixins.ListModelMixin,
                  mixins.CreateModelMixin,
                  mixins.UpdateModelMixin):
    queryset = SysUser.objects.all()
    pagination_class = MyListPagination

    def retrieve(self, request, *args, **kwargs):
        pk = kwargs.get('pk')
        try:
            user = SysUser.objects.get(pk=pk)
        except SysUser.DoesNotExist:
            return Response({'detail': '用户不存在'}, status=status.HTTP_404_NOT_FOUND)
        data = SysUserSerializer(user).data
        role_queryset = SysRole.objects.filter(user_links__user__id=user.id).values('name').distinct()
        role_list = [role['name'] for role in role_queryset]
        data['roles'] = role_list
        return Response(data, status=status.HTTP_200_OK)

    def list(self, request, *args, **kwargs):
        queryset = SysUser.objects.all()

        # 过滤查询
        query = request.GET.get('query')
        if query:
            queryset = queryset.filter(username__icontains=query)

        # 分页
        paginator = self.pagination_class()
        result_page = paginator.paginate_queryset(queryset, request)
        # print(result_page)
        serializer = SysUserSerializer(result_page, many=True)

        for user in serializer.data:
            # 获取当前用户拥有的角色
            role_queryset = SysRole.objects.filter(user_links__user__id=user['id']).values('name').distinct()
            role_list = list(role_queryset)
            role_list = [role['name'] for role in role_list]

            user['roles'] = role_list

        # print(serializer.data)

        return paginator.get_paginated_response(serializer.data)
        # return Response(serializer.data, status=status.HTTP_200_OK)

    def create(self, request, *args, **kwargs):
        serializer = CreateUserSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(data=serializer.data, status=status.HTTP_201_CREATED)
        else:
            print(serializer.errors)
            detail = list(serializer.errors.values())[0][0]
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)
        
    def update(self, request, *args, **kwargs):
        pk = kwargs.get('pk') or request.data.get('id')
        try:
            user = SysUser.objects.get(pk=pk)
        except SysUser.DoesNotExist:
            return Response({'detail': '用户不存在'}, status=status.HTTP_404_NOT_FOUND)
        serializer = UpdateUserSerializer(instance=user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(data=serializer.data, status=status.HTTP_200_OK)
        else:
            print(serializer.errors)
            detail = list(serializer.errors.values())[0][0]
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'], url_path='batchDelete')
    def batch_delete(self, request, *args, **kwargs):
        serializer = BatchDeleteSerializer(data=request.data)
        if serializer.is_valid():
            ids = serializer.validated_data.get('ids')
            # 先删除用户角色关联
            SysUserRole.objects.filter(user_id__in=ids).delete()
            # 再删除用户
            deleted, _ = SysUser.objects.filter(id__in=ids).delete()
            return Response({'deleted': deleted}, status=status.HTTP_200_OK)
        else:
            detail = list(serializer.errors.values())[0][0]
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], url_path='resetPassword')
    def reset_password(self, request, pk=None):
        try:
            user = SysUser.objects.get(pk=pk)
        except SysUser.DoesNotExist:
            return Response({'detail': '用户不存在'}, status=status.HTTP_404_NOT_FOUND)
        serializer = ResetUserPasswordSerializer(data=request.data)
        if serializer.is_valid():
            new_password = serializer.validated_data.get('newPassword')
            user.password = new_password
            user.update_time = date.today()
            user.save()
            return Response({'detail': 'success'}, status=status.HTTP_200_OK)
        else:
            detail = list(serializer.errors.values())[0][0]
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], url_path='updateStatus')
    def update_status(self, request, pk=None):
        try:
            user = SysUser.objects.get(pk=pk)
        except SysUser.DoesNotExist:
            return Response({'detail': '用户不存在'}, status=status.HTTP_404_NOT_FOUND)
        serializer = UpdateUserStatusSerializer(data=request.data)
        if serializer.is_valid():
            status_val = serializer.validated_data.get('status')
            user.status = status_val
            user.update_time = date.today()
            user.save()
            return Response({'detail': 'success'}, status=status.HTTP_200_OK)
        else:
            detail = list(serializer.errors.values())[0][0]
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], url_path='assignRoles')
    def assign_roles(self, request, pk=None):
        # 1. 根据用户ID获取对象，不存在直接返回 404
        try:
            user = SysUser.objects.get(pk=pk)
        except SysUser.DoesNotExist:
            return Response({'detail': '用户不存在'}, status=status.HTTP_404_NOT_FOUND)
        # 2. 参数校验：必须提供存在的角色ID集合
        serializer = AssignRolesSerializer(data=request.data)
        if serializer.is_valid():
            role_ids = serializer.validated_data.get('roleIds')
            # 3. 使用事务保证原子性：清空旧关系并批量写入新关系，任一环节失败则整体回滚
            with transaction.atomic():
                # 清空用户原有的角色关联
                SysUserRole.objects.filter(user_id=user.id).delete()
                # 批量创建新关联
                links = [SysUserRole(user=user, role_id=rid) for rid in role_ids]
                SysUserRole.objects.bulk_create(links)
            # 4. 查询并返回最新角色名称列表
            role_queryset = SysRole.objects.filter(user_links__user__id=user.id).values('name').distinct()
            role_list = [role['name'] for role in role_queryset]
            return Response({'detail': 'success', 'roles': role_list}, status=status.HTTP_200_OK)
        else:
            # 参数错误反馈
            detail = list(serializer.errors.values())[0][0]
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['get'], url_path='roleIds')
    def role_ids(self, request, pk=None):
        try:
            user = SysUser.objects.get(pk=pk)
        except SysUser.DoesNotExist:
            return Response({'detail': '用户不存在'}, status=status.HTTP_404_NOT_FOUND)
        ids = list(SysUserRole.objects.filter(user_id=user.id).values_list('role_id', flat=True))
        return Response({'roleIds': ids}, status=status.HTTP_200_OK)
    

class CheckUsernameView(APIView):
    def post(self, request, *args, **kwargs):
        serializer = CheckUsernameSerializer(data=request.data)
        if serializer.is_valid():
            username = serializer.validated_data.get('username')
            user = SysUser.objects.filter(username=username).first()
            if user:
                return Response(data={'detail': '用户名已存在', 'code': 400}, status=status.HTTP_400_BAD_REQUEST)
            else:
                return Response(data={'detail': '用户名可用', 'code': 200}, status=status.HTTP_200_OK)
        else:
            print(serializer.errors)
            detail = list(serializer.errors.values())[0][0]
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)
