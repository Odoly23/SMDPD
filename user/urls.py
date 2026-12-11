from django.urls import path
from . import views, backup_views

urlpatterns = [
	path('', views.UserList, name='user-list'),
	path('add/', views.UserAdd, name='user-add'),
	path('<int:pk>/edit/', views.UserUpdate, name='user-update'),
	path('<int:pk>/reset/', views.UserResetPassword, name='user-reset'),
	path('<int:pk>/reset-2fa/', views.UserReset2fa, name='user-reset-2fa'),
	path('log/', views.UserLog, name='user-log'),
	path('audit/', views.AuditList, name='user-audit'),
	path('backup/', backup_views.BackupIndex, name='backup-index'),
	path('backup/descarga/', backup_views.BackupDescarga, name='backup-descarga'),
	path('backup/restaura/', backup_views.BackupRestaura, name='backup-restaura'),
]
