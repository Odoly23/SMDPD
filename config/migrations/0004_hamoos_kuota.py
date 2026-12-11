"""Hamoos modulu Kuota sampai ba raiz: tabela, content type/permisaun no rejistu migrasaun."""
from django.db import migrations


def hamoos_content_type(apps, schema_editor):
	ContentType = apps.get_model('contenttypes', 'ContentType')
	Permission = apps.get_model('auth', 'Permission')
	cts = ContentType.objects.filter(app_label='kuota')
	Permission.objects.filter(content_type__in=cts).delete()
	cts.delete()


class Migration(migrations.Migration):

	dependencies = [
		('config', '0003_audit_log'),
		('contenttypes', '0002_remove_content_type_name'),
		('auth', '0012_alter_user_first_name_max_length'),
	]

	operations = [
		migrations.RunSQL('DROP TABLE IF EXISTS kuota_kuota;', migrations.RunSQL.noop),
		migrations.RunPython(hamoos_content_type, migrations.RunPython.noop),
		migrations.RunSQL("DELETE FROM django_migrations WHERE app = 'kuota';", migrations.RunSQL.noop),
	]
