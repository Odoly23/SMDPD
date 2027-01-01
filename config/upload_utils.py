import os
from uuid import uuid4
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.storage import FileSystemStorage
from PIL import Image

MAX_PIXEL = 25_000_000
MAX_SISI = 8000
Image.MAX_IMAGE_PIXELS = MAX_PIXEL      # Pillow bloku 'decompression bomb' (error se > 2x)

MAX_IMAGE_MB = 2
IMAGE_EXTS = ('jpg', 'jpeg', 'png')


def upload_foto(instance, filename):
	ext = filename.rsplit('.', 1)[-1].lower()
	if ext not in IMAGE_EXTS:
		ext = 'jpg'
	return os.path.join('membro_foto', '{}.{}'.format(uuid4().hex, ext))


def upload_logo(instance, filename):
	ext = filename.rsplit('.', 1)[-1].lower()
	if ext not in IMAGE_EXTS:
		ext = 'png'
	return os.path.join('logo_orgaun', '{}.{}'.format(uuid4().hex, ext))


MAX_PDF_MB = 5


def upload_despacho(instance, filename):
	return os.path.join('despacho', '{}.pdf'.format(uuid4().hex))


def validate_pdf(arkivu):
	"""PDF loos (konteúdu %PDF-, la deit naran file) no maksimu MAX_PDF_MB."""
	if arkivu.size > MAX_PDF_MB * 1024 * 1024:
		raise ValidationError(f'File PDF boot liu {MAX_PDF_MB} MB.')
	try:
		pos = arkivu.tell()
	except Exception:
		pos = 0
	arkivu.seek(0)
	kabesa = arkivu.read(5)
	try:
		arkivu.seek(pos)
	except (AttributeError, OSError, ValueError):
		pass
	if kabesa != b'%PDF-':
		raise ValidationError("File la'ós PDF ne'ebé validu.")


def bersihkan_imajen(arkivu, maks_sisi=1600):
	"""Re-enkode imajen upload: hasai metadata (EXIF, inklui GPS fatin), orientasaun loos, redús tamañu boot, JPEG/PNG deit.
	Proteje privasidade (fotu telemovel iha koordenada) no halo file malisiozu (polyglot) la funsiona."""
	from io import BytesIO
	from django.core.files.base import ContentFile
	from PIL import ImageOps
	arkivu.seek(0)
	with Image.open(arkivu) as im:
		formatu = im.format
		im = ImageOps.exif_transpose(im)
		im.thumbnail((maks_sisi, maks_sisi), Image.LANCZOS)
		buf = BytesIO()
		if formatu == 'PNG':
			im = im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') else 'RGB')
			im.save(buf, 'PNG', optimize=True)
		else:
			im.convert('RGB').save(buf, 'JPEG', quality=88, optimize=True)
	return ContentFile(buf.getvalue(), name=getattr(arkivu, 'name', 'imajen'))


def proses_upload(arkivu, maks_sisi=1600):
	"""Valida (JPG/PNG loos iha konteúdu) no re-enkode (hasai metadata/GPS, redús tamañu). Retorna ContentFile."""
	try:
		arkivu.seek(0)
		with Image.open(arkivu) as im:
			formatu = im.format
		arkivu.seek(0)
	except Exception:
		raise ValidationError("File la'ós imajen JPG/PNG ne'ebé validu.")
	if formatu not in ('JPEG', 'PNG'):
		raise ValidationError('Imajen tenke JPG ka PNG.')
	validate_image_size(arkivu)            # tolak file/dimensaun boot demais MOLOK dekode (proteje memória)
	validate_image_dimensions(arkivu)
	return bersihkan_imajen(arkivu, maks_sisi)


def validate_image_size(image):
	if image.size > MAX_IMAGE_MB * 1024 * 1024:
		raise ValidationError(f'Fotu boot liu {MAX_IMAGE_MB} MB.')


def validate_image_dimensions(image):
	"""Tolak imajen ho dimensaun boot demais (proteje memória server)."""
	try:
		posisaun = image.tell()
	except Exception:
		posisaun = 0
	try:
		with Image.open(image) as im:
			w, h = im.size
	except Exception:
		raise ValidationError("File la'ós imajen JPG/PNG ne'ebé validu.")
	finally:
		try:
			image.seek(posisaun)
		except (AttributeError, OSError, ValueError):
			posisaun = None          # file la bele seek: la importa, validasaun seluk sei hatan
	if w * h > MAX_PIXEL or max(w, h) > MAX_SISI:
		raise ValidationError('Imajen boot liu (maximu 8000 piksel / 25 megapiksel).')


class PrivateStorage(FileSystemStorage):
	"""Storage privadu: pasta husi settings.PRIVATE_MEDIA_ROOT (lee bainhira uza), la iha URL públiku."""
	base_url = None

	@property
	def base_location(self):
		return settings.PRIVATE_MEDIA_ROOT

	@property
	def location(self):
		return os.path.abspath(settings.PRIVATE_MEDIA_ROOT)


def private_storage():
	return PrivateStorage()
