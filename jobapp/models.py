
from django.db import models
from django.utils import timezone


class Customer(models.Model):

    username = models.CharField(max_length=100)
    password = models.CharField(max_length=128)
    # password = models.CharField(max_length=12)
    email = models.CharField(max_length=50)
    mobile = models.CharField(max_length=10)
    address = models.CharField(max_length=100)

    def __str__(self):
        return self.username


class Job(models.Model):

    CATEGORIES = [
        ('FULL-TIME', 'full-time'),
        ('PART-TIME', 'part-time'),
        ('INTERNSHIP', 'internship'),
        ('CONTRACT', 'contract'),
    ]

    STATUS = [
        ('ACTIVE', 'active'),
        ('INACTIVE', 'inactive'),
    ]

    job_title = models.CharField(max_length=100)
    company_name = models.CharField(max_length=50)
    job_role = models.CharField(max_length=100)

    employement_type = models.CharField(
        max_length=20,
        choices=CATEGORIES,
        default='FULL-TIME'
    )

    experienced_required = models.CharField(max_length=100)
    job_location = models.CharField(max_length=100)
    salary = models.CharField(max_length=100)
    no_of_openings = models.IntegerField()
    application_deadline = models.DateField()

    job_status = models.CharField(
        max_length=20,
        choices=STATUS,
        default='ACTIVE'
    )

    required_skills = models.CharField(max_length=100)
    apply_link = models.URLField(max_length=500, blank=True)
    company_logo = models.URLField(max_length=500, blank=True)
    job_description = models.TextField()

    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    def __str__(self):
        return self.job_title

    @property
    def is_active(self):
        status = str(self.job_status).strip().lower()

        deadline_valid = (
            not self.application_deadline
            or self.application_deadline >= timezone.localdate()
        )

        return status == "active" and deadline_valid


    @property
    def display_status(self):
        return "Active" if self.is_active else "Inactive"


class SavedJob(models.Model):

    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name='saved_jobs'
    )

    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE,
        related_name='saved_by'
    )

    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('customer', 'job')

    def __str__(self):
        return f"{self.customer.username} - {self.job.job_title}"



class JobApplication(models.Model):

    STATUS = [
        ('APPLIED', 'Applied'),
        ('UNDER_REVIEW', 'Under Review'),
        ('SHORTLISTED', 'Shortlisted'),
        ('INTERVIEW', 'Interview'),
        ('REJECTED', 'Rejected'),
        ('SELECTED', 'Selected'),
    ]

    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name='applications'
    )

    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE,
        related_name='applications'
    )

    applied_at = models.DateTimeField(auto_now_add=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS,
        default='APPLIED'
    )

    class Meta:
        unique_together = ('customer', 'job')
        ordering = ['-applied_at']

    def __str__(self):
        return f"{self.customer.username} - {self.job.job_title}"


class ApplicationStatusHistory(models.Model):

    application = models.ForeignKey(
        JobApplication,
        on_delete=models.CASCADE,
        related_name='status_history'
    )

    old_status = models.CharField(
        max_length=20,
        blank=True
    )

    new_status = models.CharField(
        max_length=20,
        choices=JobApplication.STATUS
    )

    changed_by = models.ForeignKey(
        Customer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='application_status_updates'
    )

    note = models.TextField(blank=True)

    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['changed_at']

    def __str__(self):
        return (
            f"{self.application} - "
            f"{self.new_status}"
        )