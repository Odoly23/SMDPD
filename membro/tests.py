import datetime
from django.test import TestCase
from django.urls import reverse
from config import roles
from config.tests import BaseData
from config.user_utils import membro_scope, alokasaun_scope, can_aloka
from membro.models import Membro, Alokasaun


class ScopeTests(BaseData):
	def ids(self, role):
		return set(membro_scope(self.users[role]).values_list('nome', flat=True))

	def test_nasional_hare_hotu(self):
		self.assertEqual(self.ids(roles.SEKRETARIA), {'Joao Silva', 'Maria Costa'})
		self.assertEqual(self.ids(roles.SEKRETARIA), {'Joao Silva', 'Maria Costa'})

	def test_area_hare_deit_nia_rasik(self):
		for role in (roles.KOORD_MUN, roles.KOORD_POSTU, roles.KOORD_SUKU, roles.KOORD_ALDEIA, roles.KOORD_ORG, roles.PRES_ORG, roles.VICE_ORG, roles.SEKR_ORG):
			self.assertEqual(self.ids(role), {'Joao Silva'}, role)

	def test_departamentu_hare_membru_alokadu(self):
		self.assertEqual(self.ids(roles.KOORD_DEP), set())
		Alokasaun.objects.create(membro=self.m2, nivel='Departamentu', pozisaun='Membru', departamentu=self.dep,
			data_hahu=datetime.date(2026, 1, 1))
		self.assertEqual(self.ids(roles.KOORD_DEP), {'Maria Costa'})
		self.assertEqual(self.ids(roles.PRES_DEP), {'Maria Costa'})

	def test_admin_la_hare_membru(self):
		self.assertEqual(self.ids(roles.ADMIN), set())

	def test_alokasaun_scope_munisipiu(self):
		a1 = Alokasaun.objects.create(membro=self.m1, nivel='Suku', pozisaun='Koordenador', village=self.vil1, data_hahu=datetime.date(2026, 1, 1))
		a2 = Alokasaun.objects.create(membro=self.m2, nivel='Suku', pozisaun='Koordenador', village=self.vil2, data_hahu=datetime.date(2026, 1, 1))
		self.assertEqual(set(alokasaun_scope(self.users[roles.KOORD_MUN])), {a1})
		self.assertEqual(set(alokasaun_scope(self.users[roles.SEKRETARIA])), {a1, a2})

	def test_alokasaun_scope_postu(self):
		a1 = Alokasaun.objects.create(membro=self.m1, nivel='Postu', pozisaun='Koordenador', post=self.post1, data_hahu=datetime.date(2026, 1, 1))
		a2 = Alokasaun.objects.create(membro=self.m2, nivel='Postu', pozisaun='Koordenador', post=self.post2, data_hahu=datetime.date(2026, 1, 1))
		a3 = Alokasaun.objects.create(membro=self.m1, nivel='Suku', pozisaun='Koordenador', village=self.vil1, data_hahu=datetime.date(2026, 1, 1))
		self.assertEqual(set(alokasaun_scope(self.users[roles.KOORD_POSTU])), {a1, a3})
		self.assertEqual(set(alokasaun_scope(self.users[roles.KOORD_MUN])), {a1, a3})
		self.assertEqual(set(alokasaun_scope(self.users[roles.KOORD_SUKU])), {a3})
		self.assertEqual(set(alokasaun_scope(self.users[roles.SEKRETARIA])), {a1, a2, a3})

	def test_can_aloka(self):
		self.assertTrue(can_aloka(self.users[roles.SEKRETARIA], 'Suku'))
		self.assertTrue(can_aloka(self.users[roles.PRES_DEP], 'Departamentu', self.dep.pk))
		self.assertFalse(can_aloka(self.users[roles.PRES_DEP], 'Departamentu', self.dep2.pk))
		self.assertFalse(can_aloka(self.users[roles.PRES_DEP], 'Nasional'))
		self.assertFalse(can_aloka(self.users[roles.KOORD_MUN], 'Suku'))


class PermissionTests(BaseData):
	def status(self, role, name, *args):
		self.login(role)
		return self.client.get(reverse(name, args=args)).status_code

	def test_semua_login_redirect(self):
		self.assertEqual(self.client.get(reverse('membro-list')).status_code, 302)

	def test_halaman_utama_hotu_loke(self):
		for role in roles.MEMBRO_ROLES:
			for name in ('home', 'membro-list', 'report-dash', 'report-chart', 'notif-list', 'struktura-painel'):
				self.assertEqual(self.status(role, name), 200, (role, name))
			for slug in ('nasional', 'departamentu', 'munisipiu', 'postu', 'suku', 'aldeia', 'organizasaun'):
				self.assertEqual(self.status(role, 'struktura-list', slug), 200, (role, slug))

	def test_presidente_partidu_rekap_deit(self):
		for name in ('home', 'report-dash', 'report-chart', 'notif-list', 'struktura-painel', 'anunsiu-list', 'eventu-list', 'user-audit'):
			self.assertEqual(self.status(roles.PRESIDENTE, name), 200, name)
		for name in ('membro-list', 'membro-add', 'aprovasaun-list', 'report-rekursu', 'report-kualidade', 'report-aniversariu',
				'membro-kartaun-hotu', 'membro-import', 'historia-list', 'membro-hamutuk'):
			self.assertEqual(self.status(roles.PRESIDENTE, name), 403, name)
		self.assertEqual(self.status(roles.PRESIDENTE, 'struktura-list', 'nasional'), 403)

	def test_admin_halaman(self):
		for name, args in [('home', ()), ('user-list', ()), ('user-add', ()), ('historia-list', ()),
				('master-list', ('munisipiu',)), ('master-list', ('postu',)), ('master-list', ('suku',)),
				('master-list', ('aldeia',)), ('master-list', ('departamentu',)), ('master-list', ('organizasaun',)),
				('master-add', ('suku',)), ('master-add', ('aldeia',))]:
			self.assertEqual(self.status(roles.ADMIN, name, *args), 200, (name, args))

	def test_admin_la_bele_hare_membru(self):
		self.assertEqual(self.status(roles.ADMIN, 'membro-list'), 403)

	def test_non_admin_la_bele_master_user(self):
		for role in roles.VIEW_ROLES:
			self.assertEqual(self.status(role, 'user-list'), 403, role)
			self.assertEqual(self.status(role, 'master-list', 'suku'), 403, role)

	def test_input_deit_ba_peran_input(self):
		for role in roles.VIEW_ROLES:
			esperadu = 200 if role in roles.INPUT_ROLES else 403
			self.assertEqual(self.status(role, 'membro-add'), esperadu, role)

	def test_aprovasaun_deit_presidente(self):
		for role in roles.VIEW_ROLES:
			esperadu = 200 if role in roles.APROVA_ROLES else 403
			self.assertEqual(self.status(role, 'aprovasaun-list'), esperadu, role)

	def test_membru_iha_area_seluk_404(self):
		self.login(roles.KOORD_SUKU)
		self.assertEqual(self.client.get(reverse('membro-detail', args=[self.m2.hashed])).status_code, 404)
		self.assertEqual(self.client.get(reverse('membro-detail', args=[self.m1.hashed])).status_code, 200)

	def test_export_csv_deit_sekretaria(self):
		self.login(roles.SEKR_ORG)                                   # sekretaria orgaun: deit membru orgaun rasik
		r = self.client.get(reverse('membro-list') + '?export=csv')
		self.assertEqual(r.status_code, 200)
		body = r.content.decode('utf-8')
		self.assertIn('Joao Silva', body)
		self.assertNotIn('Maria Costa', body)
		self.login(roles.SEKRETARIA)
		body = self.client.get(reverse('membro-list') + '?export=csv').content.decode('utf-8')
		self.assertIn('Joao Silva', body)
		self.assertIn('Maria Costa', body)
		for role in roles.VIEW_ROLES:                                 # peran seluk la bele esporta
			if role in roles.EXPORT_ROLES:
				continue
			self.login(role)
			self.assertNotEqual(self.client.get(reverse('membro-list') + '?export=csv').get('Content-Type', ''), 'text/csv; charset=utf-8', role)


class MembroFlowTests(BaseData):
	def dados(self, **extra):
		d = {
			'nome': 'Pedro Novo', 'sex': 'Mane', 'date_of_birth': '1995-05-05', 'nu_eleitoral': 'e-9999',
			'municipality': self.mun1.pk, 'post': self.post1.pk, 'village': self.vil1.pk, 'aldeia': self.ald1.pk,
			'organizasaun': self.org.pk, 'status': 'Ativu',
		}
		d.update(extra)
		return d

	def test_sekretaria_input_lalos_ba_pendente_no_notifika_presidente_orgaun(self):
		self.login(roles.SEKRETARIA)
		r = self.client.post(reverse('membro-add'), self.dados())
		self.assertEqual(r.status_code, 302, getattr(r, 'context', None) and r.context['form'].errors)
		m = Membro.objects.get(nu_eleitoral='E-9999')
		self.assertEqual(m.aprovasaun, 'Pendente')
		self.assertEqual(m.user, self.users[roles.SEKRETARIA])
		self.assertEqual(self.users[roles.PRES_ORG].notifikasaun.count(), 1)         # Presidente orgaun mak aprova
		self.assertEqual(self.users[roles.PRESIDENTE].notifikasaun.count(), 0)       # Presidente partidu la hetan (rekap deit)
		self.assertEqual(self.users[roles.SEKRETARIA].notifikasaun.count(), 0)

	def test_orgaun_obrigatóriu(self):
		self.login(roles.SEKRETARIA)
		d = self.dados()
		d.pop('organizasaun')
		r = self.client.post(reverse('membro-add'), d)
		self.assertEqual(r.status_code, 200)
		self.assertIn('organizasaun', r.context['form'].errors)
		self.assertFalse(Membro.objects.filter(nu_eleitoral='E-9999').exists())

	def test_nu_eleitoral_duplikadu_la_bele(self):
		self.login(roles.SEKRETARIA)
		r = self.client.post(reverse('membro-add'), self.dados(nu_eleitoral='e-0001'))
		self.assertEqual(r.status_code, 200)
		self.assertIn('nu_eleitoral', r.context['form'].errors)

	def test_koord_suku_la_bele_input_iha_suku_seluk(self):
		self.login(roles.KOORD_SUKU)
		# aldeia husi suku seluk: rejeita
		r = self.client.post(reverse('membro-add'), self.dados(
			municipality=self.mun2.pk, post=self.post2.pk, village=self.vil2.pk, aldeia=self.ald2.pk))
		self.assertEqual(r.status_code, 200)
		self.assertIn('aldeia', r.context['form'].errors)
		self.assertFalse(Membro.objects.filter(nu_eleitoral='E-9999').exists())
		# aldeia loos, maibé munisipiu/suku manipula: field kunci ho valór husi scope
		r = self.client.post(reverse('membro-add'), self.dados(
			municipality=self.mun2.pk, post=self.post2.pk, village=self.vil2.pk, aldeia=self.ald1.pk))
		self.assertEqual(r.status_code, 302)
		m = Membro.objects.get(nu_eleitoral='E-9999')
		self.assertEqual((m.municipality, m.post, m.village), (self.mun1, self.post1, self.vil1))

	def test_alamat_la_konsistente(self):
		self.login(roles.SEKRETARIA)
		r = self.client.post(reverse('membro-add'), self.dados(aldeia=self.ald2.pk))
		self.assertEqual(r.status_code, 200)
		self.assertIn('aldeia', r.context['form'].errors)

	def test_presidente_orgaun_aprova_no_rejeita(self):
		m = self.buat('Pendente Um', 'E-5001', self.mun1, self.post1, self.vil1, self.ald1, org=self.org, aprovasaun='Pendente')
		self.login(roles.PRES_ORG)
		self.client.post(reverse('aprovasaun-aprova', args=[m.hashed]))
		m.refresh_from_db()
		self.assertEqual(m.aprovasaun, 'Aprovadu')
		m2 = self.buat('Pendente Dois', 'E-5002', self.mun1, self.post1, self.vil1, self.ald1, org=self.org, aprovasaun='Pendente')
		self.client.post(reverse('aprovasaun-rejeita', args=[m2.hashed]), {'razaun': 'Dadus la kompletu'})
		m2.refresh_from_db()
		self.assertEqual(m2.aprovasaun, 'Rejeitadu')

	def test_peran_seluk_la_bele_aprova(self):
		m = self.buat('Pendente Um', 'E-5001', self.mun1, self.post1, self.vil1, self.ald1, org=self.org, aprovasaun='Pendente')
		for role in (roles.SEKRETARIA, roles.PRESIDENTE, roles.SEKR_ORG, roles.VICE_ORG, roles.KOORD_ORG, roles.KOORD_SUKU, roles.ADMIN):
			self.login(role)
			self.assertEqual(self.client.post(reverse('aprovasaun-aprova', args=[m.hashed])).status_code, 403, role)
		m.refresh_from_db()
		self.assertEqual(m.aprovasaun, 'Pendente')

	def test_edita_fila_ba_pendente(self):
		self.login(roles.KOORD_SUKU)
		r = self.client.post(reverse('membro-update', args=[self.m1.hashed]), self.dados(nome='Joao Silva Editadu', nu_eleitoral='E-0001'))
		self.assertEqual(r.status_code, 302)
		self.m1.refresh_from_db()
		self.assertEqual(self.m1.aprovasaun, 'Pendente')
		self.assertEqual(self.m1.nome, 'Joao Silva Editadu')


class AlokasaunTests(BaseData):
	def dados(self, membro, nivel, pozisaun, **extra):
		d = {'membro': membro.pk, 'nivel': nivel, 'pozisaun': pozisaun, 'data_hahu': '2026-01-01', 'ativu': 'Sim'}
		d.update(extra)
		return d

	def test_presidente_nasional(self):
		self.login(roles.SEKRETARIA)
		r = self.client.post(reverse('alokasaun-add'), self.dados(self.m1, 'Nasional', 'Presidente'))
		self.assertEqual(r.status_code, 302, getattr(r, 'context', None) and r.context['form'].errors)
		self.assertTrue(Alokasaun.objects.filter(nivel='Nasional', pozisaun='Presidente', membro=self.m1).exists())

	def test_pozisaun_unik_iha_unidade(self):
		self.login(roles.SEKRETARIA)
		self.client.post(reverse('alokasaun-add'), self.dados(self.m1, 'Nasional', 'Vice 1'))
		r = self.client.post(reverse('alokasaun-add'), self.dados(self.m2, 'Nasional', 'Vice 1'))
		self.assertEqual(r.status_code, 200)
		self.assertEqual(Alokasaun.objects.filter(nivel='Nasional', pozisaun='Vice 1').count(), 1)

	def test_membru_bele_barak(self):
		self.login(roles.SEKRETARIA)
		self.client.post(reverse('alokasaun-add'), self.dados(self.m1, 'Nasional', 'Membru'))
		r = self.client.post(reverse('alokasaun-add'), self.dados(self.m2, 'Nasional', 'Membru'))
		self.assertEqual(r.status_code, 302)
		self.assertEqual(Alokasaun.objects.filter(nivel='Nasional', pozisaun='Membru').count(), 2)

	def test_pozisaun_la_existe_iha_nivel(self):
		self.login(roles.SEKRETARIA)
		r = self.client.post(reverse('alokasaun-add'), self.dados(self.m1, 'Departamentu', 'Sekretaria', departamentu=self.dep.pk))
		self.assertEqual(r.status_code, 200)
		self.assertIn('pozisaun', r.context['form'].errors)

	def test_departamentu_pozisaun(self):
		self.login(roles.SEKRETARIA)
		for poz in ('Presidente Departamentu', 'Koordenador', 'Vice 1', 'Vice 4', 'Membru'):
			r = self.client.post(reverse('alokasaun-add'), self.dados(self.m1, 'Departamentu', poz, departamentu=self.dep.pk))
			self.assertEqual(r.status_code, 302, (poz, getattr(r, 'context', None) and r.context['form'].errors))

	def test_presidente_departamentu_deit_nia_departamentu(self):
		self.login(roles.PRES_DEP)
		r = self.client.post(reverse('alokasaun-add'), self.dados(self.m1, 'Departamentu', 'Koordenador', departamentu=self.dep.pk))
		self.assertEqual(r.status_code, 302)
		r = self.client.post(reverse('alokasaun-add'), self.dados(self.m1, 'Departamentu', 'Koordenador', departamentu=self.dep2.pk))
		self.assertEqual(r.status_code, 200)
		r = self.client.post(reverse('alokasaun-add'), self.dados(self.m1, 'Nasional', 'Presidente'))
		self.assertEqual(r.status_code, 200)
		self.assertFalse(Alokasaun.objects.filter(nivel='Nasional').exists())

	def test_presidente_departamentu_la_bele_edita_departamentu_seluk(self):
		a = Alokasaun.objects.create(membro=self.m1, nivel='Departamentu', pozisaun='Membru', departamentu=self.dep2, data_hahu=datetime.date(2026, 1, 1))
		self.login(roles.PRES_DEP)
		self.assertEqual(self.client.get(reverse('alokasaun-update', args=[a.pk])).status_code, 403)
		self.assertEqual(self.client.post(reverse('alokasaun-del', args=[a.pk])).status_code, 403)
		self.assertTrue(Alokasaun.objects.filter(pk=a.pk).exists())

	def test_koord_mun_la_bele_aloka(self):
		self.login(roles.KOORD_MUN)
		self.assertEqual(self.client.get(reverse('alokasaun-add')).status_code, 403)

	def test_postu_alokasaun(self):
		self.login(roles.SEKRETARIA)
		r = self.client.post(reverse('alokasaun-add'), self.dados(self.m2, 'Postu', 'Koordenador',
			municipality=self.mun1.pk, post=self.post1.pk))
		self.assertEqual(r.status_code, 200)  # membru la hela iha postu ne'e
		self.assertIn('membro', r.context['form'].errors)
		r = self.client.post(reverse('alokasaun-add'), self.dados(self.m1, 'Postu', 'Koordenador',
			municipality=self.mun1.pk, post=self.post1.pk))
		self.assertEqual(r.status_code, 302, getattr(r, 'context', None) and r.context['form'].errors)
		a = Alokasaun.objects.get(nivel='Postu')
		self.assertEqual(a.post, self.post1)
		self.assertIsNone(a.municipality_id)

	def test_membru_tenke_hela_iha_suku(self):
		self.login(roles.SEKRETARIA)
		r = self.client.post(reverse('alokasaun-add'), self.dados(self.m2, 'Suku', 'Koordenador',
			municipality=self.mun1.pk, post=self.post1.pk, village=self.vil1.pk))
		self.assertEqual(r.status_code, 200)
		self.assertIn('membro', r.context['form'].errors)
		r = self.client.post(reverse('alokasaun-add'), self.dados(self.m1, 'Suku', 'Koordenador',
			municipality=self.mun1.pk, post=self.post1.pk, village=self.vil1.pk))
		self.assertEqual(r.status_code, 302)

	def test_aldeia_no_edita(self):
		self.login(roles.SEKRETARIA)
		r = self.client.post(reverse('alokasaun-add'), self.dados(self.m1, 'Aldeia', 'Sekretaria',
			municipality=self.mun1.pk, post=self.post1.pk, village=self.vil1.pk, aldeia=self.ald1.pk))
		self.assertEqual(r.status_code, 302)
		a = Alokasaun.objects.get(nivel='Aldeia')
		self.assertIsNone(a.village_id)
		self.assertEqual(self.client.get(reverse('alokasaun-update', args=[a.pk])).status_code, 200)

	def test_membru_pendente_la_bele_hetan_pozisaun(self):
		p = self.buat('Pendente', 'E-7000', self.mun1, self.post1, self.vil1, self.ald1, aprovasaun='Pendente')
		self.login(roles.SEKRETARIA)
		r = self.client.post(reverse('alokasaun-add'), self.dados(p, 'Nasional', 'Membru'))
		self.assertEqual(r.status_code, 200)
		self.assertIn('membro', r.context['form'].errors)

	def test_search_membru(self):
		self.login(roles.SEKRETARIA)
		r = self.client.get(reverse('membro-search'), {'q': 'joao'})
		self.assertContains(r, 'Joao Silva')
		self.assertNotContains(r, 'Maria')


class PainelTests(BaseData):
	def test_painel_total(self):
		Alokasaun.objects.create(membro=self.m1, nivel='Nasional', pozisaun='Presidente', data_hahu=datetime.date(2026, 1, 1))
		Alokasaun.objects.create(membro=self.m1, nivel='Suku', pozisaun='Koordenador', village=self.vil1, data_hahu=datetime.date(2026, 1, 1))
		Alokasaun.objects.create(membro=self.m2, nivel='Aldeia', pozisaun='Membru', aldeia=self.ald2, data_hahu=datetime.date(2026, 1, 1))
		self.login(roles.SEKRETARIA)
		r = self.client.get(reverse('struktura-painel'))
		self.assertEqual(r.status_code, 200)
		self.assertEqual(r.context['total_org'], 1)   # m1 iha organizasaun
		self.assertEqual(r.context['total_str'], 2)   # m1 no m2 (membru diferente)
		self.assertEqual(r.context['total_membru'], 2)
		por = {s['slug']: s['total'] for s in r.context['struktura']}
		self.assertEqual((por['nasional'], por['suku'], por['aldeia'], por['postu']), (1, 1, 1, 0))
		self.assertContains(r, 'Organizasaun Juventude')

	def test_painel_koord_area(self):
		Alokasaun.objects.create(membro=self.m2, nivel='Suku', pozisaun='Koordenador', village=self.vil2, data_hahu=datetime.date(2026, 1, 1))
		self.login(roles.KOORD_SUKU)
		r = self.client.get(reverse('struktura-painel'))
		self.assertEqual(r.context['total_str'], 0)
		self.assertEqual(r.context['total_membru'], 1)


class AjaxTests(BaseData):
	def test_chain(self):
		self.login(roles.SEKRETARIA)
		self.assertContains(self.client.get(reverse('ajax_load_posts'), {'municipality': self.mun1.pk}), 'Dom Aleixo')
		self.assertContains(self.client.get(reverse('ajax_load_villages'), {'post': self.post1.pk}), 'Comoro')
		self.assertContains(self.client.get(reverse('ajax_load_aldeias'), {'village': self.vil1.pk}), 'Aldeia A')
		self.assertNotContains(self.client.get(reverse('ajax_load_aldeias'), {'village': self.vil1.pk}), 'Aldeia B')


class ReportTests(BaseData):
	def test_api_hanesan_scope(self):
		self.login(roles.KOORD_MUN)
		d = self.client.get(reverse('api-gender')).json()
		self.assertEqual(d['obj'], [1])
		self.login(roles.SEKRETARIA)
		d = self.client.get(reverse('api-gender')).json()
		self.assertEqual(sum(d['obj']), 2)
		for name in ('api-age', 'api-hakbit', 'api-munisipiu', 'api-organizasaun', 'api-marital', 'api-status', 'api-aprovasaun', 'api-postu', 'api-suku', 'api-aldeia'):
			self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

	def test_api_mapa_munisipiu(self):
		self.mun1.hckey, self.mun2.hckey = 'tl-DL', 'tl-bc'
		self.mun1.save(); self.mun2.save()
		self.login(roles.SEKRETARIA)
		d = dict(map(tuple, self.client.get(reverse('api-mapa-munisipiu')).json()))
		self.assertEqual(d, {'tl-dl': 1, 'tl-bc': 1})
		self.login(roles.KOORD_MUN)  # hare munisipiu rasik deit
		d = dict(map(tuple, self.client.get(reverse('api-mapa-munisipiu')).json()))
		self.assertEqual(d, {'tl-dl': 1, 'tl-bc': 0})

	def test_api_admin_proibidu(self):
		self.login(roles.ADMIN)
		self.assertEqual(self.client.get(reverse('api-gender')).status_code, 403)

	def test_relatoriu_departamentu_la_duplika(self):
		for poz in ('Membru', 'Koordenador'):
			Alokasaun.objects.create(membro=self.m1, nivel='Departamentu', pozisaun=poz, departamentu=self.dep, data_hahu=datetime.date(2026, 1, 1))
		self.login(roles.KOORD_DEP)
		self.assertEqual(self.client.get(reverse('report-dash')).context['tot']['total'], 1)
		d = self.client.get(reverse('api-gender')).json()
		self.assertEqual(d['obj'], [1])


class NomeasaunTests(BaseData):
	"""Despacho (PDF), xavi, terminasaun no login opsionál iha pozisaun."""
	PDF = b'%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF'

	def setUp(self):
		super().setUp()
		import tempfile
		from django.test import override_settings
		self._tmp = tempfile.mkdtemp()
		self._ov = override_settings(PRIVATE_MEDIA_ROOT=self._tmp)
		self._ov.enable()
		self.addCleanup(self._ov.disable)
		self.addCleanup(__import__('shutil').rmtree, self._tmp, True)

	def pdf(self, nama='d.pdf', isi=None):
		from django.core.files.uploadedfile import SimpleUploadedFile
		return SimpleUploadedFile(nama, isi or self.PDF, content_type='application/pdf')

	def dados(self, **extra):
		d = {'membro': self.m1.pk, 'nivel': 'Nasional', 'pozisaun': 'Vice 1', 'data_hahu': '2026-01-01', 'ativu': 'Sim',
			'disp_number': 'DSP-01/2026'}
		d.update(extra)
		return d

	def kria(self, **extra):
		self.login(roles.SEKRETARIA)
		r = self.client.post(reverse('alokasaun-add'), self.dados(file=self.pdf(), **extra))
		self.assertEqual(r.status_code, 302, getattr(r, 'context', None) and r.context['form'].errors)
		return Alokasaun.objects.get(nivel='Nasional', pozisaun='Vice 1')

	def test_despacho_rai_no_hare(self):
		a = self.kria()
		self.assertEqual(a.disp_number, 'DSP-01/2026')
		r = self.client.get(reverse('alokasaun-pdf', args=[a.pk]))
		self.assertEqual(r.status_code, 200)
		self.assertEqual(r['Content-Type'], 'application/pdf')
		self.assertIn('no-store', r['Cache-Control'])
		self.assertEqual(self.client.get(reverse('alokasaun-detail', args=[a.pk])).status_code, 200)

	def test_file_la_pdf_tolak(self):
		self.login(roles.SEKRETARIA)
		r = self.client.post(reverse('alokasaun-add'), self.dados(file=self.pdf('x.pdf', b'MZ\x90 bukan pdf')))
		self.assertEqual(r.status_code, 200)
		self.assertIn('file', r.context['form'].errors)
		self.assertFalse(Alokasaun.objects.exists())

	def test_pdf_la_publiku_no_presiza_login(self):
		a = self.kria()
		self.client.logout()
		self.assertEqual(self.client.get(reverse('alokasaun-pdf', args=[a.pk])).status_code, 302)

	def test_xavi_bloku_edita_no_hamoos(self):
		a = self.kria()
		self.client.post(reverse('alokasaun-xavi', args=[a.pk]))
		a.refresh_from_db()
		self.assertTrue(a.is_confirm)
		self.client.post(reverse('alokasaun-del', args=[a.pk]))
		self.assertTrue(Alokasaun.objects.filter(pk=a.pk).exists())
		r = self.client.get(reverse('alokasaun-update', args=[a.pk]))
		self.assertEqual(r.status_code, 302)
		self.client.post(reverse('alokasaun-xavi', args=[a.pk]))        # loke fali
		self.client.post(reverse('alokasaun-del', args=[a.pk]))
		self.assertFalse(Alokasaun.objects.filter(pk=a.pk).exists())

	def test_termina_ho_razaun(self):
		a = self.kria()
		r = self.client.post(reverse('alokasaun-termina', args=[a.pk]), {'data_termina': '2026-06-01', 'reason': 'Renuncia'})
		self.assertEqual(r.status_code, 302)
		a.refresh_from_db()
		self.assertEqual((a.ativu, a.reason, str(a.data_termina)), ('Lae', 'Renuncia', '2026-06-01'))
		r = self.client.post(reverse('alokasaun-termina', args=[a.pk]), {'data_termina': '2025-01-01', 'reason': 'x'})
		self.assertEqual(r.status_code, 302)        # termina ona: la altera fali

	def test_termina_data_molok_hahu_tolak(self):
		a = self.kria()
		r = self.client.post(reverse('alokasaun-termina', args=[a.pk]), {'data_termina': '2025-01-01', 'reason': 'x'})
		self.assertEqual(r.status_code, 200)
		self.assertIn('data_termina', r.context['form'].errors)

	def test_login_opsionál_departamentu(self):
		from user.models import UserScope
		self.login(roles.SEKRETARIA)
		r = self.client.post(reverse('alokasaun-add'), self.dados(nivel='Departamentu', pozisaun='Koordenador',
			departamentu=self.dep.pk, kria_login='on'))
		self.assertEqual(r.status_code, 200)
		self.assertIn('Password', r.content.decode())
		self.assertTrue(UserScope.objects.filter(membro=self.m1).exists())

	def test_la_kria_login_se_la_hili(self):
		from user.models import UserScope
		self.login(roles.SEKRETARIA)
		r = self.client.post(reverse('alokasaun-add'), self.dados(nivel='Departamentu', pozisaun='Koordenador', departamentu=self.dep.pk))
		self.assertEqual(r.status_code, 302)
		self.assertFalse(UserScope.objects.filter(membro=self.m1).exists())

	def test_login_nasionál_la_kria_husi_pozisaun(self):
		from user.models import UserScope
		self.login(roles.SEKRETARIA)
		r = self.client.post(reverse('alokasaun-add'), self.dados(pozisaun='Presidente', kria_login='on'))
		self.assertEqual(r.status_code, 302)
		self.assertFalse(UserScope.objects.filter(membro=self.m1).exists())

	def test_pres_dep_la_bele_xavi_departamentu_seluk(self):
		a = Alokasaun.objects.create(membro=self.m1, nivel='Departamentu', pozisaun='Membru', departamentu=self.dep2, data_hahu=datetime.date(2026, 1, 1))
		self.login(roles.PRES_DEP)
		self.assertEqual(self.client.post(reverse('alokasaun-xavi', args=[a.pk])).status_code, 403)
		self.assertEqual(self.client.get(reverse('alokasaun-termina', args=[a.pk])).status_code, 403)


class TerminaTombolTests(BaseData):
	def test_tombol_termina_depois_xavi_no_antes(self):
		self.login(roles.SEKRETARIA)
		a = Alokasaun.objects.create(membro=self.m1, nivel='Nasional', pozisaun='Vice 1', data_hahu=datetime.date(2026, 1, 1), is_confirm=True)
		html = self.client.get(reverse('struktura-list', args=['nasional'])).content.decode()
		self.assertIn(reverse('alokasaun-termina', args=[a.pk]), html)
		self.assertIn(reverse('alokasaun-detail', args=[a.pk]), html)
		b = Alokasaun.objects.create(membro=self.m2, nivel='Nasional', pozisaun='Vice 2', data_hahu=datetime.date(2026, 1, 1))
		html = self.client.get(reverse('struktura-list', args=['nasional'])).content.decode()
		self.assertIn(reverse('alokasaun-termina', args=[b.pk]), html)          # Termina mós bele antes xavi
