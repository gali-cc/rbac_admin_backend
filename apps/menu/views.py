from rest_framework.response import Response
from rest_framework import status
from rest_framework.views import APIView
from django.db import transaction

from .models import SysMenu
from .models import SysRoleMenu
from .serializers import SysMenuSerializer, CreateMenuSerializer, UpdateMenuSerializer
from datetime import date


class TreeListView(APIView):
    def get(self, request, *args, **kwargs):
        menu_queryset = SysMenu.objects.all()
        sorted_menu = sorted(menu_queryset)
        sys_menu_list: list[SysMenu] = list()
        for sys_menu in sorted_menu:
            for menu in sorted_menu:
                if menu.parent_id == sys_menu.id:
                    if not hasattr(sys_menu, "children"):
                        setattr(sys_menu, "children", list())
                    sys_menu.children.append(menu)
            if sys_menu.parent_id == 0:
                sys_menu_list.append(sys_menu)
        serializer_menu_list = [SysMenuSerializer(m).data for m in sys_menu_list]
        return Response(serializer_menu_list, status=status.HTTP_200_OK)

class MenuCreateView(APIView):
    def post(self, request, *args, **kwargs):
        serializer = CreateMenuSerializer(data=request.data)
        if serializer.is_valid():
            menu = SysMenu(**serializer.validated_data)
            menu.create_time = date.today()
            menu.update_time = date.today()
            menu.save()
            return Response(SysMenuSerializer(menu).data, status=status.HTTP_201_CREATED)
        else:
            detail = list(serializer.errors.values())[0][0]
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)

class MenuUpdateView(APIView):
    def put(self, request, pk, *args, **kwargs):
        try:
            menu = SysMenu.objects.get(pk=pk)
        except SysMenu.DoesNotExist:
            return Response({'detail': '菜单不存在'}, status=status.HTTP_404_NOT_FOUND)
        serializer = UpdateMenuSerializer(instance=menu, data=request.data, partial=True)
        if serializer.is_valid():
            for field, value in serializer.validated_data.items():
                setattr(menu, field, value)
            menu.update_time = date.today()
            menu.save()
            return Response(SysMenuSerializer(menu).data, status=status.HTTP_200_OK)
        else:
            detail = list(serializer.errors.values())[0][0]
            return Response({'detail': detail}, status=status.HTTP_400_BAD_REQUEST)

class MenuDeleteView(APIView):
    def delete(self, request, pk, *args, **kwargs):
        try:
            menu = SysMenu.objects.get(pk=pk)
        except SysMenu.DoesNotExist:
            return Response({'detail': '菜单不存在'}, status=status.HTTP_404_NOT_FOUND)
        if SysMenu.objects.filter(parent_id=menu.id).exists():
            return Response({'detail': '存在子菜单，无法删除'}, status=status.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            SysRoleMenu.objects.filter(menu_id=menu.id).delete()
            menu.delete()
        return Response({'detail': 'success'}, status=status.HTTP_200_OK)
