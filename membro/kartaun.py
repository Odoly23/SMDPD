"""Dadus ba kartaun membru (CR80): pozisaun, nu. militante no logo orgaun."""


def nu_militante(m):
	n = '{0:06d}'.format(m.pk)
	return n[:3] + ' ' + n[3:]


def label_pozisaun(utama):
	"""Naran pozisaun iha kartaun: 'Vice N' sai 'Vise Presidente' (Nasionál, Departamentu, Orgaun) ka 'Vise Koordenador' (Munisipiu to'o Aldeia)."""
	if not utama:
		return 'Membru'
	if utama.pozisaun.startswith('Vice'):
		return 'Vise Presidente' if utama.nivel in ('Nasional', 'Departamentu', 'Organizasaun') else 'Vise Koordenador'
	return utama.pozisaun


def data_kartaun(m, alokasauns):
	"""alokasauns: lista Alokasaun ativu ba membru ne'e (ho select_related departamentu__organizasaun, organizasaun)."""
	utama = next((a for a in alokasauns if a.pozisaun != 'Membru'), None) or next(iter(alokasauns), None)
	posisaun = label_pozisaun(utama)
	org = (utama.organizasaun if utama and utama.organizasaun_id else None) or (
		utama.departamentu.organizasaun if utama and utama.departamentu_id else None) or m.organizasaun
	if org:
		posisaun = '{0} - {1}'.format(posisaun, org.code)
	elif utama and utama.unit():
		posisaun = '{0} - {1}'.format(posisaun, utama.unit())
	return {'posisaun': posisaun, 'nu_militante': nu_militante(m), 'org_kode': org.code if org else '',
		'logo_org': org.logo.url if org and org.logo else None}
