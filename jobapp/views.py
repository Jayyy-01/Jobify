
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.db.models import Q
from django.utils import timezone
from datetime import date
from .models import Job, Customer


# ==========================================
# HOME
# ==========================================

def index(request):
    return render(request, 'jobapp/index.html')


# ==========================================
# CUSTOMER SIGNUP
# ==========================================

def open_signup(request):
    return render(request, 'jobapp/signup.html')


def signup(request):
    if request.method == 'POST':

        username = request.POST.get('name')
        password = request.POST.get('password')
        email = request.POST.get('email_field')
        mobile = request.POST.get('phone')
        address = request.POST.get('address')

        if Customer.objects.filter(username=username).exists():
            return HttpResponse("Duplicate username!")

        Customer.objects.create(
            username=username,
            password=password,
            email=email,
            mobile=mobile,
            address=address
        )

        return HttpResponse("Signup Successful!")

    return redirect('open_signup')


# ==========================================
# CUSTOMER SIGNIN
# ==========================================

def open_signin(request):
    return render(request, 'jobapp/signin.html')



def signin(request):

    if request.method == 'POST':

        username = request.POST.get('name')
        password = request.POST.get('password')

        try:
            customer = Customer.objects.get(username=username)

            if customer.password != password:
                return HttpResponse("Invalid password!")

            request.session['customer_id'] = customer.id
            request.session['username'] = customer.username

            if username.lower() == 'admin':
                return redirect('admin_home')

            else:
                return redirect('jobseeker_home')

        except Customer.DoesNotExist:
            return HttpResponse("Please signup before Signin...")

    return redirect('open_signin')



# ==========================================
# ADMIN / JOB SEEKER HOME
# ==========================================

def admin_home(request):
    return render(request, 'jobapp/admin_home.html')


# def jobseeker_home(request):
#     job = Job.objects.all().order_by('-id')
#     username = request.session.get('username')
#     return render(request, 'jobapp/jobseeker_home.html', {'job': job,'today': date.today(), 'username': username})

# def jobseeker_home(request):
#     jobs = Job.objects.all().order_by('-id')
#     username = request.session.get('username')
#     return render(request, 'jobapp/jobseeker_home.html', {'jobs': jobs, 'today': date.today(), 'username': username})

def jobseeker_home(request):
    jobs = Job.objects.all().order_by('-id')
    username = request.session.get('username')

    return render(request, 'jobapp/jobseeker_home.html', {
        'jobs': jobs,
        'today': date.today(),
        'username': username
    })


def signout(request):
    request.session.flush()
    return redirect('open_signin')


# ==========================================
# ADD JOB
# ==========================================

def open_add_job(request):
    return render(request, 'jobapp/add_job.html')


def add_job(request):

    if request.method == 'POST':

        job_title = request.POST.get('job_title')
        company_name = request.POST.get('company_name')
        job_role = request.POST.get('job_role')
        employement_type = request.POST.get('employement_type')
        experienced_required = request.POST.get('experienced_required')
        job_location = request.POST.get('job_location')
        salary = request.POST.get('salary')
        no_of_openings = request.POST.get('no_of_openings')
        application_deadline = request.POST.get('application_deadline')
        job_status = request.POST.get('job_status')
        required_skills = request.POST.get('required_skills')
        apply_link = request.POST.get('apply_link')
        company_logo = request.POST.get('company_logo') or ''
        job_description = request.POST.get('job_description')

        # Multiple jobs can belong to the same company.
        Job.objects.create(
            job_title=job_title,
            company_name=company_name,
            job_role=job_role,
            employement_type=employement_type,
            experienced_required=experienced_required,
            job_location=job_location,
            salary=salary,
            no_of_openings=no_of_openings,
            application_deadline=application_deadline,
            job_status=job_status,
            required_skills=required_skills,
            apply_link=apply_link,
            company_logo=company_logo,
            job_description=job_description
        )

        messages.success(request, 'Job added successfully!')

        return redirect('show_job')

    return render(request, 'jobapp/add_job.html')


# ==========================================
# HELPER: CHECK JOB STATUS
# ==========================================

def check_job_active(job):

    today = timezone.localdate()

    if str(job.job_status).lower() != 'active':
        return False

    if job.application_deadline and job.application_deadline < today:
        return False

    return True


# ==========================================
# SHOW ALL POSTED JOBS
# ==========================================

def show_job(request):

    jobs = Job.objects.all().order_by('-id')

    return render(
        request,
        'jobapp/show_job.html',
        {'jobs': jobs}
    )

# ==========================================
# UPDATE JOB
# ==========================================

def open_update_job(request, job_id):

    job = get_object_or_404(Job, id=job_id)

    return render(
        request,
        'jobapp/update_job.html',
        {'job': job}
    )


def update_job(request, job_id):

    job = get_object_or_404(Job, id=job_id)

    if request.method == 'POST':

        job.job_title = request.POST.get('job_title')
        job.company_name = request.POST.get('company_name')
        job.job_role = request.POST.get('job_role')
        job.employement_type = request.POST.get('employement_type')
        job.experienced_required = request.POST.get('experienced_required')
        job.job_location = request.POST.get('job_location')
        job.salary = request.POST.get('salary')
        job.no_of_openings = request.POST.get('no_of_openings')
        job.application_deadline = request.POST.get('application_deadline')
        job.job_status = request.POST.get('job_status')
        job.required_skills = request.POST.get('required_skills')
        job.apply_link = request.POST.get('apply_link')
        job.company_logo = request.POST.get('company_logo') or ''
        job.job_description = request.POST.get('job_description')

        job.save()

        messages.success(request, 'Job updated successfully!')

        return redirect('show_job')

    return render(
        request,
        'jobapp/update_job.html',
        {'job': job}
    )


# ==========================================
# DELETE CONFIRMATION PAGE
# ==========================================

def open_delete_job(request, job_id):

    job = get_object_or_404(Job, id=job_id)

    return render(
        request,
        'jobapp/delete_job.html',
        {'job': job}
    )


# ==========================================
# COMPANY-WISE JOB MANAGEMENT
# ==========================================


def manage_company_jobs(request, job_id):

    selected_job = get_object_or_404(Job, id=job_id)
    company_name = selected_job.company_name

    all_company_jobs = Job.objects.filter(
        company_name__iexact=company_name
    ).order_by('-id')

    total_jobs = all_company_jobs.count()

    search_query = request.GET.get('search', '').strip()
    status_filter = request.GET.get('status', 'all')

    jobs = all_company_jobs

    # Search
    if search_query:
        jobs = jobs.filter(
            Q(job_title__icontains=search_query) |
            Q(job_role__icontains=search_query) |
            Q(job_location__icontains=search_query) |
            Q(required_skills__icontains=search_query)
        )

    # Calculate statistics
    active_jobs = 0
    inactive_jobs = 0

    for job in all_company_jobs:
        if check_job_active(job):
            active_jobs += 1
        else:
            inactive_jobs += 1

    # Filter jobs
    filtered_jobs = []

    for job in jobs:

        job_active = check_job_active(job)

        if status_filter == 'active' and not job_active:
            continue

        if status_filter == 'inactive' and job_active:
            continue

        filtered_jobs.append({
            'job': job,
            'is_active': job_active
        })

    context = {
        'company_name': company_name,
        'company_job_id': selected_job.id,
        'jobs': filtered_jobs,
        'total_jobs': total_jobs,
        'active_jobs': active_jobs,
        'inactive_jobs': inactive_jobs,
        'search_query': search_query,
        'status_filter': status_filter,
        'today': timezone.localdate()
    }

    return render(
        request,
        'jobapp/manage_company_jobs.html',
        context
    )


# ==========================================
# ACTIVATE / DEACTIVATE JOB
# ==========================================

@require_POST
def toggle_job_status(request, job_id):

    job = get_object_or_404(Job, id=job_id)

    if check_job_active(job):

        job.job_status = 'Inactive'

    else:

        today = timezone.localdate()

        if (
            job.application_deadline
            and job.application_deadline < today
        ):

            messages.error(
                request,
                'Cannot activate this job because its deadline has expired.'
            )

            return redirect(
                'jobapp/manage_company_jobs',
                job_id=job.id
            )

        job.job_status = 'Active'

    job.save(update_fields=['job_status'])

    messages.success(
        request,
        'Job status updated successfully!'
    )

    return redirect(
        'jobapp/manage_company_jobs',
        job_id=job.id
    )


# ==========================================
# DELETE JOB
# ==========================================

@require_POST
def delete_job(request, job_id):

    job = get_object_or_404(Job, id=job_id)

    company_name = job.company_name

    # Delete selected job
    job.delete()

    # Check whether the company has other jobs
    remaining_job = Job.objects.filter(
        company_name__iexact=company_name
    ).first()

    messages.success(
        request,
        'Job deleted successfully!'
    )

    if remaining_job:

        return redirect(
            'jobapp/manage_company_jobs',
            job_id=remaining_job.id
        )

    return redirect('show_job')


def open_view_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    return render(request, 'jobapp/view_job.html', {'job': job})


def open_save_job(request, job_id):
    customer_id = request.session.get('customer_id')

    if not customer_id:
        messages.error(request, 'Please sign in first.')
        return redirect('open_signin')

    saved_jobs = request.session.get('saved_jobs', [])

    if job_id not in saved_jobs:
        saved_jobs.append(job_id)
        request.session['saved_jobs'] = saved_jobs
        messages.success(request, 'Job saved successfully!')
    else:
        messages.info(request, 'You have already saved this job.')

    return redirect('jobseeker_home')


def open_apply_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)

    if not request.session.get('customer_id'):
        messages.error(request, 'Please sign in first.')
        return redirect('open_signin')

    if not job.is_active:
        messages.error(request, 'This job is no longer accepting applications.')
        return redirect('jobseeker_home')

    if job.apply_link:
        return redirect(job.apply_link)

    messages.warning(request, 'No application link is available.')
    return redirect('jobseeker_home')

def open_view_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)

    saved_jobs = request.session.get('saved_jobs', [])
    is_saved = job.id in saved_jobs

    return render(request, 'jobapp/job_details.html', {
        'job': job,
        'is_saved': is_saved
    })


def open_save_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)

    if not request.session.get('customer_id'):
        messages.error(request, 'Please sign in first.')
        return redirect('open_signin')

    saved_jobs = request.session.get('saved_jobs', [])

    if job.id not in saved_jobs:
        saved_jobs.append(job.id)
        request.session['saved_jobs'] = saved_jobs
        messages.success(request, 'Job saved successfully!')
    else:
        messages.info(request, 'This job is already saved.')

    return redirect('open_view_job', job_id=job.id)


def remove_saved_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)

    saved_jobs = request.session.get('saved_jobs', [])

    if job.id in saved_jobs:
        saved_jobs.remove(job.id)
        request.session['saved_jobs'] = saved_jobs
        messages.success(request, 'Job removed from saved jobs.')
    else:
        messages.info(request, 'This job is not in your saved jobs.')

    return redirect('open_view_job', job_id=job.id)


def open_apply_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)

    if not request.session.get('customer_id'):
        messages.error(request, 'Please sign in first.')
        return redirect('open_signin')

    if not job.is_active:
        messages.error(request, 'This job is no longer accepting applications.')
        return redirect('jobseeker_home')

    if job.apply_link:
        apply_url = job.apply_link.strip()

        if not apply_url.startswith(('http://', 'https://')):
            apply_url = 'https://' + apply_url

        return redirect(apply_url)

    messages.error(request, 'Application website is not available for this job.')
    return redirect('jobseeker_home')

    
def open_saved_jobs(request):
    if not request.session.get('customer_id'):
        messages.error(request, 'Please sign in first.')
        return redirect('open_signin')

    saved_job_ids = request.session.get('saved_jobs', [])

    jobs = Job.objects.filter(id__in=saved_job_ids)

    return render(request, 'jobapp/saved_jobs.html', {
        'jobs': jobs,
        'username': request.session.get('username')
    }) 
