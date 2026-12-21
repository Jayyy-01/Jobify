
import django.db.models.deletion
from django.db import migrations, models


def copy_existing_users(apps, schema_editor):
    Customer = apps.get_model('jobapp', 'Customer')
    User = apps.get_model('auth', 'User')
    Profile = apps.get_model('jobapp', 'JobSeekerProfile')

    database = schema_editor.connection.alias

    for user in User.objects.using(database).all():
        profile = Profile.objects.using(database).filter(
            user_id=user.id
        ).first()

        Customer.objects.using(database).create(
            id=user.id,
            username=user.username,
            password=user.password,
            email=(user.email or '')[:50],
            mobile=profile.mobile if profile else '',
            address=profile.address if profile else ''
        )


class Migration(migrations.Migration):

    dependencies = [
        ('jobapp', '0001_initial'),
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [

        migrations.CreateModel(
            name='Customer',
            fields=[
                ('id', models.BigAutoField(
                    auto_created=True,
                    primary_key=True,
                    serialize=False,
                    verbose_name='ID'
                )),
                ('username', models.CharField(max_length=100)),
                ('password', models.CharField(max_length=128)),
                ('email', models.CharField(max_length=50)),
                ('mobile', models.CharField(max_length=10)),
                ('address', models.CharField(max_length=100)),
            ],
        ),

        migrations.RunPython(
            copy_existing_users,
            migrations.RunPython.noop
        ),

        migrations.AddField(
            model_name='job',
            name='customer',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                to='jobapp.customer'
            ),
        ),

        migrations.RemoveConstraint(
            model_name='savedjob',
            name='unique_saved_job_per_customer',
        ),

        migrations.AlterField(
            model_name='savedjob',
            name='customer',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='saved_jobs',
                to='jobapp.customer'
            ),
        ),

        migrations.RemoveConstraint(
            model_name='jobapplication',
            name='unique_job_application_per_applicant',
        ),

        migrations.RemoveField(
            model_name='jobapplication',
            name='applicant',
        ),

        migrations.RemoveField(
            model_name='jobapplication',
            name='resume',
        ),

        migrations.RenameField(
            model_name='jobapplication',
            old_name='application_date',
            new_name='applied_at',
        ),

        migrations.AddField(
            model_name='jobapplication',
            name='customer',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='applications',
                to='jobapp.customer'
            ),
        ),

        migrations.AlterField(
            model_name='jobapplication',
            name='status',
            field=models.CharField(
                choices=[
                    ('PENDING', 'Pending'),
                    ('ACCEPTED', 'Accepted'),
                    ('REJECTED', 'Rejected'),
                ],
                default='PENDING',
                max_length=20
            ),
        ),

        migrations.AlterField(
            model_name='jobapplication',
            name='customer',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='applications',
                to='jobapp.customer'
            ),
        ),

        migrations.AlterUniqueTogether(
            name='savedjob',
            unique_together={('customer', 'job')},
        ),

        migrations.AlterUniqueTogether(
            name='jobapplication',
            unique_together={('customer', 'job')},
        ),

        migrations.AlterModelOptions(
            name='jobapplication',
            options={'ordering': ['-applied_at']},
        ),

        migrations.RemoveField(
            model_name='job',
            name='created_at',
        ),

        migrations.RemoveField(
            model_name='job',
            name='created_by',
        ),

        migrations.DeleteModel(
            name='JobSeekerProfile',
        ),
    ]
