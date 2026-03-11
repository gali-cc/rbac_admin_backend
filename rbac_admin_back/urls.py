"""
URL configuration for rbac_admin_back project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
# from django.contrib import admin
from django.urls import path, include
from django.conf.urls.static import static

from rbac_admin_back import settings

urlpatterns = [
                  #    path("admin/", admin.site.urls),
                  path('api/user/', include('apps.user.urls')),  # 用户模块
                  path('api/role/', include('apps.role.urls')),  # 角色模块
                  path('api/menu/', include('apps.menu.urls')),  # 权限模块

              ] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
