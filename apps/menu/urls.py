from django.urls import path
from . import views

app_name = "menu"

urlpatterns = [
    path('treeList', views.TreeListView.as_view(), name='tree_list'),
    path('create', views.MenuCreateView.as_view(), name='create'),
    path('update/<int:pk>', views.MenuUpdateView.as_view(), name='update'),
    path('delete/<int:pk>', views.MenuDeleteView.as_view(), name='delete'),
]
