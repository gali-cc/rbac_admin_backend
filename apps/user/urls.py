from django.urls import path
from . import views
from rest_framework.routers import DefaultRouter

app_name = "user"

router = DefaultRouter(trailing_slash=False)
router.register('user', views.UserViewSet, basename='user_view_set')

urlpatterns = [
                  # 测试
                  # path('list', views.TestView.as_view(), name='list'),
                  # path('token', views.JwtTestView.as_view(), name='get_token'),
                  # 接口
                  path('login', views.LoginView.as_view(), name='login'),
                  path('save', views.SaveView.as_view(), name='user'),
                  path('resetPwd', views.ResetPasswordView.as_view(), name='resetPwd'),
                  path('uploadImage', views.ImageView.as_view(), name='image'),

                  # 用户列表
                  # path('list', views.UserListView.as_view(), name='user_list'),
                  path('checkUsername', views.CheckUsernameView.as_view(), name='checkUsername'),
              ] + router.urls
