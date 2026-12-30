
from django.urls import path
from . import views


urlpatterns = [
    path('', views.index, name='index'),

    # Signup and signin
    path('open_signup/', views.open_signup, name='open_signup'),
    path('signup/', views.signup, name='signup'),
    path('open_signin/', views.open_signin, name='open_signin'),
    path('signin/', views.signin, name='signin'),
    path('signout/', views.signout, name='signout'),

    # Home pages
    path('jobseeker_home/', views.jobseeker_home, name='jobseeker_home'),
    path('admin_home/', views.admin_home, name='admin_home'),

    # Add and display jobs
    path('open_add_job/', views.open_add_job, name='open_add_job'),
    path('add_job/', views.add_job, name='add_job'),
    path('show_job/', views.show_job, name='show_job'),

    # Manage company jobs
    path('manage_company_jobs/<int:job_id>/', views.manage_company_jobs, name='manage_company_jobs'),
    path('manage_job/<int:job_id>/', views.manage_company_jobs, name='manage_job'),

    # Update jobs
    path('open_update_job/<int:job_id>/', views.open_update_job, name='open_update_job'),
    path('update_job/<int:job_id>/', views.update_job, name='update_job'),

    # Delete jobs
    path('open_delete_job/<int:job_id>/', views.open_delete_job, name='open_delete_job'),
    path('delete_job/<int:job_id>/', views.delete_job, name='delete_job'),

    # Job status
    path('toggle_job_status/<int:job_id>/', views.toggle_job_status, name='toggle_job_status'),

    # Job seeker actions
    path('open_view_job/<int:job_id>/', views.open_view_job, name='open_view_job'),
    path('open_save_job/<int:job_id>/', views.open_save_job, name='open_save_job'),
    path('remove_saved_job/<int:job_id>/', views.remove_saved_job, name='remove_saved_job'),
    path('open_apply_job/<int:job_id>/', views.open_apply_job, name='open_apply_job'),

    # Saved jobs and applications
    path('open_saved_jobs/', views.open_saved_jobs, name='open_saved_jobs'),
    path('open_applied_jobs/', views.open_applied_jobs, name='open_applied_jobs'),
    path('open_applications/', views.open_applications, name='open_applications'),
    path('update_application_status/<int:application_id>/', views.update_application_status, name='update_application_status'),
    path('chatbot_search/', views.chatbot_search, name='chatbot_search'),
    path('chatbot_message/', views.chatbot_message, name='chatbot_message'),
]
