import datetime
from django import forms
from django.core.exceptions import ValidationError
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Row, Column, HTML
from django.urls import reverse
from custom.models import Municipality, AdministrativePost, Village, Aldeia, Organizasaun
from config import roles
from config.user_utils import c_user_group, c_user_scope
from membro.models import Membro

BTN_CANCEL = """ <a class="btn btn-secondary" href="{{ cancel_url }}" title="Cancela"><i class="fa fa-close"></i> Cancela</a> """
BTN_SAVE = """ <button class="btn btn-primary" type="submit" title="Rai"> Rai <i class="fa fa-save"></i></button> """


def chain_attrs():
	"""URL AJAX ba dropdown berantai Munisipiu -> Postu -> Suku -> Aldeia."""
	return {
		'data-posts-url': reverse('ajax_load_posts'),
		'data-villages-url': reverse('ajax_load_villages'),
		'data-aldeias-url': reverse('ajax_load_aldeias'),
	}


class DateInput(forms.DateInput):
	input_type = 'date'

	def __init__(self, **kwargs):
		kwargs.setdefault('format', '%Y-%m-%d')
		super().__init__(**kwargs)


def normalize_eleitoral(value):
	return (value or '').strip().upper()


class ChainMixin:
	"""Limita opsaun postu/suku/aldeia tuir pai ne'ebé hili ona (atu la hatudu data barak liu)."""

	def _val(self, name):
		field = self.fields[name]
		if self.is_bound and not field.disabled:
			val = self.data.get(self.add_prefix(name))
		else:
			val = self.initial.get(name) or getattr(self.instance, f'{name}_id', None)
		return val if str(val).isdigit() else None

	def limit_chain(self):
		mun, post, village = self._val('municipality'), self._val('post'), self._val('village')
		self.fields['post'].queryset = AdministrativePost.objects.filter(municipality_id=mun) if mun else AdministrativePost.objects.none()
		self.fields['village'].queryset = Village.objects.filter(administrativepost_id=post) if post else Village.objects.none()
		self.fields['aldeia'].queryset = Aldeia.objects.filter(village_id=village) if village else Aldeia.objects.none()


class MembroForm(ChainMixin, forms.ModelForm):
	date_of_birth = forms.DateField(label="Data Moris", widget=DateInput(), required=True)
	data_hakbit = forms.DateField(label="Data Hakbit (Tama PLP)", widget=DateInput(), required=False)

	class Meta:
		model = Membro
		fields = ['nome', 'sex', 'place_of_birth', 'date_of_birth', 'marital', 'nu_eleitoral', 'nu_bi',
			'telefone', 'email', 'image', 'municipality', 'post', 'village', 'aldeia', 'address', 'organizasaun', 'data_hakbit', 'status',
			'nivel_edukasaun', 'area_estudu', 'servisu_fatin', 'municipality_orijin', 'esperensia', 'kontribuisaun']
		widgets = {'esperensia': forms.Textarea(attrs={'rows': 3}), 'kontribuisaun': forms.Textarea(attrs={'rows': 3})}

	def __init__(self, *args, user=None, **kwargs):
		super().__init__(*args, **kwargs)
		group = c_user_group(user) if user else None
		scope = c_user_scope(user) if user else None
		self.fields['organizasaun'].queryset = Organizasaun.objects.filter(is_active=True)
		self.fields['organizasaun'].empty_label = '---------'
		self.fields['organizasaun'].required = True          # membru tenke iha orgaun/movimentu: Presidente orgaun mak aprova
		self.fields['municipality'].queryset = Municipality.objects.all()
		self.fields['municipality_orijin'].queryset = Municipality.objects.all()
		self.fields['municipality_orijin'].empty_label = '---------'
		self._terkunci(group, scope)
		self.limit_chain()
		self.helper = FormHelper()
		self.helper.form_method = 'post'
		self.helper.form_id = 'membroForm'
		self.helper.attrs = chain_attrs()
		self.helper.layout = Layout(
			Row(
				Column('nome', css_class='form-group col-md-6 mb-0'),
				Column('sex', css_class='form-group col-md-2 mb-0'),
				Column('nu_eleitoral', css_class='form-group col-md-4 mb-0'),
				css_class='form-row'
			),
			Row(
				Column('place_of_birth', css_class='form-group col-md-5 mb-0'),
				Column('date_of_birth', css_class='form-group col-md-3 mb-0'),
				Column('marital', css_class='form-group col-md-4 mb-0'),
				css_class='form-row'
			),
			Row(
				Column('nu_bi', css_class='form-group col-md-4 mb-0'),
				Column('telefone', css_class='form-group col-md-4 mb-0'),
				Column('image', css_class='form-group col-md-4 mb-0'),
				css_class='form-row'
			),
			Row(
				Column('municipality', css_class='form-group col-md-3 mb-0'),
				Column('post', css_class='form-group col-md-3 mb-0'),
				Column('village', css_class='form-group col-md-3 mb-0'),
				Column('aldeia', css_class='form-group col-md-3 mb-0'),
				css_class='form-row'
			),
			Row(
				Column('address', css_class='form-group col-md-4 mb-0'),
				Column('organizasaun', css_class='form-group col-md-4 mb-0'),
				Column('data_hakbit', css_class='form-group col-md-4 mb-0'),
				css_class='form-row'
			),
			Row(
				Column('status', css_class='form-group col-md-4 mb-0'),
				Column('email', css_class='form-group col-md-8 mb-0'),
				css_class='form-row'
			),
			HTML('<h6 class="mt-3 text-primary text-uppercase"><i class="fa fa-graduation-cap"></i> Rekursu Intelektual</h6><hr class="mt-1">'),
			Row(
				Column('nivel_edukasaun', css_class='form-group col-md-3 mb-0'),
				Column('area_estudu', css_class='form-group col-md-5 mb-0'),
				Column('municipality_orijin', css_class='form-group col-md-4 mb-0'),
				css_class='form-row'
			),
			Row(
				Column('servisu_fatin', css_class='form-group col-md-12 mb-0'),
				css_class='form-row'
			),
			Row(
				Column('esperensia', css_class='form-group col-md-6 mb-0'),
				Column('kontribuisaun', css_class='form-group col-md-6 mb-0'),
				css_class='form-row'
			),
			HTML(BTN_CANCEL),
			HTML(BTN_SAVE)
		)

	def _terkunci(self, group, scope):
		"""Koordenador input deit iha área rasik: field área kunci ho valór husi scope."""
		if not scope:
			return
		fixed = {}
		if group in roles.MUN_ROLES and scope.municipality_id:
			fixed = {'municipality': scope.municipality_id}
		elif group in roles.POSTU_ROLES and scope.post_id:
			fixed = {'municipality': scope.post.municipality_id, 'post': scope.post_id}
		elif group in roles.SUKU_ROLES and scope.village_id:
			v = scope.village
			fixed = {'municipality': v.administrativepost.municipality_id, 'post': v.administrativepost_id, 'village': v.pk}
		elif group in roles.ALDEIA_ROLES and scope.aldeia_id:
			a = scope.aldeia
			fixed = {'municipality': a.village.administrativepost.municipality_id, 'post': a.village.administrativepost_id,
				'village': a.village_id, 'aldeia': a.pk}
		elif group in roles.ORG_ROLES and scope.organizasaun_id:
			self.fields['organizasaun'].queryset = Organizasaun.objects.filter(pk=scope.organizasaun_id)
			self.fields['organizasaun'].empty_label = None
			self.fields['organizasaun'].initial = scope.organizasaun_id
			self.fields['organizasaun'].disabled = True
		for name, pk in fixed.items():
			self.initial[name] = pk
			self.fields[name].disabled = True

	def clean_image(self):
		from django.core.files.uploadedfile import UploadedFile
		from config.upload_utils import proses_upload
		f = self.cleaned_data.get('image')
		return proses_upload(f, 1600) if isinstance(f, UploadedFile) else f

	def clean_nome(self):
		return ' '.join(self.cleaned_data['nome'].split())

	def clean_date_of_birth(self):
		dob = self.cleaned_data['date_of_birth']
		if dob > datetime.date.today():
			raise ValidationError('Data moris la bele iha futuru.')
		return dob

	def clean_nu_eleitoral(self):
		valor = normalize_eleitoral(self.cleaned_data['nu_eleitoral'])
		qs = Membro.objects.filter(nu_eleitoral__iexact=valor)
		if self.instance.pk:
			qs = qs.exclude(pk=self.instance.pk)
		dup = qs.select_related('village', 'aldeia').first()
		if dup:
			raise ValidationError(
				f'DUPLIKADU! Nu. Eleitoral {valor} registu ona ba {dup.nome} '
				f'iha Suku {dup.village}, Aldeia {dup.aldeia}. Ida ida deit bele rejistu.')
		return valor

	def clean(self):
		cleaned = super().clean()
		mun, post, village, aldeia = (cleaned.get(k) for k in ('municipality', 'post', 'village', 'aldeia'))
		if mun and post and post.municipality_id != mun.pk:
			self.add_error('post', 'Postu ne\'e la pertense ba munisipiu ne\'ebé hili.')
		if post and village and village.administrativepost_id != post.pk:
			self.add_error('village', 'Suku ne\'e la pertense ba postu ne\'ebé hili.')
		if village and aldeia and aldeia.village_id != village.pk:
			self.add_error('aldeia', 'Aldeia ne\'e la pertense ba suku ne\'ebé hili.')
		return cleaned


class RejeitaForm(forms.Form):
	razaun = forms.CharField(label="Razaun Rejeita", min_length=5, widget=forms.Textarea(attrs={'rows': 4}))

	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.helper = FormHelper()
		self.helper.form_method = 'post'
		self.helper.layout = Layout(
			'razaun',
			HTML(BTN_CANCEL),
			HTML(""" <button class="btn btn-danger" type="submit" title="Rejeita"> Rejeita <i class="fa fa-times"></i></button> """)
		)


class MembroChoiceField(forms.ModelChoiceField):
	def label_from_instance(self, obj):
		return f'{obj.nome} ({obj.nu_eleitoral or "-"}) - {obj.village or "-"}/{obj.aldeia or "-"}'
