
from django.test import TestCase
from django.urls import reverse
from jobapp.models import Customer
from django.contrib.auth.hashers import check_password


class JobifyPageTests(TestCase):

    def setUp(self):
        self.customer = Customer.objects.create(
            username="testuser",
            password="",
            email="testuser@example.com",
            mobile="9876543210",
            address="Vellore"
        )

        from django.contrib.auth.hashers import make_password
        self.customer.password = make_password("TestPass123")
        self.customer.save()

    def test_index_page(self):
        response = self.client.get(reverse("index"))
        self.assertEqual(response.status_code, 200)

    def test_signup_page(self):
        response = self.client.get(reverse("open_signup"))
        self.assertEqual(response.status_code, 200)

    def test_signin_page(self):
        response = self.client.get(reverse("open_signin"))
        self.assertEqual(response.status_code, 200)

    def test_signup_creates_customer(self):
        response = self.client.post(reverse("signup"), {
            "name": "newuser",
            "password": "NewPass123",
            "email": "newuser@example.com",
            "mobile": "9876543211",
            "address": "Vellore"
        })

        self.assertTrue(
            Customer.objects.filter(username="newuser").exists()
        )

        new_customer = Customer.objects.get(username="newuser")
        self.assertTrue(check_password("NewPass123", new_customer.password))

    def test_signin_with_correct_password(self):
        response = self.client.post(reverse("signin"), {
            "name": "testuser",
            "password": "TestPass123"
        })

        self.assertEqual(
            self.client.session.get("customer_id"),
            self.customer.id
        )

    def test_signin_with_wrong_password(self):
        self.client.post(reverse("signin"), {
            "name": "testuser",
            "password": "WrongPassword"
        })

        self.assertIsNone(
            self.client.session.get("customer_id")
        )

    def test_duplicate_signup(self):
        self.client.post(reverse("signup"), {
            "name": "testuser",
            "password": "AnotherPass123",
            "email": "another@example.com",
            "mobile": "9876543212",
            "address": "Vellore"
        })

        self.assertEqual(
            Customer.objects.filter(username="testuser").count(),
            1
        )
