"""
Import wilayah (Munisipiu, Postu Administrativu, Suku, Aldeia) husi CSV (Diploma Ministerial 31/2026) ka Excel.
Fonte dadus default: repositóriu SMKRE (`custom/data/`).

	python manage.py import_wilayah --dry-run
	python manage.py import_wilayah
	python manage.py import_wilayah /dalan/ba/pasta           # pasta ho munisipiu.csv no wilayah/*.csv
	python manage.py import_wilayah /dalan/ba/Wilayah.xlsx    # Excel ho folha Munisipiu, Postu, Suku, Aldeia

Seguru atu la'o dala barak (update_or_create tuir kódigu). Munisipiu ne'ebé iha ona sei uza fali tuir naran.
Suku ho postu_code mamuk la tama.
"""
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from custom.wilayah_import import FileLaLoos, importa, lee_pasta_csv, lee_xlsx, norma, HCKEY  # noqa: F401  (norma/HCKEY: kompatibilidade)

DATA_DIR = Path(settings.BASE_DIR) / 'custom' / 'data'


def lee_csv(path):                       # kompatibilidade ho kódigu antigu
	from custom.wilayah_import import lee_csv as _lee
	return _lee(path)


class Command(BaseCommand):
	help = "Import Munisipiu, Postu, Suku no Aldeia husi CSV (SMKRE, DM 31/2026) ka Excel. Seguru atu la'o dala barak."

	def add_arguments(self, parser):
		parser.add_argument('fonte', nargs='?', default=str(DATA_DIR),
			help='Pasta ho munisipiu.csv no wilayah/*.csv, ka file .xlsx (default: custom/data)')
		parser.add_argument('--dry-run', action='store_true', help="Haree rezultadu deit, la rai buat ida")

	def handle(self, *args, **opt):
		fonte = Path(opt['fonte'])
		try:
			if fonte.is_file() and fonte.suffix.lower() == '.xlsx':
				dados = lee_xlsx(fonte)
			elif fonte.is_dir():
				dados = lee_pasta_csv(fonte)
			else:
				raise CommandError(f'Pasta ka file .xlsx la iha: {fonte}')
		except FileLaLoos as e:
			raise CommandError(str(e))
		with transaction.atomic():
			res = importa(dados)
			if opt['dry_run']:
				transaction.set_rollback(True)
		self.relatoriu(res, opt['dry_run'])

	def relatoriu(self, r, dry):
		for e in r['erru']:
			self.stderr.write(self.style.ERROR(f'ERRU: {e}'))
		if r['verifika']:
			self.stdout.write(self.style.WARNING(f"{len(r['verifika'])} suku seidauk iha postu (VERIFIKA) — la tama."))
		self.stdout.write(self.style.SUCCESS(
			f"{'[DRY-RUN] ' if dry else ''}Foun: munisipiu {r['mun']}, postu {r['postu']}, suku {r['suku']}, aldeia {r['aldeia']}. "
			"Total: {} munisipiu, {} postu, {} suku, {} aldeia.".format(*r['total'])))
