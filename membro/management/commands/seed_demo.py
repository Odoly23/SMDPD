"""Data DEMO anónimu (naran no nu. fiktivu hotu) ba aprezentasaun.

  python manage.py seed_demo            # kria 500 membru DEMO
  python manage.py seed_demo --total 300
  python manage.py seed_demo --hamoos   # hamoos data DEMO deit (data loloos la afeta)

Membru DEMO hatene husi nu. eleitoral `DEMO-xxxxxx`; fotu la iha.
"""
import datetime
import random
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from custom.models import Aldeia, Departamentu, Municipality, Organizasaun
from membro.models import Alokasaun, Membro

PREFIXU = 'DEMO-'
NARAN_MANE = ['Joao', 'Jose', 'Antonio', 'Manuel', 'Francisco', 'Domingos', 'Mario', 'Carlos', 'Pedro', 'Paulo', 'Luis', 'Agostinho',
	'Eduardo', 'Rui', 'Tomas', 'Lino', 'Abel', 'Daniel', 'Fernando', 'Gil', 'Julio', 'Marcos', 'Nuno', 'Orlando', 'Rafael', 'Sergio']
NARAN_FETO = ['Maria', 'Ana', 'Julieta', 'Rosa', 'Teresa', 'Lucia', 'Isabel', 'Marta', 'Celeste', 'Filomena', 'Gabriela', 'Helena',
	'Ivone', 'Joana', 'Lidia', 'Madalena', 'Natalia', 'Olinda', 'Paula', 'Rita', 'Sandra', 'Veronica', 'Zita', 'Augusta', 'Beatriz']
NARAN_FAMILIA = ['da Silva', 'da Costa', 'Soares', 'Pereira', 'Guterres', 'Ximenes', 'Martins', 'Fernandes', 'Lopes', 'Gomes', 'Amaral',
	'Belo', 'Carvalho', 'de Jesus', 'Freitas', 'Gusmao', 'Magno', 'Mendonca', 'Moniz', 'Noronha', 'Pinto', 'Ramos', 'Sarmento', 'Tilman',
	'Alves', 'Barros', 'Correia', 'Do Rego', 'Marques', 'Oliveira', 'Pires', 'Viegas']
EDUKASAUN = ['SMA'] * 5 + ['D3'] * 2 + ['S1'] * 4 + ['S2', 'SMP', 'Kandidatu S1']
AREA = ['Ekonomia', 'Direitu', 'Edukasaun', 'Saude', 'Enjenhariu', 'Agrikultura', 'Administrasaun Publiku', 'Komunikasaun', 'Teknolojia Informatika']
SERVISU = ['Funsionáriu Públiku', 'Mestre/a', 'Empreendedor/a', 'Agrikultór/a', 'Estudante', 'Enfermeiru/a', 'Motorista', 'Tékniku', 'Liberál']
MARITAL = ['Solteiro/a'] * 4 + ['Casado/a'] * 4 + ['Divorciado/a', 'Viuvo/a']


class Command(BaseCommand):
	help = 'Kria (ka hamoos) data DEMO anónimu ba aprezentasaun.'

	def add_arguments(self, p):
		p.add_argument('--total', type=int, default=500, help='Kuantidade membru DEMO (default 500)')
		p.add_argument('--hamoos', action='store_true', help='Hamoos membru DEMO deit')
		p.add_argument('--seed', type=int, default=2026, help='Nu. random (hodi hetan data hanesan)')

	def handle(self, *a, **o):
		demo = Membro.objects.filter(nu_eleitoral__startswith=PREFIXU)
		if o['hamoos']:
			n = demo.count()
			demo.delete()
			self.stdout.write(self.style.SUCCESS(f'Hamoos {n} membru DEMO.'))
			return
		if demo.exists():
			raise CommandError(f'Iha ona {demo.count()} membru DEMO. Uza --hamoos antes atu kria foun.')
		if not 1 <= o['total'] <= 5000:
			raise CommandError('--total tenke entre 1 no 5000.')
		aldeias = list(Aldeia.objects.select_related('village__administrativepost__municipality'))
		orgs = list(Organizasaun.objects.all())
		if not aldeias or not orgs:
			raise CommandError('Wilayah/orgaun mamuk. Halao dahuluk: python manage.py seed_inisial')
		rnd = random.Random(o['seed'])
		# Dili hetan porsaun boot liu (urbanu), restu fahe
		pesu = [(5 if a.village.administrativepost.municipality.name.lower() == 'dili' else 1) for a in aldeias]
		org_pesu = [3 if x.code == 'SEE' else 2 for x in orgs]
		agora = timezone.now()
		hamutuk = []
		with transaction.atomic():
			for i in range(1, o['total'] + 1):
				mane = rnd.random() < 0.52
				ald = rnd.choices(aldeias, pesu)[0]
				vil = ald.village; pos = vil.administrativepost; mun = pos.municipality
				tinan = rnd.randint(1962, 2006)
				hakbit = datetime.date(rnd.choice([2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026]), rnd.randint(1, 12), rnd.randint(1, 28))
				if hakbit > agora.date():
					hakbit = agora.date()
				r = rnd.random()
				aprov = 'Aprovadu' if r < 0.88 else ('Pendente' if r < 0.97 else 'Rejeitadu')
				m = Membro(
					nome=f"{rnd.choice(NARAN_MANE if mane else NARAN_FETO)} {rnd.choice(NARAN_FAMILIA)}",
					sex='Mane' if mane else 'Feto',
					date_of_birth=datetime.date(tinan, rnd.randint(1, 12), rnd.randint(1, 28)),
					marital=rnd.choice(MARITAL),
					nu_eleitoral=f'{PREFIXU}{i:06d}',
					telefone='77%06d' % rnd.randint(0, 999999),
					municipality=mun, post=pos, village=vil, aldeia=ald,
					nivel_edukasaun=rnd.choice(EDUKASAUN), area_estudu=rnd.choice(AREA), servisu_fatin=rnd.choice(SERVISU),
					organizasaun=rnd.choices(orgs, org_pesu)[0], data_hakbit=hakbit, status='Ativu' if rnd.random() < 0.95 else 'Inativu',
					aprovasaun=aprov, datetime=agora,
					data_aprovasaun=agora if aprov == 'Aprovadu' else None,
					razaun_rejeita='Dadus la kompletu (DEMO)' if aprov == 'Rejeitadu' else None,
				)
				hamutuk.append(m)
			for m in hamutuk:
				m.save()      # save() prense `hashed` (bulk_create la bele)
		n_poz = self._struktura(rnd, hamutuk, agora)
		self.stdout.write(self.style.SUCCESS(f'Kria {len(hamutuk)} membru DEMO anónimu (naran no nu. fiktivu) no {n_poz} pozisaun lideransa.'))
		self.stdout.write('Hamoos bainhira presiza: python manage.py seed_demo --hamoos')

	def _struktura(self, rnd, membros, agora):
		"""Pozisaun lideransa DEMO (ba kartu pimpinan): nasionál, orgaun/movimentu, departamentu no munisipiu."""
		livre = [m for m in membros if m.aprovasaun == 'Aprovadu' and m.status == 'Ativu']
		rnd.shuffle(livre)
		hahu = agora.date() - datetime.timedelta(days=400)
		n = 0

		def pega(org=None, mun=None, sex=None):
			for i, m in enumerate(livre):
				if (org is None or m.organizasaun_id == org.pk) and (mun is None or m.municipality_id == mun.pk) and (sex is None or m.sex == sex):
					return livre.pop(i)
			return None

		def aloka(m, nivel, pozisaun, **unit):
			nonlocal n
			if m:
				Alokasaun.objects.create(membro=m, nivel=nivel, pozisaun=pozisaun, data_hahu=hahu, ativu='Sim', datetime=agora, **unit)
				n += 1

		for poz in ['Presidente', 'Vice 1', 'Vice 2', 'Vice 3', 'Vice 4', 'Sekretaria', 'Assesor Partido']:
			aloka(pega(), 'Nasional', poz)
		for org in Organizasaun.objects.all():
			for poz in ['Presidente', 'Vice 1', 'Vice 2', 'Vice 3', 'Sekretaria', 'Koordenador']:
				aloka(pega(org=org), 'Organizasaun', poz, organizasaun=org)
		for dep in Departamentu.objects.filter(organizasaun__isnull=True)[:12]:
			aloka(pega(), 'Departamentu', 'Presidente Departamentu', departamentu=dep)
			aloka(pega(), 'Departamentu', 'Koordenador', departamentu=dep)
		for mun in Municipality.objects.all():
			aloka(pega(mun=mun), 'Munisipiu', 'Koordenador', municipality=mun)
			aloka(pega(mun=mun), 'Munisipiu', 'Sekretaria', municipality=mun)
		return n
