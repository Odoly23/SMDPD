"""Matriz permisaun ba modelu peran foun:
Presidente partidu = rekap deit; Presidente Orgaun = aprova; Sekretaria Orgaun/Nasionál = input no esporta."""
from django.urls import reverse
from config import roles
from config.tests import BaseData
from membro.models import Alokasaun, Membro
from notif.models import Notifikasaun


class PresidentePartiduTests(BaseData):
	def test_rekap_loos(self):
		self.login(roles.PRESIDENTE)
		for nome in ('home', 'struktura-painel', 'anunsiu-list', 'eventu-list', 'kuota-rezumu'):
			self.assertEqual(self.client.get(reverse(nome)).status_code, 200, nome)

	def test_nivel_membru_la_bele(self):
		self.login(roles.PRESIDENTE)
		for nome, args in (('membro-list', []), ('membro-add', []), ('membro-import', []), ('aprovasaun-list', []),
				('membro-detail', [self.m1.hashed]), ('membro-kartaun', [self.m1.hashed]), ('membro-kartaun-hotu', []),
				('kuota-list', []), ('struktura-list', ['organizasaun'])):
			self.assertEqual(self.client.get(reverse(nome, args=args)).status_code, 403, nome)

	def test_la_bele_aprova_no_hamoos(self):
		pend = self.buat('Pend', 'E-9', self.mun1, self.post1, self.vil1, self.ald1, org=self.org, aprovasaun='Pendente')
		self.login(roles.PRESIDENTE)
		self.assertEqual(self.client.post(reverse('aprovasaun-aprova', args=[pend.hashed])).status_code, 403)
		self.assertEqual(self.client.post(reverse('membro-del', args=[self.m1.hashed])).status_code, 403)
		pend.refresh_from_db()
		self.assertEqual(pend.aprovasaun, 'Pendente')

	def test_menu_limitadu_no_klase_rekap(self):
		self.login(roles.PRESIDENTE)
		r = self.client.get(reverse('home'))
		self.assertContains(r, 'rekap-deit')
		self.assertNotContains(r, reverse('aprovasaun-list'))
		self.assertNotContains(r, reverse('membro-add'))
		self.login(roles.SEKRETARIA)
		self.assertNotContains(self.client.get(reverse('home')), 'rekap-deit')


class AprovasaunOrgaunTests(BaseData):
	def setUp(self):
		self.pend = self.buat('Pend', 'E-9', self.mun1, self.post1, self.vil1, self.ald1, org=self.org, aprovasaun='Pendente')
		self.pend2 = self.buat('Pend2', 'E-8', self.mun1, self.post1, self.vil1, self.ald1, org=self.org2, aprovasaun='Pendente')
		self.pend0 = self.buat('Pend0', 'E-7', self.mun1, self.post1, self.vil1, self.ald1, aprovasaun='Pendente')

	def test_pres_orgaun_aprova_orgaun_rasik_deit(self):
		self.login(roles.PRES_ORG)
		self.assertEqual(self.client.post(reverse('aprovasaun-aprova', args=[self.pend.hashed])).status_code, 302)
		self.pend.refresh_from_db()
		self.assertEqual(self.pend.aprovasaun, 'Aprovadu')
		for m in (self.pend2, self.pend0):
			self.assertEqual(self.client.post(reverse('aprovasaun-aprova', args=[m.hashed])).status_code, 404)
			m.refresh_from_db()
			self.assertEqual(m.aprovasaun, 'Pendente')

	def test_peran_seluk_la_bele_aprova(self):
		for role in (roles.PRESIDENTE, roles.SEKRETARIA, roles.SEKR_ORG, roles.VICE_ORG, roles.KOORD_ORG, roles.KOORD_MUN, roles.ADMIN):
			self.login(role)
			self.assertEqual(self.client.post(reverse('aprovasaun-aprova', args=[self.pend.hashed])).status_code, 403, role)

	def test_notifikasaun_ba_pres_orgaun_ne_ebe_loos(self):
		self.login(roles.SEKR_ORG)
		antes = Notifikasaun.objects.count()
		r = self.client.post(reverse('membro-add'), {
			'nome': 'Foun', 'sex': 'Feto', 'date_of_birth': '1990-01-01', 'nu_eleitoral': 'E-0006',
			'municipality': self.mun1.pk, 'post': self.post1.pk, 'village': self.vil1.pk, 'aldeia': self.ald1.pk,
			'status': 'Ativu', 'organizasaun': self.org.pk})
		self.assertEqual(r.status_code, 302, getattr(r, 'context', None) and r.context['form'].errors)
		self.assertEqual(self.users[roles.PRES_ORG].notifikasaun.count(), 1)
		self.assertEqual(self.users[roles.PRESIDENTE].notifikasaun.count(), 0)
		self.assertGreater(Notifikasaun.objects.count(), antes)

	def test_orgaun_obrigatoriu_iha_form(self):
		self.login(roles.SEKRETARIA)
		r = self.client.post(reverse('membro-add'), {
			'nome': 'Foun', 'sex': 'Feto', 'date_of_birth': '1990-01-01', 'nu_eleitoral': 'E-0006',
			'municipality': self.mun1.pk, 'post': self.post1.pk, 'village': self.vil1.pk, 'aldeia': self.ald1.pk, 'status': 'Ativu'})
		self.assertEqual(r.status_code, 200)
		self.assertIn('organizasaun', r.context['form'].errors)
		self.assertFalse(Membro.objects.filter(nu_eleitoral='E-0006').exists())


class EsportaTests(BaseData):
	def test_deit_sekretaria_esporta_no_cetak(self):
		for role in EXPORT:
			self.login(role)
			self.assertEqual(self.client.get(reverse('membro-kartaun-hotu')).status_code, 200, role)
			self.assertEqual(self.client.get(reverse('membro-list'), {'export': 'csv'}).status_code, 200, role)
		for role in (roles.PRES_ORG, roles.VICE_ORG, roles.KOORD_ORG, roles.KOORD_MUN, roles.KOORD_SUKU, roles.PRES_DEP):
			self.login(role)
			self.assertEqual(self.client.get(reverse('membro-kartaun-hotu')).status_code, 403, role)
			self.assertEqual(self.client.get(reverse('membro-list'), {'export': 'csv'}).status_code, 403, role)


EXPORT = (roles.SEKRETARIA, roles.SEKR_ORG)


class SeedDemoTests(BaseData):
	def test_demo_kria_no_hamoos_la_afeta_data_loloos(self):
		from io import StringIO
		from django.core.management import call_command
		from django.core.management.base import CommandError
		antes = Membro.objects.count()
		call_command('seed_demo', '--total', '40', stdout=StringIO())
		demo = Membro.objects.filter(nu_eleitoral__startswith='DEMO-')
		self.assertEqual(demo.count(), 40)
		self.assertFalse(demo.filter(hashed__isnull=True).exists())
		self.assertFalse(demo.filter(organizasaun__isnull=True).exists())
		self.assertTrue(Alokasaun.objects.filter(membro__in=demo, nivel='Nasional', pozisaun='Presidente').exists())
		with self.assertRaises(CommandError):
			call_command('seed_demo', stdout=StringIO())
		call_command('seed_demo', '--hamoos', stdout=StringIO())
		self.assertEqual(Membro.objects.count(), antes)
		self.assertFalse(Alokasaun.objects.filter(membro__nu_eleitoral__startswith='DEMO-').exists())
