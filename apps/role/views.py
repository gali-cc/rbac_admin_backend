from rest_framework.response import Response
from rest_framework import status
from rest_framework.views import APIView
from django.db.models import Q
from datetime import datetime, date
from django.db import transaction

from apps.user.paginations import MyListPagination
from .models import SysRole, SysUserRole
from apps.menu.models import SysRoleMenu, SysMenu
from ..menu.serializers import SysMenuSerializer
from .serializers import SysRoleSerializer, CreateRoleSerializer, UpdateRoleSerializer, BatchDeleteRoleSerializer, AssignMenusSerializer


class RoleListView(APIView):
    def get(self, request, *args, **kwargs):
        queryset = SysRole.objects.all()

        params = request.query_params
        query = params.get('query')
        if query:
            queryset = queryset.filter(
                Q(name__icontains=query) |
                Q(code__icontains=query) |
                Q(remark__icontains=query)
            )

        name = params.get('name')
        if name:
            queryset = queryset.filter(name__icontains=name)

        code = params.get('code')
        if code:
            queryset = queryset.filter(code__icontains=code)


        paginator = MyListPagination()
        result_page = paginator.paginate_queryset(queryset, request)
        serializer = SysRoleSerializer(result_page, many=True)
        return paginator.get_paginated_response(serializer.data)

class RoleAllView(APIView):
    def get(self, request, *args, **kwargs):
        queryset = SysRole.objects.all()
        serializer = SysRoleSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

class RoleCreateView(APIView):
    def post(self, request, *args, **kwargs):
        serializer = CreateRoleSerializer(data=request.data)
        if serializer.is_valid():
            role = SysRole(**serializer.validated_data)
            role.create_time = date.today()
            role.update_time = date.today()
            role.save()
            return Response(CreateRoleSerializer(role).data, status=status.HTTP_201_CREATED)
        else:
            detail = list(serializer.errors.values())[0][0]
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)

class RoleUpdateView(APIView):
    def put(self, request, pk, *args, **kwargs):
        try:
            role = SysRole.objects.get(pk=pk)
        except SysRole.DoesNotExist:
            return Response({'detail': '角色不存在'}, status=status.HTTP_404_NOT_FOUND)
        serializer = UpdateRoleSerializer(instance=role, data=request.data, partial=True)
        if serializer.is_valid():
            for field, value in serializer.validated_data.items():
                setattr(role, field, value)
            role.update_time = date.today()
            role.save()
            return Response(UpdateRoleSerializer(role).data, status=status.HTTP_200_OK)
        else:
            detail = list(serializer.errors.values())[0][0]
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)

class RoleDeleteView(APIView):
    def delete(self, request, pk, *args, **kwargs):
        try:
            role = SysRole.objects.get(pk=pk)
        except SysRole.DoesNotExist:
            return Response({'detail': '角色不存在'}, status=status.HTTP_404_NOT_FOUND)
        with transaction.atomic():
            # 删除角色与用户的关联关系
            SysUserRole.objects.filter(role_id=role.id).delete()
            # 删除角色与菜单的关联关系
            SysRoleMenu.objects.filter(role_id=role.id).delete()
            role.delete()
        return Response({'detail': 'success'}, status=status.HTTP_200_OK)

class RoleBatchDeleteView(APIView):
    def post(self, request, *args, **kwargs):
        serializer = BatchDeleteRoleSerializer(data=request.data)
        if serializer.is_valid():
            ids = serializer.validated_data.get('ids')
            with transaction.atomic():
                # 删除角色与用户的关联关系
                SysUserRole.objects.filter(role_id__in=ids).delete()
                # 删除角色与菜单的关联关系
                SysRoleMenu.objects.filter(role_id__in=ids).delete()
                deleted, _ = SysRole.objects.filter(id__in=ids).delete()
            return Response({'deleted': deleted}, status=status.HTTP_200_OK)
        else:
            detail = list(serializer.errors.values())[0][0]
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)

class RoleMenuTreeView(APIView):
    def get(self, request, pk, *args, **kwargs):
        try:
            role = SysRole.objects.get(pk=pk)
        except SysRole.DoesNotExist:
            return Response({'detail': '角色不存在'}, status=status.HTTP_404_NOT_FOUND)
        menuList = list(SysRoleMenu.objects.filter(role_id=role.id).values_list('menu_id', flat=True))
        return Response({'menuIdList': menuList}, status=status.HTTP_200_OK)

class RoleAssignMenusView(APIView):
    def post(self, request, pk, *args, **kwargs):
        try:
            role = SysRole.objects.get(pk=pk)
        except SysRole.DoesNotExist:
            return Response({'detail': '角色不存在'}, status=status.HTTP_404_NOT_FOUND)
        serializer = AssignMenusSerializer(data=request.data)
        if serializer.is_valid():
            menu_ids = serializer.validated_data.get('menuIds')
            with transaction.atomic():
                SysRoleMenu.objects.filter(role_id=role.id).delete()
                links = [SysRoleMenu(role=role, menu_id=mid) for mid in menu_ids]
                SysRoleMenu.objects.bulk_create(links)
            checked_ids = list(SysRoleMenu.objects.filter(role_id=role.id).values_list('menu_id', flat=True))
            return Response({'detail': 'success', 'checked': checked_ids}, status=status.HTTP_200_OK)
        else:
            detail = list(serializer.errors.values())[0][0]
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)
