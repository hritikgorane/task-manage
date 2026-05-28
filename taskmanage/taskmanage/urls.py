"""
URL configuration for taskmanage project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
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
from django.conf import settings
from django.conf.urls.static import static

from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static
from myapp.views import RegisterView, LoginView, DashboardView, TaskAddView, TaskImageAPIView, TaskReadView, TaskRemoveView, TaskModifyView, TaskImageView, UserSearchView, TaskAssignView, AssignedToMeView, AssignedTaskCompleteView, AssigneeNotifyAssignerView,TaskImageDeleteView

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView, 
)



urlpatterns = [
    path('admin/',admin.site.urls),
    path('api/token/',TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/',TokenRefreshView.as_view(), name='token_refresh'),


    path('api/auth/register/',RegisterView.as_view(),name="auth_register"),
    path('api/auth/login/',LoginView.as_view(),name="auth_login"), 
    path('api/dashboard/',DashboardView.as_view(),name="_dashboard_"),
    
    path('dashboard/add/', TaskAddView.as_view()),
    path('dashboard/read/', TaskReadView.as_view()),
    path('dashboard/modify/<int:pk>/', TaskModifyView.as_view()),
    path('dashboard/remove/<int:pk>/', TaskRemoveView.as_view()),

    path('dashboard/assign/<int:pk>/', TaskAssignView.as_view()),
    path('dashboard/assigned-to-me/', AssignedToMeView.as_view()),
    path('dashboard/assigned-to-me/<int:pk>/complete/', AssignedTaskCompleteView.as_view()),
    path('dashboard/assigned-to-me/<int:pk>/notify-assigner/', AssigneeNotifyAssignerView.as_view()),
    
    
    path('api/users/search/', UserSearchView.as_view()),  
    path('dashboard/image/<int:pk>/', TaskImageAPIView.as_view(), name='task-image-upload'),
    path('dashboard/image/remove/<int:pk>/',TaskImageDeleteView.as_view(), name='image-delete'),
    
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT) 


if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT) 