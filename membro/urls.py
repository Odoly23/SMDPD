from django.urls import path
from . import views

urlpatterns = [
	path('', views.MembroList, name='membro-list'),
	path('add/', views.MembroAdd, name='membro-add'),
	path('search/', views.MembroSearch, name='membro-search'),
	path('import/', views.MembroImport, name='membro-import'),
	path('import/modelu/', views.MembroImportTemplate, name='membro-import-template'),
	path('import/modelu.xlsx', views.MembroImportTemplateXlsx, name='membro-import-template-xlsx'),
	path('aprovasaun/', views.AprovasaunList, name='aprovasaun-list'),
	path('aprovasaun/bulk/', views.AprovasaunBulk, name='aprovasaun-bulk'),
	path('aprovasaun/<str:hashid>/aprova/', views.AprovasaunAprova, name='aprovasaun-aprova'),
	path('aprovasaun/<str:hashid>/rejeita/', views.AprovasaunRejeita, name='aprovasaun-rejeita'),
	path('kartaun/', views.MembroKartaunHotu, name='membro-kartaun-hotu'),
	path('historia/', views.HistoriaList, name='historia-list'),
	path('<str:hashid>/', views.MembroDetail, name='membro-detail'),
	path('<str:hashid>/fotu/', views.MembroFotu, name='membro-fotu'),
	path('<str:hashid>/kartaun/', views.MembroKartaun, name='membro-kartaun'),
	path('<str:hashid>/edit/', views.MembroUpdate, name='membro-update'),
	path('<str:hashid>/del/', views.MembroDel, name='membro-del'),
]
