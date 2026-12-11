import datetime
from django.urls import reverse
from django.utils import timezone
from config import roles
from config.tests import BaseData
from custom.models import Departamentu
from main.views import MODAL_MAKS_DEP, MODAL_MAKS_LIDER
from membro.models import Alokasaun

HOJE = datetime.date(2024, 1, 1)


class PainelTests(BaseData):
	@classmethod
	def setUpTestData(cls):
		super().setUpTestData()
		cls.m3 = cls.buat('Ana Feto', 'E-0003', cls.mun1, cls.post1, cls.vil1, cls.ald1, sex='Feto')
		cls.m3.data_hakbit = datetime.date(timezone.now().year, 2, 1)
		cls.m3.save()
		Alokasaun.objects.create(membro=cls.m1, nivel='Departamentu', pozisaun='Presidente Departamentu', departamentu=cls.dep, ativu='Sim', data_hahu=HOJE)
		Alokasaun.objects.create(membro=cls.m1, nivel='Nasional', pozisaun='Presidente', ativu='Sim', data_hahu=HOJE)
		Alokasaun.objects.create(membro=cls.m2, nivel='Organizasaun', pozisaun='Presidente', organizasaun=cls.org, ativu='Sim', data_hahu=HOJE)
		Alokasaun.objects.create(membro=cls.m3, nivel='Departamentu', pozisaun='Membru', departamentu=cls.dep_org, ativu='Sim', data_hahu=HOJE)

	def home(self, role, **params):
		self.login(role)
		r = self.client.get(reverse('home'), params)
		self.assertEqual(r.status_code, 200)
		return r

	def test_presidente_hare_entidade_hotu(self):
		r = self.home(roles.SEKRETARIA)
		self.assertEqual([e['naran'] for e in r.context['entidades']], ['PLP Nasionál', 'Organizasaun Feto', 'Organizasaun Juventude'])
		self.assertEqual(r.context['entidades'][0]['total'], 3)
		self.assertEqual(r.context['entidades'][0]['lider'], 'Joao Silva')
		self.assertEqual(r.context['titulu_area'], 'Munisipiu')
		self.assertContains(r, 'Liafuan xave')
		self.assertNotContains(r, 'Asuntu')

	def test_grafik_mane_feto_tuir_munisipiu(self):
		r = self.home(roles.SEKRETARIA)
		c = r.context
		d = dict(zip(c['grafik_label'], zip(c['grafik_mane'], c['grafik_feto'])))
		self.assertEqual(d['Dili'], (1, 1))
		self.assertEqual(d['Baucau'], (1, 0))
		self.assertEqual(c['tinan'], timezone.now().year)

	def test_grafik_foun_deit_tinan_ne(self):
		r = self.home(roles.SEKRETARIA, mode='foun')
		c = r.context
		self.assertEqual((sum(c['grafik_mane']), sum(c['grafik_feto'])), (0, 1))
		r = self.home(roles.SEKRETARIA, mode='foun', tinan=timezone.now().year - 1)
		self.assertEqual((sum(r.context['grafik_mane']), sum(r.context['grafik_feto'])), (0, 0))

	def test_tinan_la_validu_uza_tinan_ohin(self):
		r = self.home(roles.SEKRETARIA, tinan='abc')
		self.assertEqual(r.context['tinan'], timezone.now().year)
		r = self.home(roles.SEKRETARIA, tinan='1')
		self.assertEqual(r.context['tinan'], timezone.now().year)

	def test_grafik_inativu_la_konta(self):
		self.m2.status = 'Inativu'
		self.m2.save()
		c = self.home(roles.SEKRETARIA).context
		self.assertEqual(dict(zip(c['grafik_label'], c['grafik_mane']))['Baucau'], 0)

	def test_membru_laiha_area_hatudu_nota(self):
		self.m1.municipality = None
		self.m1.save()
		r = self.home(roles.SEKRETARIA)
		self.assertEqual(r.context['sen_area'], 1)
		self.assertContains(r, 'seidauk iha munisipiu')

	def test_koord_munisipiu_hare_postu_rasik(self):
		r = self.home(roles.KOORD_MUN)
		self.assertContains(r, 'DOM ALEIXO')
		self.assertNotContains(r, 'BAUCAU VILA')
		self.assertEqual(r.context['grafik_label'], ['Dom Aleixo'])
		self.assertEqual(r.context['counts']['total'], 2)

	def test_koord_postu_no_suku(self):
		r = self.home(roles.KOORD_POSTU)
		self.assertContains(r, 'COMORO')
		self.assertNotContains(r, 'BAHU')
		self.assertEqual(self.home(roles.KOORD_SUKU).context['grafik_label'], ['Aldeia A'])

	def test_koord_aldeia_grafik_ida(self):
		c = self.home(roles.KOORD_ALDEIA).context
		self.assertEqual(c['grafik_label'], ['Aldeia A'])
		self.assertEqual((c['grafik_mane'], c['grafik_feto']), ([1], [1]))

	def test_pres_departamentu_deit_nia_entidade(self):
		r = self.home(roles.PRES_DEP)           # dep nasionál (la iha orgaun)
		self.assertEqual([e['naran'] for e in r.context['entidades']], ['PLP Nasionál'])

	def test_orgaun_deit_nia_orgaun(self):
		r = self.home(roles.PRES_ORG)
		self.assertEqual([e['naran'] for e in r.context['entidades']], ['Organizasaun Juventude'])
		self.assertNotContains(r, 'Organizasaun Feto')

	def test_admin_la_iha_painel(self):
		self.login(roles.ADMIN)
		self.assertNotIn('entidades', self.client.get(reverse('home')).context)

	# ---- detallu entidade ----
	def test_entidade_nasional(self):
		self.login(roles.SEKRETARIA)
		r = self.client.get(reverse('entidade-nasional'))
		self.assertEqual(r.status_code, 200)
		self.assertContains(r, 'Joao Silva')
		self.assertEqual([x['dep'].name for x in r.context['rows']], ['Finansas', 'Informasaun'])
		self.assertEqual(r.context['rows'][0]['presidente'], 'Joao Silva')
		self.assertEqual(r.context['rows'][0]['total'], 1)

	def test_entidade_orgaun_lideransa_no_departamentu(self):
		self.login(roles.SEKRETARIA)
		r = self.client.get(reverse('entidade-orgaun', args=[self.org.hashed]))
		self.assertEqual(r.status_code, 200)
		self.assertEqual([a.membro.nome for a in r.context['lideransa']], ['Maria Costa'])
		self.assertEqual([x['dep'].pk for x in r.context['rows']], [self.dep_org.pk])
		self.assertEqual(r.context['rows'][0]['total'], 1)
		self.assertEqual(r.context['total'], 1)       # membru ho organizasaun=org deit (m1)

	def test_entidade_orgaun_seluk_404_ba_orgaun(self):
		self.login(roles.PRES_ORG)
		self.assertEqual(self.client.get(reverse('entidade-orgaun', args=[self.org.hashed])).status_code, 200)
		self.assertEqual(self.client.get(reverse('entidade-orgaun', args=[self.org2.hashed])).status_code, 404)
		self.assertEqual(self.client.get(reverse('entidade-nasional')).status_code, 404)

	def test_entidade_departamentu_deit_nia_tabela(self):
		self.login(roles.PRES_DEP)
		r = self.client.get(reverse('entidade-nasional'))
		self.assertEqual([x['dep'].name for x in r.context['rows']], ['Finansas'])
		self.assertEqual(self.client.get(reverse('entidade-orgaun', args=[self.org.hashed])).status_code, 404)

	def test_entidade_koord_suku_total_iha_área(self):
		self.login(roles.KOORD_SUKU)
		r = self.client.get(reverse('entidade-nasional'))
		self.assertEqual(r.status_code, 200)
		self.assertEqual(r.context['total'], 2)   # m1 + m3 iha suku ne'e; m2 la
		self.assertNotContains(r, 'Maria Costa')

	def test_entidade_admin_no_anonimu(self):
		self.login(roles.ADMIN)
		self.assertEqual(self.client.get(reverse('entidade-nasional')).status_code, 404)
		self.client.logout()
		self.assertEqual(self.client.get(reverse('entidade-nasional')).status_code, 302)

	def test_filtru_departamentu_iha_lista(self):
		self.login(roles.SEKRETARIA)
		r = self.client.get(reverse('membro-list') + '?departamentu=%d' % self.dep.pk)
		self.assertContains(r, 'Joao Silva')
		self.assertNotContains(r, 'Maria Costa')


class KartaunHotuTests(BaseData):
	def get(self, role, **params):
		self.login(role)
		return self.client.get(reverse('membro-kartaun-hotu'), params)

	def test_hotu_aprovadu_deit(self):
		self.buat('Pendente Sa', 'E-9100', self.mun1, self.post1, self.vil1, self.ald1, aprovasaun='Pendente')
		r = self.get(roles.SEKRETARIA)
		self.assertEqual(r.status_code, 200)
		self.assertEqual(r.context['total'], 2)
		self.assertContains(r, 'Joao Silva')
		self.assertContains(r, 'Maria Costa')
		self.assertNotContains(r, 'Pendente Sa')

	def test_tuir_peran_no_filtru(self):
		self.assertEqual(self.get(roles.KOORD_SUKU).status_code, 403)       # deit Sekretaria bele cetak/esporta
		r = self.get(roles.SEKR_ORG)
		self.assertContains(r, 'Joao Silva')
		self.assertNotContains(r, 'Maria Costa')
		r = self.get(roles.SEKRETARIA, organizasaun=self.org.pk)
		self.assertEqual(r.context['total'], 1)

	def test_folha_10_kartaun(self):
		for i in range(12):
			self.buat('Membru %d' % i, 'E-5%03d' % i, self.mun1, self.post1, self.vil1, self.ald1)
		r = self.get(roles.SEKRETARIA)
		self.assertEqual([len(f) for f in r.context['folhas']], [10, 4])

	def test_cetak_depan_no_kotuk(self):
		r = self.get(roles.SEKRETARIA, cetak=1)
		self.assertTemplateUsed(r, 'membro/kartaun_hotu_print.html')
		self.assertContains(r, 'kartaun-frente')
		r = self.get(roles.SEKRETARIA, cetak=1, sisi='kotuk')
		self.assertContains(r, 'kartaun-kotuk')
		self.assertNotContains(r, 'kartaun-frente')

	def test_admin_la_bele_no_anonimu(self):
		self.assertEqual(self.get(roles.ADMIN).status_code, 403)
		self.client.logout()
		self.assertEqual(self.client.get(reverse('membro-kartaun-hotu')).status_code, 302)

	def test_botaun_iha_lista(self):
		self.login(roles.SEKRETARIA)
		self.assertContains(self.client.get(reverse('membro-list')), reverse('membro-kartaun-hotu'))


class ModalEntidadeTests(BaseData):
	def test_entidade_simples_uza_modal(self):
		self.login(roles.SEKRETARIA)
		r = self.client.get(reverse('home'))
		self.assertContains(r, 'id="modal-entidade"')
		self.assertContains(r, 'data-modal="%s?modal=1"' % reverse('entidade-orgaun', args=[self.org.hashed]))
		self.assertTrue(all(e['modal'] for e in r.context['entidades']))

	def test_entidade_kompleksu_la_uza_modal(self):
		for i in range(MODAL_MAKS_DEP + 1):
			Departamentu.objects.create(code='D%d' % i, name='Dep %d' % i, organizasaun=self.org2)
		self.login(roles.SEKRETARIA)
		r = self.client.get(reverse('home'))
		por_naran = {e['naran']: e['modal'] for e in r.context['entidades']}
		self.assertFalse(por_naran['Organizasaun Feto'])
		self.assertTrue(por_naran['Organizasaun Juventude'])
		url = reverse('entidade-orgaun', args=[self.org2.hashed])
		self.assertNotContains(r, 'data-modal="%s?modal=1"' % url)
		self.assertContains(r, 'href="%s"' % url)

	def test_entidade_kompleksu_tanba_lideransa_barak(self):
		for i in range(MODAL_MAKS_LIDER + 1):
			m = self.buat('Lider %d' % i, 'E-7%03d' % i, self.mun1, self.post1, self.vil1, self.ald1)
			Alokasaun.objects.create(membro=m, nivel='Organizasaun', pozisaun='Koordenador', organizasaun=self.org2, ativu='Sim', data_hahu=HOJE)
		self.login(roles.SEKRETARIA)
		por_naran = {e['naran']: e['modal'] for e in self.client.get(reverse('home')).context['entidades']}
		self.assertFalse(por_naran['Organizasaun Feto'])

	def test_modac_iha_seed(self):
		from config.management.commands.seed_inisial import ORGAUN
		self.assertIn(('MODAC', 'MODAC'), ORGAUN)

	def test_fragmentu_modal_la_iha_layout(self):
		Alokasaun.objects.create(membro=self.m1, nivel='Organizasaun', pozisaun='Presidente', organizasaun=self.org, ativu='Sim', data_hahu=HOJE)
		self.login(roles.SEKRETARIA)
		r = self.client.get(reverse('entidade-orgaun', args=[self.org.hashed]) + '?modal=1')
		self.assertEqual(r.status_code, 200)
		self.assertContains(r, 'Joao Silva')
		self.assertContains(r, 'DEPARTAMENTU')
		self.assertNotContains(r, '<html')
		self.assertNotContains(r, 'topbar')

	def test_modal_tuir_peran(self):
		self.login(roles.PRES_ORG)
		self.assertEqual(self.client.get(reverse('entidade-orgaun', args=[self.org2.hashed]) + '?modal=1').status_code, 404)
		self.client.logout()
		self.assertEqual(self.client.get(reverse('entidade-nasional') + '?modal=1').status_code, 302)


import shutil, tempfile
from io import BytesIO
from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings


def _png():
	b = BytesIO()
	Image.new('RGB', (200, 240), (200, 30, 30)).save(b, 'PNG')
	return SimpleUploadedFile('foto.png', b.getvalue(), content_type='image/png')


class FotuKartaunTests(BaseData):
	@classmethod
	def setUpClass(cls):
		cls._tmp = tempfile.mkdtemp()
		cls._ov = override_settings(PRIVATE_MEDIA_ROOT=cls._tmp)
		cls._ov.enable()
		super().setUpClass()

	@classmethod
	def tearDownClass(cls):
		super().tearDownClass()
		cls._ov.disable()
		shutil.rmtree(cls._tmp, ignore_errors=True)

	def setUp(self):
		self.m1.image.save('foto.png', _png(), save=True)

	def test_kartaun_individual_ho_fotu(self):
		self.login(roles.SEKRETARIA)
		r = self.client.get(reverse('membro-kartaun', args=[self.m1.hashed]))
		self.assertContains(r, reverse('membro-fotu', args=[self.m1.hashed]))
		self.assertNotContains(r, 'seidauk iha fotu')
		f = self.client.get(reverse('membro-fotu', args=[self.m1.hashed]))
		self.assertEqual(f.status_code, 200)
		self.assertEqual(f['Content-Type'], 'image/png')
		self.assertEqual(self.client.get(reverse('membro-kartaun', args=[self.m1.hashed]) + '?cetak=1').status_code, 200)

	def test_kartaun_sein_fotu_hatudu_avizu(self):
		self.login(roles.SEKRETARIA)
		r = self.client.get(reverse('membro-kartaun', args=[self.m2.hashed]))
		self.assertContains(r, 'seidauk iha fotu')
		self.assertContains(r, reverse('membro-update', args=[self.m2.hashed]))

	def test_kartaun_hotu_ho_fotu_no_filtru(self):
		self.login(roles.SEKRETARIA)
		r = self.client.get(reverse('membro-kartaun-hotu'), {'cetak': 1})
		self.assertContains(r, reverse('membro-fotu', args=[self.m1.hashed]))
		self.assertNotContains(r, reverse('membro-fotu', args=[self.m2.hashed]))   # m2 laiha fotu: kuadru mamuk
		r = self.client.get(reverse('membro-kartaun-hotu'))
		self.assertEqual(r.context['sen_fotu'], 1)
		self.assertContains(r, 'seidauk iha fotu')
		r = self.client.get(reverse('membro-kartaun-hotu'), {'fotu': 'iha'})
		self.assertEqual([c['obj'].nome for f in r.context['folhas'] for c in f], ['Joao Silva'])
		r = self.client.get(reverse('membro-kartaun-hotu'), {'fotu': 'laiha'})
		self.assertEqual([c['obj'].nome for f in r.context['folhas'] for c in f], ['Maria Costa'])

	def test_fotu_la_bele_hare_membru_área_seluk(self):
		self.login(roles.KOORD_SUKU)                      # suku Comoro: m1 sim, m2 lae
		self.assertEqual(self.client.get(reverse('membro-fotu', args=[self.m1.hashed])).status_code, 200)
		self.m2.image.save('foto2.png', _png(), save=True)
		self.assertEqual(self.client.get(reverse('membro-fotu', args=[self.m2.hashed])).status_code, 404)

	def test_kartaun_la_uza_background_image_ba_imajen(self):
		self.login(roles.SEKRETARIA)
		r = self.client.get(reverse('membro-kartaun', args=[self.m1.hashed]))
		self.assertContains(r, 'k-kotuk-bg')
		self.assertNotContains(r, 'background-image')


class LogoOrgaunTests(BaseData):
	@classmethod
	def setUpClass(cls):
		cls._media = tempfile.mkdtemp()
		cls._ov = override_settings(MEDIA_ROOT=cls._media)
		cls._ov.enable()
		super().setUpClass()

	@classmethod
	def tearDownClass(cls):
		super().tearDownClass()
		cls._ov.disable()
		shutil.rmtree(cls._media, ignore_errors=True)

	def kartaun(self, m, **extra):
		self.login(roles.SEKRETARIA)
		return self.client.get(reverse('membro-kartaun', args=[m.hashed]), extra)

	def test_kartaun_membru_orgaun_ho_logo_karuk_no_plp_los(self):
		self.org.logo.save('logo.png', _png(), save=True)
		html = self.kartaun(self.m1).content.decode('utf-8')           # m1 = membru orgaun OJP
		kiri = html.index('k-flag-kiri'); kanan = html.index('k-flag-kanan')
		self.assertLess(kiri, kanan)
		self.assertIn(self.org.logo.url, html[kiri:kanan])             # logo orgaun iha karuk
		self.assertIn('logo_plp.png', html[kanan:html.index('k-t1')])  # logo PLP iha los
		self.assertNotIn('bandeira_kartaun.png', html[kiri:kanan])

	def test_kartaun_orgaun_sein_logo_hatudu_kodigu(self):
		html = self.kartaun(self.m1).content.decode('utf-8')
		kiri = html[html.index('k-flag-kiri'):html.index('k-flag-kanan')]
		self.assertIn('k-org-kode', kiri)
		self.assertIn('>OJP<', kiri)

	def test_kartaun_membru_sein_orgaun_hanesan_modelu(self):
		html = self.kartaun(self.m2).content.decode('utf-8')           # m2 laiha orgaun
		kiri = html[html.index('k-flag-kiri'):html.index('k-flag-kanan')]
		self.assertIn('bandeira_kartaun.png', kiri)
		self.assertNotIn('k-org', kiri)

	def test_kartaun_hotu_logo_orgaun_tuir_membru(self):
		self.org.logo.save('logo.png', _png(), save=True)
		self.login(roles.SEKRETARIA)
		r = self.client.get(reverse('membro-kartaun-hotu'), {'cetak': 1})
		html = r.content.decode('utf-8')
		self.assertEqual(html.count(self.org.logo.url), 1)             # m1 deit; m2 laiha orgaun
		self.assertEqual(html.count('class="k-flag-kanan k-seal"'), 2)  # logo PLP iha los iha kartaun hotu

	def test_varanda_logo_orgaun_rasik_no_kodigu(self):
		self.org.logo.save('logo.png', _png(), save=True)
		self.login(roles.SEKRETARIA)
		r = self.client.get(reverse('home'))
		por = {e['naran']: e for e in r.context['entidades']}
		self.assertEqual(por['Organizasaun Juventude']['logo'], self.org.logo.url)
		self.assertIsNone(por['Organizasaun Feto']['logo'])
		self.assertEqual(por['Organizasaun Feto']['kode'], 'OFP')
		self.assertContains(r, 'class="logo-kode"')
		self.assertContains(r, self.org.logo.url)
		self.assertTrue(por['PLP Nasionál']['logo'].endswith('logo_plp.png'))

	def test_detallu_orgaun_logo(self):
		self.login(roles.SEKRETARIA)
		r = self.client.get(reverse('entidade-orgaun', args=[self.org.hashed]))
		self.assertContains(r, 'logo-kode')                            # seidauk iha logo: kódigu OJP
		self.org.logo.save('logo.png', _png(), save=True)
		r = self.client.get(reverse('entidade-orgaun', args=[self.org.hashed]))
		self.assertContains(r, self.org.logo.url)


class MediaPublikuTests(BaseData):
	"""/media/ sai husi Django (deploy): logo orgaun públiku; la bele sai fotu membru ka file seluk."""
	@classmethod
	def setUpClass(cls):
		cls._media = tempfile.mkdtemp()
		cls._ov = override_settings(MEDIA_ROOT=cls._media)
		cls._ov.enable()
		super().setUpClass()

	@classmethod
	def tearDownClass(cls):
		super().tearDownClass()
		cls._ov.disable()
		shutil.rmtree(cls._media, ignore_errors=True)

	def test_logo_orgaun_bele_loke_sein_login(self):
		self.org.logo.save('logo.png', _png(), save=True)
		r = self.client.get(self.org.logo.url)
		self.assertEqual(r.status_code, 200)
		self.assertEqual(r['Content-Type'], 'image/png')

	def test_la_bele_sai_file_seluk(self):
		for path in ('/media/../manage.py', '/media/%2e%2e/manage.py', '/media/..%2f..%2f.env', '/media/', '/media/membro_foto/x.png'):
			self.assertIn(self.client.get(path).status_code, (400, 404), path)      # tolak (la 200)

	def test_fotu_membru_la_iha_iha_media(self):
		from django.conf import settings
		self.assertNotEqual(settings.MEDIA_ROOT, settings.PRIVATE_MEDIA_ROOT)


class LogoUploadTests(BaseData):
	@classmethod
	def setUpClass(cls):
		cls._media = tempfile.mkdtemp()
		cls._ov = override_settings(MEDIA_ROOT=cls._media)
		cls._ov.enable()
		super().setUpClass()

	@classmethod
	def tearDownClass(cls):
		super().tearDownClass()
		cls._ov.disable()
		shutil.rmtree(cls._media, ignore_errors=True)

	def url(self, org=None):
		return reverse('entidade-logo', args=[(org or self.org).hashed])

	def up(self, role, arkivu, org=None):
		self.login(role)
		return self.client.post(self.url(org), {'logo': arkivu})

	def test_presidente_orgaun_hatama_logo(self):
		r = self.up(roles.PRES_ORG, _png())
		self.assertRedirects(r, reverse('entidade-orgaun', args=[self.org.hashed]), fetch_redirect_response=False)
		self.org.refresh_from_db()
		self.assertTrue(self.org.logo)
		self.assertTrue(self.org.logo.storage.exists(self.org.logo.name))

	def test_troka_logo_hamoos_file_antigu(self):
		self.up(roles.PRES_ORG, _png())
		self.org.refresh_from_db()
		antigu = self.org.logo.name
		self.up(roles.PRES_ORG, _png())
		self.org.refresh_from_db()
		self.assertNotEqual(antigu, self.org.logo.name)
		self.assertFalse(self.org.logo.storage.exists(antigu))
		self.assertTrue(self.org.logo.storage.exists(self.org.logo.name))

	def test_hamoos_logo(self):
		self.up(roles.PRES_ORG, _png())
		self.org.refresh_from_db()
		nome = self.org.logo.name
		self.login(roles.PRES_ORG)
		self.client.post(self.url(), {'hamoos': '1'})
		self.org.refresh_from_db()
		self.assertFalse(self.org.logo)
		self.assertFalse(self.org.logo.storage.exists(nome))

	def test_peran_seluk_la_bele(self):
		for role in (roles.SEKRETARIA, roles.SEKRETARIA, roles.VICE_ORG, roles.SEKR_ORG, roles.KOORD_ORG, roles.PRES_DEP, roles.KOORD_SUKU, roles.ADMIN):
			r = self.up(role, _png())
			self.assertEqual(r.status_code, 403, role)
		self.org.refresh_from_db()
		self.assertFalse(self.org.logo)
		self.client.logout()
		self.assertEqual(self.client.post(self.url(), {}).status_code, 302)

	def test_la_bele_troka_logo_orgaun_seluk(self):
		self.assertEqual(self.up(roles.PRES_ORG, _png(), org=self.org2).status_code, 404)
		self.org2.refresh_from_db()
		self.assertFalse(self.org2.logo)

	def test_get_la_bele(self):
		self.login(roles.PRES_ORG)
		self.assertEqual(self.client.get(self.url()).status_code, 405)

	def test_file_la_validu_la_simu(self):
		def gif():
			b = BytesIO(); Image.new('RGB', (50, 50)).save(b, 'GIF')
			return SimpleUploadedFile('logo.png', b.getvalue(), content_type='image/png')   # naran .png maibé konteúdu GIF
		def boot():
			b = BytesIO(); Image.frombytes('RGB', (1500, 1500), __import__('os').urandom(1500 * 1500 * 3)).save(b, 'PNG')
			return SimpleUploadedFile('boot.png', b.getvalue(), content_type='image/png')
		for arkivu in (SimpleUploadedFile('x.png', b'<script>alert(1)</script>', content_type='image/png'), gif(), boot()):
			self.up(roles.PRES_ORG, arkivu)
			self.org.refresh_from_db()
			self.assertFalse(self.org.logo, arkivu.name)
		self.login(roles.PRES_ORG)
		self.client.post(self.url(), {})                         # la hili file
		self.org.refresh_from_db()
		self.assertFalse(self.org.logo)

	def test_botaun_deit_ba_presidente_orgaun_rasik(self):
		pg = reverse('entidade-orgaun', args=[self.org.hashed])
		self.login(roles.PRES_ORG)
		r = self.client.get(pg)
		self.assertContains(r, 'Hatama Logo')
		self.assertContains(r, self.url())
		self.assertNotContains(self.client.get(pg + '?modal=1'), 'Hatama Logo')       # modal la iha botaun
		for role in (roles.SEKRETARIA, roles.KOORD_ORG, roles.VICE_ORG):
			self.login(role)
			self.assertNotContains(self.client.get(pg), 'Hatama Logo', msg_prefix=role)
		self.up(roles.PRES_ORG, _png())
		self.login(roles.PRES_ORG)
		self.assertContains(self.client.get(pg), 'Troka Logo')
		self.assertContains(self.client.get(pg), 'Hamoos Logo')
		# 'hamoos' tenke input hidden (la botaun): ui.js hakbesik botaun submit durante submit, nune'e valór botaun la hatudu
		self.assertContains(self.client.get(pg), '<input type="hidden" name="hamoos" value="1">')

	def test_varanda_iha_ligasaun_ba_presidente_orgaun(self):
		self.login(roles.PRES_ORG)
		r = self.client.get(reverse('home'))
		self.assertEqual(r.context['logo_url'], reverse('entidade-orgaun', args=[self.org.hashed]) + '#logo')
		self.assertContains(r, 'Troka logo organizasaun')
		self.login(roles.SEKRETARIA)
		self.assertNotIn('logo_url', self.client.get(reverse('home')).context)


from membro.kartaun import data_kartaun, label_pozisaun


class PozisaunKartaunTests(BaseData):
	def aloka(self, m, nivel, pozisaun, **kw):
		return Alokasaun.objects.create(membro=m, nivel=nivel, pozisaun=pozisaun, ativu='Sim', data_hahu=HOJE, **kw)

	def test_vice_sai_vise_presidente_iha_nasionál_departamentu_orgaun(self):
		a = self.aloka(self.m2, 'Nasional', 'Vice 1')
		self.assertEqual(label_pozisaun(a), 'Vise Presidente')
		self.assertEqual(data_kartaun(self.m2, [a])['posisaun'], 'Vise Presidente')          # nasionál: laiha sufiksu
		b = self.aloka(self.m2, 'Organizasaun', 'Vice 3', organizasaun=self.org)
		self.assertEqual(data_kartaun(self.m2, [b])['posisaun'], 'Vise Presidente - OJP')
		c = self.aloka(self.m2, 'Departamentu', 'Vice 2', departamentu=self.dep)
		self.assertEqual(label_pozisaun(c), 'Vise Presidente')

	def test_vice_iha_nivel_teritoriál_sai_vise_koordenador(self):
		a = self.aloka(self.m2, 'Munisipiu', 'Vice 1', municipality=self.mun2)
		self.assertEqual(data_kartaun(self.m2, [a])['posisaun'], 'Vise Koordenador - Baucau')

	def test_pozisaun_seluk_la_muda(self):
		for niv, poz in (('Nasional', 'Presidente'), ('Nasional', 'Sekretaria'), ('Departamentu', 'Presidente Departamentu')):
			self.assertEqual(label_pozisaun(Alokasaun(nivel=niv, pozisaun=poz)), poz)
		self.assertEqual(label_pozisaun(None), 'Membru')

	def test_kartaun_iha_ttd_no_font_serif(self):
		self.login(roles.SEKRETARIA)
		r = self.client.get(reverse('membro-kartaun', args=[self.m1.hashed]))
		self.assertContains(r, 'ttd_presidente.png')
		self.assertContains(r, 'Município :')
		self.assertContains(r, 'Data de Nascimento :')


class AssesorPartidoTests(BaseData):
	def test_pozisaun_assesor_iha_nivel_nasionál_no_orden(self):
		from membro.models import POZISAUN_POR_NIVEL, POZISAUN_LIST
		self.assertIn('Assesor Partido', POZISAUN_POR_NIVEL['Nasional'])
		self.assertNotIn('Assesor Partido', POZISAUN_POR_NIVEL['Munisipiu'])
		self.assertLess(POZISAUN_LIST.index('Sekretaria'), POZISAUN_LIST.index('Assesor Partido'))
		self.assertLess(POZISAUN_LIST.index('Assesor Partido'), POZISAUN_LIST.index('Membru'))

	def test_kartaun_hatudu_assesor_partido(self):
		a = Alokasaun.objects.create(membro=self.m2, nivel='Nasional', pozisaun='Assesor Partido', ativu='Sim', data_hahu=HOJE)
		self.assertEqual(data_kartaun(self.m2, [a])['posisaun'], 'Assesor Partido')
		self.login(roles.SEKRETARIA)
		self.assertContains(self.client.get(reverse('membro-kartaun', args=[self.m2.hashed])), 'Assesor Partido')

	def test_assesor_la_hetan_login(self):
		from django.contrib.auth.models import User
		from membro.akun import peran_login, sinkroniza_login
		a = Alokasaun.objects.create(membro=self.m2, nivel='Nasional', pozisaun='Assesor Partido', ativu='Sim', data_hahu=HOJE)
		self.assertIsNone(peran_login(a))
		antes = User.objects.count()
		sinkroniza_login(self.m2)
		self.assertEqual(User.objects.count(), antes)

	def test_assesor_hatudu_iha_lideransa_entidade_nasional(self):
		Alokasaun.objects.create(membro=self.m2, nivel='Nasional', pozisaun='Assesor Partido', ativu='Sim', data_hahu=HOJE)
		self.login(roles.SEKRETARIA)
		r = self.client.get(reverse('entidade-nasional'))
		self.assertEqual([a.pozisaun for a in r.context['lideransa']], ['Assesor Partido'])


class PainelStrukturaTests(BaseData):
	"""Painel Struktura: Periodu (tinan tama PLP) | Estrutura/Orgaun | Grafik."""

	@classmethod
	def setUpTestData(cls):
		super().setUpTestData()
		cls.m1.data_hakbit = datetime.date(2026, 1, 1); cls.m1.save()            # m1: orgaun OJP, Dili
		cls.m2.data_hakbit = datetime.date(2025, 6, 1); cls.m2.save()            # m2: laiha orgaun, Baucau
		cls.m3 = cls.buat('Sein Data', 'E-0003', cls.mun1, cls.post1, cls.vil1, cls.ald1, org=cls.org)   # laiha data hakbit

	def get(self, role, **params):
		self.login(role)
		r = self.client.get(reverse('struktura-painel'), params)
		self.assertEqual(r.status_code, 200)
		return r

	def test_periodu_hotu_default(self):
		c = self.get(roles.SEKRETARIA).context
		self.assertEqual(c['tinan_pilih'], 'hotu')
		por = {p['label']: p for p in c['periodu']}
		self.assertEqual(c['periodu'][0]['label'], 'Hotu')
		self.assertEqual((por['Hotu']['total'], por['2026']['total'], por['2025']['total'], por['Laiha data']['total']), (3, 1, 1, 1))
		self.assertTrue(por['Hotu']['ativu'])
		anos = [int(p['label']) for p in c['periodu'] if p['label'].isdigit()]
		self.assertEqual(anos, sorted(anos, reverse=True))
		self.assertEqual(anos[0], timezone.now().year)
		self.assertGreaterEqual(len(anos), 7)

	def test_entidade_no_grafik_tuir_periodu(self):
		por = lambda c: dict(zip(c['grafik_label'], c['grafik_data']))
		c = self.get(roles.SEKRETARIA).context
		self.assertEqual(por(c)['PLP Nasionál'], 3)
		self.assertEqual(por(c)['Organizasaun Juventude'], 2)
		c = self.get(roles.SEKRETARIA, tinan='2026').context
		self.assertEqual((por(c)['PLP Nasionál'], por(c)['Organizasaun Juventude'], por(c)['Organizasaun Feto']), (1, 1, 0))
		self.assertEqual(c['total_periodu'], 1)
		self.assertTrue(next(p for p in c['periodu'] if p['label'] == '2026')['ativu'])
		c = self.get(roles.SEKRETARIA, tinan='laiha').context
		self.assertEqual((por(c)['PLP Nasionál'], por(c)['Organizasaun Juventude']), (1, 1))
		self.assertEqual([e['total'] for e in c['entidade']], c['grafik_data'])

	def test_tinan_la_validu(self):
		for v in ('abc', '1', '99999', "2026'--", ''):
			self.assertEqual(self.get(roles.SEKRETARIA, tinan=v).context['tinan_pilih'], 'hotu', v)

	def test_lista_no_ligasaun(self):
		r = self.get(roles.SEKRETARIA)
		self.assertContains(r, reverse('entidade-nasional'))
		self.assertContains(r, reverse('entidade-orgaun', args=[self.org.hashed]))
		self.assertContains(r, 'href="?tinan=2025"')
		self.assertContains(r, 'Total Membru por Entidade')
		self.assertContains(r, 'srt_grafik')

	def test_tuir_peran(self):
		c = self.get(roles.KOORD_SUKU).context                   # suku Comoro: m1 + m3
		por = dict(zip(c['grafik_label'], c['grafik_data']))
		self.assertEqual((por['PLP Nasionál'], c['periodu'][0]['total']), (2, 2))
		c = self.get(roles.PRES_ORG).context
		self.assertEqual(c['grafik_label'], ['Organizasaun Juventude'])
		self.assertEqual(c['grafik_data'], [2])
		self.assertEqual([p['total'] for p in c['periodu'] if p['label'] == 'Hotu'], [2])
		c = self.get(roles.PRES_DEP).context
		self.assertEqual(c['grafik_label'], ['PLP Nasionál'])

	def test_naran_orgaun_la_bele_sai_script(self):
		self.org.name = '</script><script>alert(1)</script>'
		self.org.save()
		html = self.get(roles.SEKRETARIA).content.decode('utf-8')
		self.assertNotIn('</script><script>alert(1)</script>', html)

	def test_admin_la_bele(self):
		self.login(roles.ADMIN)
		self.assertEqual(self.client.get(reverse('struktura-painel')).status_code, 403)
