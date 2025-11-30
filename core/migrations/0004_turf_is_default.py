# Generated manually
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0003_turf_photo_google_map'),
    ]

    operations = [
        migrations.AddField(
            model_name='turf',
            name='is_default',
            field=models.BooleanField(db_index=True, default=False),
        ),
    ]
