from django.urls import path
from . import views

app_name = "role"

urlpatterns = [
    path('list', views.RoleListView.as_view(), name='list'),
    path('all', views.RoleAllView.as_view(), name='all'),
    path('create', views.RoleCreateView.as_view(), name='create'),
    path('update/<int:pk>', views.RoleUpdateView.as_view(), name='update'),
    path('delete/<int:pk>', views.RoleDeleteView.as_view(), name='delete'),
    path('batchDelete', views.RoleBatchDeleteView.as_view(), name='batch_delete'),
    path('menuTree/<int:pk>', views.RoleMenuTreeView.as_view(), name='menu_tree'),
    path('assignMenus/<int:pk>', views.RoleAssignMenusView.as_view(), name='assign_menus'),
]
