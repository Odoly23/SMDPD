from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

def media_publiku(request, path):
	"""Logo orgaun (MEDIA_ROOT). Safe_join husi django.views.static.serve: la bele sai husi pasta ne'e, la iha lista pasta."""
	return serve(request, path, document_root=settings.MEDIA_ROOT)


def admin_login_ba_sistema(request, extra_context=None):
	"""Login admin Django la uza: hatama liu husi login sistema (lokdaun, 2FA, log, limite sesaun)."""
	from django.contrib.auth.views import redirect_to_login
	return redirect_to_login(request.GET.get('next') or '/' + settings.ADMIN_URL, settings.LOGIN_URL)


admin.site.login = admin_login_ba_sistema

handler403 = 'main.views.error_403'
handler404 = 'main.views.error_404'
handler500 = 'main.views.error_500'

urlpatterns = [
	path(settings.ADMIN_URL, admin.site.urls),
	path('', include('main.urls')),
	path('custom/', include('custom.urls')),
	path('user/', include('user.urls')),
	path('membro/', include('membro.urls')),
	path('notif/', include('notif.urls')),
	path('anunsiu/', include('anunsiu.urls')),
	path('eventu/', include('eventu.urls')),
	path('kuota/', include('kuota.urls')),
	path('report/', include('report.urls')),
]

if settings.DEBUG:
	urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
elif settings.SERVE_MEDIA:
	# logo orgaun (públiku). Fotu membru la iha iha ne'e: rai iha PRIVATE_MEDIA_ROOT no hatudu liu husi view ho login.
	urlpatterns += [re_path(r'^media/(?P<path>.*)$', media_publiku, name='media-publiku')]
