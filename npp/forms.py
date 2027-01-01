from django import forms
from django.core.exceptions import ValidationError
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Row, Column, HTML
from django.urls import reverse
from custom.models import Municipality, Departamentu, Organizasaun
from config import roles
from config.user_utils import c_user_group, c_user_scope
from membro.models import Membro, Alokasaun, POZISAUN_POR_NIVEL, POZISAUN_BAIXA
from membro.forms import ChainMixin, MembroChoiceField, DateInput, BTN_CANCEL, BTN_SAVE, chain_attrs


class AlokasaunForm(ChainMixin, forms.ModelForm):
	membro = MembroChoiceField(label="Membru", queryset=Membro.objects.none())
	data_hahu = forms.DateField(label="Data Hahu", widget=DateInput())
	data_termina = forms.DateField(label="Data Termina", widget=DateInput(), required=False)

	class Meta:
		model = Alokasaun
		fields = ['membro', 'nivel', 'pozisaun', 'departamentu', 'municipality', 'post', 'village', 'aldeia',
			'organizasaun', 'data_hahu', 'data_termina', 'ativu', 'disp_number', 'file']
		widgets = {'file': forms.FileInput(attrs={'accept': '.pdf,application/pdf'})}

	kria_login = forms.BooleanField(required=False, label='Kria konta login ba membru ne\'e',
		help_text="Deit pozisaun ne'ebé bele login. Password hatudu dala ida deit depois rai.")

	def __init__(self, *args, user=None, **kwargs):
		super().__init__(*args, **kwargs)
		self.user = user
		if self.instance.pk:
			del self.fields['kria_login']           # konta kria deit bainhira aloka foun
		self.group = c_user_group(user) if user else None
		layak = Membro.objects.filter(aprovasaun='Aprovadu', status='Ativu').select_related('village', 'aldeia')
		self._layak = layak
		pk = self.data.get(self.add_prefix('membro')) if self.is_bound else (self.instance.membro_id or None)
		self.fields['membro'].queryset = layak.filter(pk=pk) if str(pk).isdigit() else layak.none()
		self.fields['departamentu'].queryset = Departamentu.objects.filter(is_active=True)
		self.fields['organizasaun'].queryset = Organizasaun.objects.filter(is_active=True)
		self.fields['municipality'].queryset = Municipality.objects.all()
		self.fields['post'].required = False
		if self.group == roles.PRES_DEP:
			scope = c_user_scope(user)
			self.fields['nivel'].choices = [('Departamentu', 'Departamentu')]
			self.fields['nivel'].initial = 'Departamentu'
			self.fields['departamentu'].queryset = Departamentu.objects.filter(pk=scope.departamentu_id if scope else None)
			self.fields['departamentu'].initial = scope.departamentu_id if scope else None
			self.fields['departamentu'].empty_label = None
		if self.instance.pk and not self.is_bound:
			v = self.instance.village or (self.instance.aldeia.village if self.instance.aldeia_id else None)
			if v:
				self.initial.setdefault('village', v.pk)
				self.initial['post'] = v.administrativepost_id
				self.initial['municipality'] = v.administrativepost.municipality_id
		if self.group == roles.PRES_ORG:
			scope = c_user_scope(user)
			org_id = scope.organizasaun_id if scope else None
			self.fields['nivel'].choices = [('Organizasaun', 'Orgaun/Movimentu'), ('Departamentu', 'Departamentu')]
			self.fields['nivel'].initial = 'Organizasaun'
			self.fields['organizasaun'].queryset = Organizasaun.objects.filter(pk=org_id)
			self.fields['organizasaun'].initial = org_id
			self.fields['organizasaun'].empty_label = None
			self.fields['departamentu'].queryset = Departamentu.objects.filter(organizasaun_id=org_id, is_active=True)
			self._org_id = org_id
		self.limit_chain()
		self.helper = FormHelper()
		self.helper.form_method = 'post'
		self.helper.form_id = 'alokasaunForm'
		self.helper.attrs = {**chain_attrs(), 'data-membro-url': reverse('membro-search')}
		self.helper.layout = Layout(
			Row(
				Column(HTML('<label>Hetan membru (naran/nu. eleitoral)</label>'
					'<input type="text" id="cari-membro" class="form-control mb-1" placeholder="Hakerek naran ka nu. eleitoral..." autocomplete="off">'),
					'membro', css_class='form-group col-md-12 mb-0'),
				css_class='form-row'
			),
			Row(
				Column('nivel', css_class='form-group col-md-6 mb-0'),
				Column('pozisaun', css_class='form-group col-md-6 mb-0'),
				css_class='form-row'
			),
			Row(
				Column('departamentu', css_class='form-group col-md-12 mb-0 unit-departamentu'),
				css_class='form-row'
			),
			Row(
				Column('municipality', css_class='form-group col-md-3 mb-0 unit-munisipiu unit-postu unit-suku unit-aldeia unit-organizasaun'),
				Column('post', css_class='form-group col-md-3 mb-0 unit-postu unit-suku unit-aldeia'),
				Column('village', css_class='form-group col-md-3 mb-0 unit-suku unit-aldeia'),
				Column('aldeia', css_class='form-group col-md-3 mb-0 unit-aldeia'),
				css_class='form-row'
			),
			Row(
				Column('organizasaun', css_class='form-group col-md-12 mb-0 unit-organizasaun'),
				css_class='form-row'
			),
			Row(
				Column('data_hahu', css_class='form-group col-md-4 mb-0'),
				Column('data_termina', css_class='form-group col-md-4 mb-0'),
				Column('ativu', css_class='form-group col-md-4 mb-0'),
				css_class='form-row'
			),
			Row(
				Column('disp_number', css_class='form-group col-md-4 mb-0'),
				Column('file', css_class='form-group col-md-8 mb-0'),
				css_class='form-row'
			),
			*(['kria_login'] if 'kria_login' in self.fields else []),
			HTML(BTN_CANCEL),
			HTML(BTN_SAVE)
		)

	def clean(self):
		cleaned = super().clean()
		membro, nivel, pozisaun = cleaned.get('membro'), cleaned.get('nivel'), cleaned.get('pozisaun')
		if not (membro and nivel and pozisaun):
			return cleaned
		if pozisaun not in POZISAUN_POR_NIVEL[nivel]:
			self.add_error('pozisaun', f'Pozisaun {pozisaun} la existe iha nivel {nivel}.')
			return cleaned
		dep, mun, post = cleaned.get('departamentu'), cleaned.get('municipality'), cleaned.get('post')
		village, aldeia, org = cleaned.get('village'), cleaned.get('aldeia'), cleaned.get('organizasaun')
		unit = {'departamentu': None, 'municipality': None, 'post': None, 'village': None, 'aldeia': None, 'organizasaun': None}
		if nivel == 'Departamentu':
			if not dep:
				self.add_error('departamentu', 'Departamentu tenke hili.')
			unit['departamentu'] = dep
		elif nivel == 'Munisipiu':
			if not mun:
				self.add_error('municipality', 'Munisipiu tenke hili.')
			elif membro.municipality_id != mun.pk:
				self.add_error('membro', 'Membru ne\'e la hela iha munisipiu ne\'e.')
			unit['municipality'] = mun
		elif nivel == 'Postu':
			if not post:
				self.add_error('post', 'Postu Administrativu tenke hili.')
			elif membro.post_id != post.pk:
				self.add_error('membro', 'Membru ne\'e la hela iha postu ne\'e.')
			unit['post'] = post
		elif nivel == 'Suku':
			if not village:
				self.add_error('village', 'Suku tenke hili.')
			elif membro.village_id != village.pk:
				self.add_error('membro', 'Membru ne\'e la hela iha suku ne\'e.')
			unit['village'] = village
		elif nivel == 'Aldeia':
			if not aldeia:
				self.add_error('aldeia', 'Aldeia tenke hili.')
			elif membro.aldeia_id != aldeia.pk:
				self.add_error('membro', 'Membru ne\'e la hela iha aldeia ne\'e.')
			unit['aldeia'] = aldeia
		elif nivel == 'Organizasaun':
			unit['municipality'] = mun       # opsionál: filiál orgaun iha munisipiu (mamuk = nasionál)
			if not org:
				self.add_error('organizasaun', 'Orgaun/Movimentu tenke hili.')
			elif membro.organizasaun_id != org.pk:
				self.add_error('membro', 'Membru ne\'e la tama orgaun/movimentu ne\'e.')
			unit['organizasaun'] = org
		if self.group == roles.PRES_DEP and (nivel != 'Departamentu' or not unit['departamentu'] or unit['departamentu'].pk != self.fields['departamentu'].initial):
			raise ValidationError('Ita bele aloka deit iha departamentu rasik.')
		if self.group == roles.PRES_ORG:
			ok = (nivel == 'Organizasaun' and unit['organizasaun'] and unit['organizasaun'].pk == self._org_id) or \
				(nivel == 'Departamentu' and unit['departamentu'] and unit['departamentu'].organizasaun_id == self._org_id)
			if not ok:
				raise ValidationError('Ita bele aloka deit iha orgaun/movimentu rasik no nia departamentu.')
		if nivel == 'Departamentu' and unit['departamentu'] and unit['departamentu'].organizasaun_id \
				and membro.organizasaun_id != unit['departamentu'].organizasaun_id:
			self.add_error('membro', 'Departamentu ne\'e husi orgaun/movimentu, membru tenke tama orgaun/movimentu ne\'e.')
		cleaned.update(unit)
		if cleaned.get('data_termina') and cleaned.get('data_hahu') and cleaned['data_termina'] < cleaned['data_hahu']:
			self.add_error('data_termina', 'Data termina tenke depois data hahu.')
		if cleaned.get('ativu') == 'Sim' and not self.errors:
			qs = Alokasaun.objects.filter(nivel=nivel, ativu='Sim', **{k: v for k, v in unit.items()})
			if self.instance.pk:
				qs = qs.exclude(pk=self.instance.pk)
			if pozisaun == POZISAUN_BAIXA:
				if qs.filter(pozisaun=pozisaun, membro=membro).exists():
					raise ValidationError(f'{membro.nome} iha ona hanesan {pozisaun} iha unidade ne\'e.')
			else:
				atual = qs.filter(pozisaun=pozisaun).select_related('membro').first()
				if atual:
					raise ValidationError(f'{pozisaun} {nivel} ativu iha ona: {atual.membro.nome}. Halo nia la ativu uluk.')
		return cleaned


class AlokasaunTerminaForm(forms.ModelForm):
	"""Termina pozisaun: data no razaun (pozisaun sai la ativu, la hamoos, historia mantein)."""
	data_termina = forms.DateField(label="Data Termina", widget=DateInput())

	class Meta:
		model = Alokasaun
		fields = ['data_termina', 'reason']

	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.fields['reason'].required = True
		self.fields['reason'].label = 'Razaun'
		self.helper = FormHelper()
		self.helper.form_method = 'post'
		self.helper.layout = Layout(
			Row(
				Column('data_termina', css_class='form-group col-md-4 mb-0'),
				Column('reason', css_class='form-group col-md-8 mb-0'),
				css_class='form-row'
			),
			HTML(BTN_CANCEL),
			HTML(BTN_SAVE)
		)

	def clean_data_termina(self):
		d = self.cleaned_data['data_termina']
		if self.instance.data_hahu and d < self.instance.data_hahu:
			raise ValidationError('Data termina la bele molok data hahu.')
		return d
