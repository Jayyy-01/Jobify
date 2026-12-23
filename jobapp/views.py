
from datetime import date
from django.contrib import messages
from django.contrib.auth.hashers import make_password, check_password
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST
from .models import Job, Customer, SavedJob, JobApplication
from .chatbot import search_arbeitnow_jobs
from django.http import JsonResponse
from django.utils.html import strip_tags
from google import genai
import json, re

# ==========================================
# HELPER: GET SIGNED-IN CUSTOMER
# ==========================================

def get_logged_customer(request):
    customer_id = request.session.get('customer_id')

    if not customer_id:
        return None

    return Customer.objects.filter(id=customer_id).first()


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

        username = (
            request.POST.get('name')
            or request.POST.get('username')
        )

        password = request.POST.get('password')
        email = request.POST.get('email')
        mobile = request.POST.get('mobile')
        address = request.POST.get('address')

        if not all([username, password, email, mobile, address]):
            messages.error(request, 'Please fill in all fields.')
            return redirect('open_signup')

        if Customer.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return redirect('open_signup')

        Customer.objects.create(
            username=username,
            password=make_password(password),
            email=email,
            mobile=mobile,
            address=address
        )

        messages.success(
            request,
            'Registration successful! Please sign in.'
        )

        return redirect('open_signin')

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

            if not check_password(password, customer.password):
                messages.error(request, 'Invalid password.')
                return redirect('open_signin')

            request.session['customer_id'] = customer.id
            request.session['username'] = customer.username

            if username.lower() == 'admin':
                return redirect('admin_home')

            return redirect('jobseeker_home')

        except Customer.DoesNotExist:
            messages.error(
                request,
                'Please sign up before signing in.'
            )
            return redirect('open_signup')

    return redirect('open_signin')


# ==========================================
# ADMIN / JOB SEEKER HOME
# ==========================================


def admin_home(request):
    if not request.session.get('customer_id'):
        return redirect('open_signin')

    customer = get_logged_customer(request)

    if not customer or customer.username != 'admin':
        return redirect('open_signin')

    # Dashboard statistics
    total_jobs = Job.objects.count()

    active_jobs = Job.objects.filter(
        job_status__iexact='ACTIVE'
    ).count()

    total_applications = JobApplication.objects.count()

    registered_users = Customer.objects.exclude(
        username='admin'
    ).count()

    # Recent Jobify postings
    recent_jobs = Job.objects.order_by('-id')[:5]

    # External Arbeitnow jobs
    try:
        arbeitnow_jobs = search_arbeitnow_jobs('')
    except Exception as error:
        print("Arbeitnow error:", error)
        arbeitnow_jobs = []

    context = {
        'total_jobs': total_jobs,
        'active_jobs': active_jobs,
        'total_applications': total_applications,
        'registered_users': registered_users,
        'recent_jobs': recent_jobs,
        'arbeitnow_jobs': arbeitnow_jobs[:8],
        'arbeitnow_total': len(arbeitnow_jobs),
    }

    return render(request, 'jobapp/admin_home.html', context)


def open_applications(request):
    if not request.session.get('customer_id'):
        return redirect('open_signin')

    customer = get_logged_customer(request)

    if not customer or customer.username != 'admin':
        return redirect('open_signin')

    applications = JobApplication.objects.select_related(
        'customer', 'job'
    ).order_by('-applied_at')

    return render(
        request,
        'jobapp/open_applications.html',
        {'applications': applications}
    )


def jobseeker_home(request):
    jobs = Job.objects.all().order_by('-id')

    search = request.GET.get('search', '').strip()
    location = request.GET.get('location', '').strip()
    skills = request.GET.get('skills', '').strip()
    experience = request.GET.get('experience', '').strip()
    employment_type = request.GET.get('employment_type', '').strip()

    if search:
        jobs = jobs.filter(
            Q(job_title__icontains=search) |
            Q(company_name__icontains=search) |
            Q(job_role__icontains=search)
        )

    if location:
        jobs = jobs.filter(
            job_location__icontains=location
        )

    if skills:
        jobs = jobs.filter(
            required_skills__icontains=skills
        )

    if experience:
        jobs = jobs.filter(
            experienced_required__icontains=experience
        )

    if employment_type:
        jobs = jobs.filter(
            employement_type=employment_type
        )

    customer = get_logged_customer(request)

    saved_job_ids = []

    if customer:
        saved_job_ids = list(
            SavedJob.objects.filter(customer=customer)
            .values_list('job_id', flat=True)
        )

    return render(request, 'jobapp/jobseeker_home.html', {
        'jobs': jobs,
        'username': request.session.get('username'),
        'saved_job_ids': saved_job_ids,
        'today': date.today(),
        'search': search,
        'location': location,
        'skills': skills,
        'experience': experience,
        'employment_type': employment_type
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

        customer = get_logged_customer(request)

        Job.objects.create(
            job_title=request.POST.get('job_title'),
            company_name=request.POST.get('company_name'),
            job_role=request.POST.get('job_role'),
            employement_type=request.POST.get('employement_type'),
            experienced_required=request.POST.get('experienced_required'),
            job_location=request.POST.get('job_location'),
            salary=request.POST.get('salary'),
            no_of_openings=request.POST.get('no_of_openings'),
            application_deadline=request.POST.get('application_deadline'),
            job_status=request.POST.get('job_status'),
            required_skills=request.POST.get('required_skills'),
            apply_link=request.POST.get('apply_link'),
            company_logo=request.POST.get('company_logo') or '',
            job_description=request.POST.get('job_description'),
            customer=customer
        )

        messages.success(request, 'Job added successfully!')
        return redirect('show_job')

    return render(request, 'jobapp/add_job.html')


# ==========================================
# HELPER: CHECK JOB STATUS
# ==========================================

def check_job_active(job):
    today = timezone.localdate()

    if str(job.job_status).strip().lower() != 'active':
        return False

    if job.application_deadline and job.application_deadline < today:
        return False

    return True


# ==========================================
# SHOW ALL POSTED JOBS
# ==========================================

def show_job(request):
    jobs = Job.objects.all().order_by('-id')

    return render(request, 'jobapp/show_job.html', {
        'jobs': jobs
    })


# ==========================================
# UPDATE JOB
# ==========================================

def open_update_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)

    return render(request, 'jobapp/update_job.html', {
        'job': job
    })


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

    return render(request, 'jobapp/update_job.html', {
        'job': job
    })


# ==========================================
# DELETE CONFIRMATION PAGE
# ==========================================

def open_delete_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)

    return render(request, 'jobapp/delete_job.html', {
        'job': job
    })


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

    if search_query:
        jobs = jobs.filter(
            Q(job_title__icontains=search_query) |
            Q(job_role__icontains=search_query) |
            Q(job_location__icontains=search_query) |
            Q(required_skills__icontains=search_query)
        )

    active_jobs = 0
    inactive_jobs = 0

    for job in all_company_jobs:
        if check_job_active(job):
            active_jobs += 1
        else:
            inactive_jobs += 1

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
        job.job_status = 'INACTIVE'

    else:
        today = timezone.localdate()

        if job.application_deadline and job.application_deadline < today:
            messages.error(
                request,
                'Cannot activate this job because its deadline has expired.'
            )
            return redirect(
                'manage_company_jobs',
                job_id=job.id
            )

        job.job_status = 'ACTIVE'

    job.save(update_fields=['job_status'])

    messages.success(
        request,
        'Job status updated successfully!'
    )

    return redirect(
        'manage_company_jobs',
        job_id=job.id
    )


# ==========================================
# DELETE JOB
# ==========================================

@require_POST
def delete_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    company_name = job.company_name

    job.delete()

    remaining_job = Job.objects.filter(
        company_name__iexact=company_name
    ).first()

    messages.success(request, 'Job deleted successfully!')

    if remaining_job:
        return redirect(
            'manage_company_jobs',
            job_id=remaining_job.id
        )

    return redirect('show_job')


# ==========================================
# VIEW JOB DETAILS
# ==========================================

def open_view_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    customer = get_logged_customer(request)

    is_saved = False

    if customer:
        is_saved = SavedJob.objects.filter(
            customer=customer,
            job=job
        ).exists()

    return render(request, 'jobapp/job_details.html', {
        'job': job,
        'is_saved': is_saved
    })


# ==========================================
# SAVE JOB
# ==========================================

def open_save_job(request, job_id):
    customer = get_logged_customer(request)

    if not customer:
        messages.error(request, 'Please sign in first.')
        return redirect('open_signin')

    job = get_object_or_404(Job, id=job_id)

    saved_job, created = SavedJob.objects.get_or_create(
        customer=customer,
        job=job
    )

    if created:
        messages.success(request, 'Job saved successfully!')
    else:
        messages.info(request, 'You have already saved this job.')

    return redirect('open_view_job', job_id=job.id)


# ==========================================
# REMOVE SAVED JOB
# ==========================================

def remove_saved_job(request, job_id):
    customer = get_logged_customer(request)

    if not customer:
        messages.error(request, 'Please sign in first.')
        return redirect('open_signin')

    job = get_object_or_404(Job, id=job_id)

    SavedJob.objects.filter(
        customer=customer,
        job=job
    ).delete()

    messages.success(request, 'Job removed from saved jobs.')

    return redirect('open_saved_jobs')


# ==========================================
# VIEW SAVED JOBS
# ==========================================

def open_saved_jobs(request):
    customer = get_logged_customer(request)

    if not customer:
        messages.error(request, 'Please sign in first.')
        return redirect('open_signin')

    saved_jobs = SavedJob.objects.filter(
        customer=customer
    ).select_related('job').order_by('-saved_at')

    jobs = [saved_job.job for saved_job in saved_jobs]

    return render(request, 'jobapp/saved_jobs.html', {
        'saved_jobs': saved_jobs,
        'jobs': jobs,
        'username': customer.username
    })


# ==========================================
# APPLY FOR JOB
# ==========================================

def open_apply_job(request, job_id):
    customer = get_logged_customer(request)

    if not customer:
        messages.error(request, 'Please sign in first.')
        return redirect('open_signin')

    job = get_object_or_404(Job, id=job_id)

    if not check_job_active(job):
        messages.error(
            request,
            'This job is no longer accepting applications.'
        )
        return redirect('jobseeker_home')

    application, created = JobApplication.objects.get_or_create(
        customer=customer,
        job=job
    )

    if created:
        messages.success(
            request,
            'Your application has been recorded.'
        )
    else:
        messages.info(
            request,
            'You have already applied for this job.'
        )

    if job.apply_link:
        apply_url = job.apply_link.strip()

        if not apply_url.startswith(('http://', 'https://')):
            apply_url = 'https://' + apply_url

        return redirect(apply_url)

    messages.warning(
        request,
        'Your application is recorded, but no external application link is available.'
    )

    return redirect('open_applied_jobs')


# ==========================================
# VIEW MY APPLICATIONS
# ==========================================

def open_applied_jobs(request):
    customer = get_logged_customer(request)

    if not customer:
        messages.error(request, 'Please sign in first.')
        return redirect('open_signin')

    applications = JobApplication.objects.filter(
        customer=customer
    ).select_related('job').order_by('-applied_at')

    return render(request, 'jobapp/applied_jobs.html', {
        'applications': applications,
        'username': customer.username
    })



@require_POST
def chatbot_search(request):
    if not request.session.get('customer_id'):
        return JsonResponse(
            {'error': 'Please sign in to search for jobs.'},
            status=401
        )

    customer = get_logged_customer(request)

    if not customer:
        return JsonResponse(
            {'error': 'Invalid session. Please sign in again.'},
            status=401
        )

    keyword = request.POST.get('keyword', '').strip()

    if len(keyword) < 2:
        return JsonResponse(
            {'error': 'Please enter at least 2 characters.'},
            status=400
        )

    # Search Jobify database.
    local_jobs = Job.objects.filter(
        Q(job_title__icontains=keyword) |
        Q(company_name__icontains=keyword) |
        Q(job_role__icontains=keyword) |
        Q(job_location__icontains=keyword) |
        Q(required_skills__icontains=keyword) |
        Q(job_description__icontains=keyword)
    ).order_by('-id')[:20]

    local_results = []

    for job in local_jobs:
        is_active = check_job_active(job)

        local_results.append({
            'source': 'Jobify',
            'title': job.job_title,
            'company': job.company_name,
            'location': job.job_location,
            'employment_type': job.get_employement_type_display(),
            'salary': str(job.salary),
            'skills': job.required_skills,
            'description': strip_tags(
                job.job_description or ''
            )[:500],
            'apply_link': job.apply_link,
            'status': 'Active' if is_active else 'Inactive',
            'experience': job.experienced_required,
            'deadline': str(job.application_deadline or '')
        })

    # Search cached external Arbeitnow jobs.
    external_results = []
    seen_urls = set()

    external_jobs = search_arbeitnow_jobs('')
    search_keyword = keyword.lower()

    for job in external_jobs:
        searchable_text = ' '.join([
            job.get('title', ''),
            job.get('company_name', ''),
            job.get('location', ''),
            ' '.join(job.get('tags', [])),
            ' '.join(job.get('job_types', [])),
            strip_tags(job.get('description', ''))
        ]).lower()

        if search_keyword not in searchable_text:
            continue

        url = job.get('url', '')

        if url and url in seen_urls:
            continue

        if url:
            seen_urls.add(url)

        external_results.append({
            'source': 'Arbeitnow',
            'title': job.get('title', ''),
            'company': job.get('company_name', ''),
            'location': job.get('location', ''),
            'employment_type': ', '.join(
                job.get('job_types', [])
            ),
            'salary': '',
            'skills': ', '.join(job.get('tags', [])),
            'description': strip_tags(
                job.get('description', '')
            )[:500],
            'apply_link': url,
            'status': 'Unverified',
            'experience': 'Not specified',
            'deadline': 'Not specified'
        })

        if len(external_results) >= 20:
            break

    return JsonResponse({
        'keyword': keyword,
        'local_jobs': local_results,
        'external_jobs': external_results,
        'total_results': (
            len(local_results) + len(external_results)
        )
    })


@require_POST
def chatbot_search(request):
    if not request.session.get('customer_id'):
        return JsonResponse(
            {'error': 'Please sign in to search for jobs.'},
            status=401
        )

    customer = get_logged_customer(request)

    if not customer:
        return JsonResponse(
            {'error': 'Invalid session. Please sign in again.'},
            status=401
        )

    keyword = request.POST.get('keyword', '').strip()

    if len(keyword) < 2:
        return JsonResponse(
            {'error': 'Please enter at least 2 characters.'},
            status=400
        )

    # Search Jobify database.
    local_jobs = Job.objects.filter(
        Q(job_title__icontains=keyword) |
        Q(company_name__icontains=keyword) |
        Q(job_role__icontains=keyword) |
        Q(job_location__icontains=keyword) |
        Q(required_skills__icontains=keyword) |
        Q(job_description__icontains=keyword)
    ).order_by('-id').distinct()[:20]

    local_results = []

    for job in local_jobs:
        is_active = check_job_active(job)

        local_results.append({
            'source': 'Jobify',
            'title': job.job_title,
            'company': job.company_name,
            'location': job.job_location,
            'employment_type': job.get_employement_type_display(),
            'salary': str(job.salary),
            'skills': job.required_skills,
            'description': strip_tags(
                job.job_description or ''
            )[:500],
            'apply_link': job.apply_link,
            'status': 'Active' if is_active else 'Inactive',
            'experience': job.experienced_required,
            'deadline': str(job.application_deadline or '')
        })

    # Fetch external Arbeitnow jobs once.
    external_results = []
    seen_urls = set()

    external_jobs = search_arbeitnow_jobs('')

    search_keyword = keyword.lower()

    for job in external_jobs:

        searchable_text = ' '.join([
            job.get('title', ''),
            job.get('company_name', ''),
            job.get('location', ''),
            ' '.join(job.get('tags', [])),
            ' '.join(job.get('job_types', [])),
            strip_tags(job.get('description', ''))
        ]).lower()

        if search_keyword not in searchable_text:
            continue

        url = job.get('url', '')

        if url in seen_urls:
            continue

        seen_urls.add(url)

        external_results.append({
            'source': 'Arbeitnow',
            'title': job.get('title', ''),
            'company': job.get('company_name', ''),
            'location': job.get('location', ''),
            'employment_type': ', '.join(
                job.get('job_types', [])
            ),
            'salary': '',
            'skills': ', '.join(job.get('tags', [])),
            'description': strip_tags(
                job.get('description', '')
            )[:500],
            'apply_link': url,
            'status': 'Unverified',
            'experience': 'Not specified',
            'deadline': 'Not specified'
        })

        if len(external_results) >= 20:
            break

    return JsonResponse({
        'keyword': keyword,
        'local_jobs': local_results,
        'external_jobs': external_results,
        'total_results': (
            len(local_results) + len(external_results)
        )
    })



@require_POST
def chatbot_message(request):
    if not request.session.get('customer_id'):
        return JsonResponse(
            {'error': 'Please sign in to use the chatbot.'},
            status=401
        )

    customer = get_logged_customer(request)

    if not customer:
        return JsonResponse(
            {'error': 'Invalid session. Please sign in again.'},
            status=401
        )

    message = request.POST.get('message', '').strip()

    if not message:
        return JsonResponse(
            {'error': 'Please enter a message.'},
            status=400
        )

    try:
        # Extract useful keywords from the user's question.
        stop_words = {
            'i', 'am', 'is', 'are', 'the', 'a', 'an', 'and',
            'or', 'for', 'to', 'in', 'at', 'of', 'with', 'on',
            'me', 'my', 'find', 'show', 'give', 'want', 'need',
            'looking', 'search', 'please', 'can', 'you', 'any',
            'what', 'which', 'where', 'how', 'do', 'does'
        }

        words = re.findall(r'[a-zA-Z0-9+#.]+', message.lower())

        keywords = list(dict.fromkeys(
            word for word in words
            if len(word) >= 2 and word not in stop_words
        ))[:5]

        # Search Jobify database.
        local_results = []

        if keywords:
            search_filter = Q()

            for word in keywords:
                search_filter |= (
                    Q(job_title__icontains=word) |
                    Q(company_name__icontains=word) |
                    Q(job_role__icontains=word) |
                    Q(job_location__icontains=word) |
                    Q(required_skills__icontains=word) |
                    Q(job_description__icontains=word)
                )

            local_jobs = Job.objects.filter(
                search_filter
            ).order_by('-id').distinct()[:8]

            for job in local_jobs:
                is_active = check_job_active(job)

                local_results.append({
                    'source': 'Jobify',
                    'title': job.job_title,
                    'company': job.company_name,
                    'location': job.job_location,
                    'employment_type': job.get_employement_type_display(),
                    'salary': str(job.salary),
                    'skills': job.required_skills,
                    'description': strip_tags(
                        job.job_description or ''
                    )[:300],
                    'apply_link': job.apply_link,
                    'status': 'Active' if is_active else 'Inactive',
                    'experience': job.experienced_required,
                    'deadline': str(job.application_deadline or '')
                })

        # Fetch external jobs once and filter locally.
        external_results = []
        seen_urls = set()

        external_jobs = search_arbeitnow_jobs('')

        for job in external_jobs:
            searchable_text = ' '.join([
                job.get('title', ''),
                job.get('company_name', ''),
                job.get('location', ''),
                ' '.join(job.get('tags', [])),
                ' '.join(job.get('job_types', [])),
                strip_tags(job.get('description', ''))
            ]).lower()

            if keywords and not any(
                word in searchable_text for word in keywords
            ):
                continue

            url = job.get('url', '')

            if url and url in seen_urls:
                continue

            if url:
                seen_urls.add(url)

            external_results.append({
                'source': 'Arbeitnow',
                'title': job.get('title', ''),
                'company': job.get('company_name', ''),
                'location': job.get('location', ''),
                'employment_type': ', '.join(
                    job.get('job_types', [])
                ),
                'salary': '',
                'skills': ', '.join(job.get('tags', [])),
                'description': strip_tags(
                    job.get('description', '')
                )[:300],
                'apply_link': url,
                'status': 'Unverified',
                'experience': 'Not specified',
                'deadline': 'Not specified'
            })

            if len(external_results) >= 8:
                break

        # Send matching jobs to Gemini.
        job_context = {
            'Jobify_jobs': local_results,
            'Arbeitnow_jobs': external_results
        }

        prompt = f"""
You are Jobify AI, a helpful job-search assistant.

The user asked: {message}

Here are matching jobs from the Jobify database and Arbeitnow:
{json.dumps(job_context, ensure_ascii=False, indent=2)}

Instructions:
1. Answer the user's question directly.
2. Recommend relevant jobs from the supplied results.
3. Clearly identify whether a job comes from Jobify or Arbeitnow.
4. For Jobify jobs, show Active or Inactive status.
5. For Arbeitnow jobs, say status is Unverified.
6. Include company, location, employment type and skills when available.
7. Include application links when available.
8. Never invent job listings or details.
9. If no matching jobs are available, say so and suggest related search terms.
10. Keep the response clear and concise.
"""

        client = genai.Client()

        response = client.interactions.create(
            model='gemini-helium',
            input=prompt
        )
        print("Gemini status :", response.status)
        print("Gemini answer:", repr(response.output_text))
        return JsonResponse({
            'reply': response.output_text,
            'local_jobs_count': len(local_results),
            'external_jobs_count': len(external_results)
        })

    except Exception as error:
        print('Jobify Gemini chatbot error:', error)

        return JsonResponse({
            'error': 'Sorry, the chatbot could not process your message. Please try again.'
        }, status=500)
