from django.urls import path
from . import views

urlpatterns = [
	path('struktura/', views.StrukturaPainel, name='struktura-painel'),
	path('struktura/<str:nivel>/', views.StrukturaList, name='struktura-list'),
	path('alokasaun/add/', views.AlokasaunAdd, name='alokasaun-add'),
	path('alokasaun/<int:pk>/edit/', views.AlokasaunUpdate, name='alokasaun-update'),
	path('alokasaun/<int:pk>/del/', views.AlokasaunDel, name='alokasaun-del'),
	path('alokasaun/<int:pk>/login/', views.LoginKria, name='login-kria'),
	path('alokasaun/<int:pk>/', views.AlokasaunDetail, name='alokasaun-detail'),
	path('alokasaun/<int:pk>/despacho/', views.AlokasaunPDF, name='alokasaun-pdf'),
	path('alokasaun/<int:pk>/xavi/', views.AlokasaunXavi, name='alokasaun-xavi'),
	path('alokasaun/<int:pk>/termina/', views.AlokasaunTermina, name='alokasaun-termina'),
]
