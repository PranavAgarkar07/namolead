from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("opportunities", "0007_teammember_email_teammember_portfolio_url_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="opportunitypage",
            name="apply_method",
            field=models.CharField(
                choices=[
                    ("direct", "Direct official link"),
                    ("dm", "DM NamoLead on Instagram"),
                ],
                default="direct",
                help_text=(
                    "Direct: send visitors to the official application page. "
                    "DM: show instructions to message @namoleads on Instagram instead."
                ),
                max_length=16,
            ),
        ),
        migrations.AddField(
            model_name="opportunitypage",
            name="dm_instructions",
            field=models.TextField(
                blank=True,
                default="",
                help_text=(
                    "Optional text shown above the DM button. Leave blank to use "
                    "the default: message @namoleads with the role title and a "
                    "short intro."
                ),
                max_length=1000,
            ),
        ),
        migrations.AddField(
            model_name="opportunitypage",
            name="is_industry_partner",
            field=models.BooleanField(
                default=False,
                help_text=(
                    "Show an 'Industry & Career Partner' badge on the card and "
                    "post page."
                ),
            ),
        ),
        migrations.AlterField(
            model_name="opportunitypage",
            name="apply_url",
            field=models.URLField(
                blank=True,
                help_text=(
                    "Official application URL. Required for direct-apply posts; "
                    "leave blank when the application method is DM."
                ),
            ),
        ),
    ]
