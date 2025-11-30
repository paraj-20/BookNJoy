# Generated manually
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0002_slot'),
    ]

    operations = [
        migrations.AddField(
            model_name='turf',
            name='google_map_link',
            field=models.URLField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='turf',
            name='photo',
            field=models.ImageField(blank=True, null=True, upload_to='turfs/photos/'),
        ),
    ]
