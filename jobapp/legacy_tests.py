import json
from datetime import date, timedelta
from unittest.mock import patch

from django.contrib.auth.models import Group, User
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from requests import ConnectionError

from .chatbot import answer_message
from .chatbot import _interpret_query
from .forms import JOB_SEEKER_GROUP, RECRUITER_GROUP
from .models import (
    ChatMessage,
    ChatSession,
    Job,
    JobApplication,
    JobSeekerProfile,
)


class AuthenticationTests(TestCase):
    def test_signup_hashes_password_and_assigns_job_seeker_role(self):
        response = self.client.post(reverse('signup'), {
            'username': 'newseeker',
            'email': 'seeker@example.com',
            'password1': 'SafePassword!947',
            'password2': 'SafePassword!947',
            'mobile': '1234567890',
            'address': 'Test address',
        })

        self.assertRedirects(response, reverse('open_signin'))
        user = User.objects.get(username='newseeker')
        self.assertTrue(user.check_password('SafePassword!947'))
        self.assertNotEqual(user.password, 'SafePassword!947')
        self.assertTrue(
            user.groups.filter(name=JOB_SEEKER_GROUP).exists()
        )
        self.assertTrue(
            JobSeekerProfile.objects.filter(user=user).exists()
        )

    def test_signup_cannot_claim_recruiter_username(self):
        response = self.client.post(reverse('signup'), {
            'username': 'admin',
            'email': 'admin@example.com',
            'password1': 'SafePassword!947',
            'password2': 'SafePassword!947',
            'mobile': '1234567890',
            'address': 'Test address',
        })

        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username__iexact='admin').exists())

    def test_anonymous_user_is_redirected_from_admin_page(self):
        response = self.client.get(reverse('admin_home'))

        self.assertRedirects(response, reverse('open_signin'))

    def test_job_seeker_cannot_access_admin_page(self):
        user = User.objects.create_user(
            username='seeker',
            password='SafePassword!947'
        )
        group = Group.objects.get(name=JOB_SEEKER_GROUP)
        user.groups.add(group)
        JobSeekerProfile.objects.create(
            user=user,
            mobile='1234567890',
            address='Test address'
        )
        self.client.force_login(user)

        response = self.client.get(reverse('admin_home'))

        self.assertEqual(response.status_code, 403)

    def test_recruiter_can_access_admin_page(self):
        user = User.objects.create_user(
            username='recruiter',
            password='SafePassword!947'
        )
        user.groups.add(Group.objects.get(name=RECRUITER_GROUP))
        self.client.force_login(user)

        response = self.client.get(reverse('admin_home'))

        self.assertEqual(response.status_code, 200)

    def test_signin_accepts_username_without_matching_case(self):
        user = User.objects.create_user(
            username='seeker',
            password='SafePassword!947'
        )
        user.groups.add(Group.objects.get(name=JOB_SEEKER_GROUP))
        JobSeekerProfile.objects.create(
            user=user,
            mobile='1234567890',
            address='Test address'
        )

        response = self.client.post(reverse('signin'), {
            'name': 'SEEKER',
            'password': 'SafePassword!947',
        })

        self.assertRedirects(response, reverse('jobseeker_home'))
        self.assertEqual(
            self.client.session['_auth_user_id'],
            str(user.id)
        )


class JobApplicationModelTests(TestCase):
    def test_duplicate_application_is_rejected_by_database(self):
        user = User.objects.create_user(
            username='applicant',
            password='SafePassword!947'
        )
        profile = JobSeekerProfile.objects.create(
            user=user,
            mobile='1234567890',
            address='Test address'
        )
        job = Job.objects.create(
            job_title='Python Developer',
            company_name='Example Co',
            job_role='Developer',
            experienced_required='Entry level',
            job_location='Remote',
            salary='Negotiable',
            no_of_openings=1,
            application_deadline=date.today() + timedelta(days=7),
            required_skills='Python',
            job_description='A test job.'
        )
        JobApplication.objects.create(applicant=profile, job=job)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                JobApplication.objects.create(applicant=profile, job=job)


class ChatbotTests(TestCase):
    def create_seeker(self, username):
        user = User.objects.create_user(username=username, password='SafePassword!947')
        user.groups.add(Group.objects.get(name=JOB_SEEKER_GROUP))
        profile = JobSeekerProfile.objects.create(
            user=user,
            mobile='1234567890',
            address='Test address',
            skills='Python, SQL'
        )
        return user, profile

    def test_chat_endpoint_persists_user_scoped_turn_and_job_cards(self):
        user, profile = self.create_seeker('chatseeker')
        self.client.force_login(user)
        cards = [{
            'title': 'Python Developer',
            'company': 'Example Co',
            'detail_url': '/open_view_job/1/',
        }]

        with patch(
            'jobapp.views.answer_message',
            return_value=('I found one active job.', cards)
        ):
            response = self.client.post(
                reverse('chat_message'),
                data=json.dumps({'message': 'Find Python work'}),
                content_type='application/json'
            )

        self.assertEqual(response.status_code, 200)
        session_id = response.json()['session_id']
        chat_session = ChatSession.objects.get(pk=session_id, user=user)
        messages = list(chat_session.messages.order_by('pk'))
        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[0].sender, ChatMessage.Sender.USER)
        self.assertEqual(messages[1].metadata['jobs'], cards)

        history_response = self.client.get(
            reverse('chat_history'),
            {'session_id': session_id}
        )
        self.assertEqual(history_response.status_code, 200)
        self.assertEqual(
            history_response.json()['messages'][1]['metadata']['jobs'],
            cards
        )

        clear_response = self.client.post(
            reverse('clear_chat'),
            data=json.dumps({'session_id': session_id}),
            content_type='application/json'
        )
        self.assertEqual(clear_response.status_code, 200)
        self.assertFalse(ChatSession.objects.filter(pk=session_id).exists())

    def test_chat_session_cannot_be_read_or_used_by_another_user(self):
        owner, _ = self.create_seeker('chatowner')
        other_user, _ = self.create_seeker('chatother')
        chat_session = ChatSession.objects.create(user=owner)
        self.client.force_login(other_user)

        with patch('jobapp.views.answer_message') as answer:
            response = self.client.post(
                reverse('chat_message'),
                data=json.dumps({
                    'message': 'What did I ask?',
                    'session_id': chat_session.pk,
                }),
                content_type='application/json'
            )

        self.assertEqual(response.status_code, 404)
        answer.assert_not_called()

    def test_chat_rejects_out_of_range_session_ids(self):
        user, _ = self.create_seeker('invalidsession')
        self.client.force_login(user)

        response = self.client.post(
            reverse('chat_message'),
            data=json.dumps({
                'message': 'Hello',
                'session_id': 10**100,
            }),
            content_type='application/json'
        )

        self.assertEqual(response.status_code, 400)

    def test_job_search_uses_only_active_unexpired_database_jobs(self):
        _, profile = self.create_seeker('searchseeker')
        active_job = Job.objects.create(
            job_title='Python Developer',
            company_name='Example Co',
            job_role='Developer',
            experienced_required='Fresher',
            job_location='Remote',
            salary='Negotiable',
            no_of_openings=1,
            application_deadline=date.today() + timedelta(days=7),
            required_skills='Python',
            job_description='A current role.'
        )
        Job.objects.create(
            job_title='Python Developer Inactive',
            company_name='Example Co',
            job_role='Developer',
            job_status='INACTIVE',
            experienced_required='Fresher',
            job_location='Remote',
            salary='Negotiable',
            no_of_openings=1,
            application_deadline=date.today() + timedelta(days=7),
            required_skills='Python',
            job_description='An inactive role.'
        )
        Job.objects.create(
            job_title='Python Developer Expired',
            company_name='Example Co',
            job_role='Developer',
            experienced_required='Fresher',
            job_location='Remote',
            salary='Negotiable',
            no_of_openings=1,
            application_deadline=date.today() - timedelta(days=1),
            required_skills='Python',
            job_description='An expired role.'
        )
        query = {
            'intent': 'search_jobs',
            'keywords': ['Python'],
            'job_title': None,
            'location': None,
            'employment_type': None,
            'experience': None,
        }

        with patch('jobapp.chatbot._interpret_query', return_value=query):
            reply, jobs = answer_message(profile, 'Find Python jobs', [])

        self.assertIn('1 active job', reply)
        self.assertEqual([job['title'] for job in jobs], [active_job.job_title])

    def test_application_answers_include_only_current_users_records(self):
        _, profile = self.create_seeker('applicationowner')
        other_user, other_profile = self.create_seeker('applicationother')
        job = Job.objects.create(
            job_title='Data Analyst',
            company_name='Example Co',
            job_role='Analyst',
            experienced_required='1-3 years',
            job_location='Remote',
            salary='Negotiable',
            no_of_openings=1,
            application_deadline=date.today() + timedelta(days=7),
            required_skills='SQL',
            job_description='A test role.'
        )
        JobApplication.objects.create(applicant=profile, job=job)
        JobApplication.objects.create(applicant=other_profile, job=job)
        query = {
            'intent': 'applications',
            'keywords': [],
            'job_title': None,
            'location': None,
            'employment_type': None,
            'experience': None,
        }

        with patch('jobapp.chatbot._interpret_query', return_value=query):
            reply, applications = answer_message(profile, 'My applications', [])

        self.assertIn('1 of your recent application', reply)
        self.assertEqual(len(applications), 1)
        self.assertEqual(applications[0]['title'], job.job_title)
        self.assertNotEqual(profile, other_profile)

    @patch('jobapp.chatbot.requests.post')
    def test_query_interpretation_uses_validated_json_from_ollama(self, post):
        response = post.return_value
        response.ok = True
        response.status_code = 200
        response.json.return_value = {
            'message': {
                'content': json.dumps({
                    'intent': 'search_jobs',
                    'keywords': ['Python'],
                    'job_title': None,
                    'location': 'Bengaluru',
                    'employment_type': 'Internship',
                    'experience': 'Fresher',
                })
            }
        }

        query = _interpret_query('Python internships in Bengaluru', [])

        self.assertEqual(query['intent'], 'search_jobs')
        self.assertEqual(query['keywords'], ['Python'])
        self.assertEqual(query['location'], 'Bengaluru')
        self.assertEqual(query['employment_type'], 'Internship')
        self.assertEqual(post.call_args.kwargs['json']['format'], 'json')

    @patch('jobapp.chatbot.requests.post', side_effect=ConnectionError)
    def test_local_model_failure_is_returned_as_service_unavailable(self, post):
        user, _ = self.create_seeker('offlinechat')
        self.client.force_login(user)

        response = self.client.post(
            reverse('chat_message'),
            data=json.dumps({'message': 'Find Python jobs'}),
            content_type='application/json'
        )

        self.assertEqual(response.status_code, 503)
        self.assertIn('Ollama service is not running', response.json()['error'])
        self.assertFalse(ChatSession.objects.exists())
        post.assert_called_once()

    def test_job_seeker_dashboard_contains_chat_widget(self):
        user, _ = self.create_seeker('dashboardchat')
        self.client.force_login(user)

        response = self.client.get(reverse('jobseeker_home'))

        self.assertContains(response, 'Job Assistant')
        self.assertContains(response, reverse('chat_message'))
