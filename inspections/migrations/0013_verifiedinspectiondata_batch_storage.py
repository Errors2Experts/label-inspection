from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('inspections', '0012_verifiedinspectiondata_barcode_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='verifiedinspectiondata',
            name='batch_number',
            field=models.CharField(blank=True, help_text='Batch / lot / code number printed on the pack.', max_length=100),
        ),
        migrations.AddField(
            model_name='verifiedinspectiondata',
            name='storage_instructions',
            field=models.TextField(blank=True, help_text='Storage instructions printed on the pack.'),
        ),
    ]
