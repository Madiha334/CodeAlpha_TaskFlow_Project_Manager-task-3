from django.contrib import admin
from django.urls import path
from boards import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.dashboard, name='dashboard'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('projects/create/', views.create_project, name='create_project'),
    path('project/<int:project_id>/', views.project_board, name='project_board'),
    path('project/<int:project_id>/add-member/', views.add_member, name='add_member'),
    path('project/<int:project_id>/tasks/create/', views.create_task, name='create_task'),
    path('task/<int:task_id>/edit/', views.edit_task, name='edit_task'),
    path('task/<int:task_id>/move/<str:new_status>/', views.move_task, name='move_task'),
    path('task/<int:task_id>/delete/', views.delete_task, name='delete_task'),
    path('task/<int:task_id>/comment/', views.add_comment, name='add_comment'),
    path('notifications/read/', views.mark_notifications_read, name='mark_notifications_read'),
    path('api/project/<int:project_id>/live/', views.live_updates_api, name='live_updates_api'),
]