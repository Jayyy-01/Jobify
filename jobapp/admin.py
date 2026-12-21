from django.contrib import admin
from .models import Customer, Job, SavedJob, JobApplication


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('id', 'username', 'email', 'mobile')


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ('id', 'job_title', 'company_name', 'job_status', 'application_deadline')


@admin.register(SavedJob)
class SavedJobAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer', 'job', 'saved_at')


@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer', 'job', 'applied_at', 'status')
    list_filter = ('status',)
