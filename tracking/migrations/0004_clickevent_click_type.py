from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tracking", "0003_delete_unlock"),
    ]

    operations = [
        migrations.AddField(
            model_name="clickevent",
            name="click_type",
            field=models.CharField(
                choices=[("apply", "Apply"), ("dm", "DM")],
                default="apply",
                help_text="Official application click or Instagram DM click.",
                max_length=16,
            ),
        ),
    ]
