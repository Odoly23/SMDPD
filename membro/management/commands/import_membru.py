"""
Importa membru husi Excel (.xlsx) ka CSV tuir komandu (ba file boot, la iha limite linha web).

	python manage.py import_membru /dalan/Membru.xlsx --dry-run
	python manage.py import_membru /dalan/Membru.xlsx [--aprova] [--user admin]

Formatu = modelu iha pájina Importa Membru (folha "Membru"; kódigu `aldeia_code` ka naran munisipiu/postu/suku/aldeia).
Linha hotu tenke loos; se iha erru ida, laiha buat ida mak rai. Membru foun hetan estatutu Pendente (uza --aprova atu Aprovadu).
Dadus pesoál LA tama iha repositóriu: file Excel mantein deit iha ita-boot nia komputadór/servidór.
"""
from pathlib import Path
from django.contrib.auth.models import User
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from custom.wilayah_import import FileLaLoos
from membro import importa


class Command(BaseCommand):
	help = "Importa membru husi Excel (.xlsx) ka CSV. Linha hotu tenke loos; se iha erru ida, laiha buat ida mak rai."

	def add_arguments(self, parser):
		parser.add_argument('arkivu', help='File .xlsx ka .csv')
		parser.add_argument('--dry-run', action='store_true', help='Verifika deit, la rai buat ida')
		parser.add_argument('--aprova', action='store_true', help='Membru foun hetan estatutu Aprovadu (default: Pendente)')
		parser.add_argument('--user', default='admin', help='Username ne\'ebé rejista importa (default: admin)')

	def handle(self, *args, **opt):
		path = Path(opt['arkivu'])
		if not path.is_file():
			raise CommandError(f'File la iha: {path}')
		user = User.objects.filter(username=opt['user']).first()
		if not user:
			raise CommandError(f'User "{opt["user"]}" la iha.')
		try:
			with open(path, 'rb') as f:
				kab, linhas = importa.baca(File(f), path.name, kontrola=False)
		except FileLaLoos as e:
			raise CommandError(str(e))
		erru_kab = importa.verifika_kabesalhu(kab)
		if erru_kab:
			raise CommandError(erru_kab)
		if not linhas:
			raise CommandError('File mamuk.')
		forms, erru = importa.proses(linhas, user)
		for e in erru[:100]:
			self.stderr.write(self.style.ERROR(f'Linha {e["linha"]} ({e["nome"]}): ' + '; '.join(e['erru'])))
		if len(erru) > 100:
			self.stderr.write(self.style.ERROR(f'... no seluk tan ({len(erru) - 100}).'))
		if erru:
			raise CommandError(f'Import la rai: iha {len(erru)} linha ho erru husi {len(linhas)}.')
		if opt['dry_run']:
			self.stdout.write(self.style.SUCCESS(f'[DRY-RUN] {len(linhas)} linha loos hotu. La rai buat ida.'))
			return
		total = importa.simpan(forms, user, 'Excel' if path.suffix.lower() == '.xlsx' else 'CSV',
			'Aprovadu' if opt['aprova'] else 'Pendente')
		self.stdout.write(self.style.SUCCESS(f'{total} membru importa ({"Aprovadu" if opt["aprova"] else "Pendente"}).'))
