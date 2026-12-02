import io
import shutil
import tempfile
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from .forms import WorkshopForm
from .models import Workshop

User = get_user_model()
TEMP_MEDIA = tempfile.mkdtemp()


def make_image(name="photo.png", fmt="PNG"):
    buf = io.BytesIO()
    Image.new("RGB", (20, 20), "blue").save(buf, fmt)
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


def valid_data(**overrides):
    data = {
        "title": "Intro to Django ORM", "speaker_name": "Dr. Asha Rao", "speaker_email": "asha@uni.edu",
        "session_date": (timezone.localdate() + timedelta(days=7)).isoformat(), "start_time": "10:00",
        "duration_minutes": 120, "venue": "Lab 2", "seat_limit": 30,
        "description": "A hands-on workshop covering models and queries.",
    }
    data.update(overrides)
    return data


class WorkshopFormValidationTests(TestCase):
    def test_valid(self):
        self.assertTrue(WorkshopForm(valid_data()).is_valid())

    def test_past_date_rejected(self):
        past = (timezone.localdate() - timedelta(days=1)).isoformat()
        self.assertIn("session_date", WorkshopForm(valid_data(session_date=past)).errors)

    def test_seat_limit_must_be_positive(self):
        for bad in (0, -5):
            self.assertIn("seat_limit", WorkshopForm(valid_data(seat_limit=bad)).errors)

    def test_invalid_email(self):
        self.assertIn("speaker_email", WorkshopForm(valid_data(speaker_email="not-an-email")).errors)

    def test_duration_cannot_cross_midnight(self):
        form = WorkshopForm(valid_data(start_time="23:00", duration_minutes=120))
        self.assertIn("duration_minutes", form.errors)

    def test_duplicate_title_same_date_rejected(self):
        Workshop.objects.create(**{**valid_data(), "session_date": timezone.localdate() + timedelta(days=7),
                                   "start_time": "10:00"})
        self.assertFalse(WorkshopForm(valid_data()).is_valid())


class WorkshopCrudTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("alice", "alice@x.com", "pass12345!")
        self.other = User.objects.create_user("bob", "bob@x.com", "pass12345!")
        self.staff = User.objects.create_user("coord", "c@x.com", "pass12345!", is_staff=True)

    def test_create_requires_login(self):
        self.assertEqual(self.client.get(reverse("workshops:create")).status_code, 302)

    def test_user_proposal_is_pending_and_hidden_from_public(self):
        self.client.login(username="alice", password="pass12345!")
        resp = self.client.post(reverse("workshops:create"), valid_data())
        w = Workshop.objects.get()
        self.assertRedirects(resp, reverse("workshops:my_proposals"))
        self.assertEqual(w.status, Workshop.Status.PENDING)
        self.client.logout()
        self.assertEqual(self.client.get(w.get_absolute_url()).status_code, 404)

    def test_staff_create_is_approved_and_staff_can_approve(self):
        self.client.login(username="coord", password="pass12345!")
        self.client.post(reverse("workshops:create"), valid_data())
        self.assertEqual(Workshop.objects.get().status, Workshop.Status.APPROVED)

    def test_update_and_delete_by_owner_only(self):
        w = Workshop.objects.create(**{**valid_data(), "session_date": timezone.localdate() + timedelta(days=7),
                                       "created_by": self.user})
        self.client.login(username="bob", password="pass12345!")
        self.assertEqual(self.client.get(reverse("workshops:update", args=[w.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse("workshops:delete", args=[w.pk])).status_code, 403)
        self.client.login(username="alice", password="pass12345!")
        self.client.post(reverse("workshops:update", args=[w.pk]), valid_data(title="Updated Title Here"))
        w.refresh_from_db()
        self.assertEqual(w.title, "Updated Title Here")
        self.client.post(reverse("workshops:delete", args=[w.pk]))
        self.assertFalse(Workshop.objects.filter(pk=w.pk).exists())


class PaginationTests(TestCase):
    def setUp(self):
        today = timezone.localdate()
        for i in range(12):
            Workshop.objects.create(
                title=f"Workshop number {i}", speaker_name="Speaker", speaker_email="s@x.com",
                session_date=today + timedelta(days=i + 1), start_time="10:00", duration_minutes=60,
                venue="Hall", seat_limit=10, description="x" * 30, status=Workshop.Status.APPROVED)

    def test_five_per_page(self):
        resp = self.client.get(reverse("workshops:list"))
        self.assertEqual(len(resp.context["page_obj"]), 5)
        self.assertEqual(resp.context["paginator"].num_pages, 3)

    def test_out_of_range_goes_to_last_page(self):
        resp = self.client.get(reverse("workshops:list"), {"page": 99})
        self.assertEqual(resp.context["page_obj"].number, 3)
        self.assertEqual(len(resp.context["page_obj"]), 2)

    def test_non_integer_goes_to_first_page(self):
        resp = self.client.get(reverse("workshops:list"), {"page": "abc"})
        self.assertEqual(resp.context["page_obj"].number, 1)


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class AuthAndProfileImageTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def signup_data(self, **kw):
        d = {"username": "newuser", "email": "new@x.com", "password1": "Str0ng!Pass99", "password2": "Str0ng!Pass99"}
        d.update(kw)
        return d

    def test_signup_with_valid_photo(self):
        resp = self.client.post(reverse("accounts:signup"), {**self.signup_data(), "profile_image": make_image()})
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(User.objects.get(username="newuser").profile.image)

    def test_signup_rejects_bad_extension(self):
        bad = SimpleUploadedFile("evil.gif", b"GIF89a", content_type="image/gif")
        resp = self.client.post(reverse("accounts:signup"), {**self.signup_data(), "profile_image": bad})
        self.assertEqual(resp.status_code, 200)
        self.assertIn("profile_image", resp.context["form"].errors)

    def test_signup_rejects_oversized_image(self):
        big = SimpleUploadedFile("big.png", b"0" * (3 * 1024 * 1024), content_type="image/png")
        resp = self.client.post(reverse("accounts:signup"), {**self.signup_data(), "profile_image": big})
        self.assertIn("profile_image", resp.context["form"].errors)

    def test_duplicate_email_rejected(self):
        User.objects.create_user("x", "new@x.com", "pw")
        resp = self.client.post(reverse("accounts:signup"), self.signup_data())
        self.assertIn("email", resp.context["form"].errors)

    def test_replace_profile_image_deletes_old_file(self):
        self.client.post(reverse("accounts:signup"), {**self.signup_data(), "profile_image": make_image()})
        user = User.objects.get(username="newuser")
        old = user.profile.image.name
        self.client.post(reverse("accounts:profile"), {"email": "new@x.com", "image": make_image("two.png")})
        user.profile.refresh_from_db()
        self.assertNotEqual(user.profile.image.name, old)
        self.assertFalse(user.profile.image.storage.exists(old))

    def test_login_logout(self):
        User.objects.create_user("u1", "u1@x.com", "pass12345!")
        self.assertTrue(self.client.login(username="u1", password="pass12345!"))
        self.client.post(reverse("accounts:logout"))
        self.assertEqual(self.client.get(reverse("workshops:create")).status_code, 302)


from .models import Registration  # noqa: E402


class RegistrationAndApprovalTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user("stu", "stu@x.com", "pass12345!")
        self.student2 = User.objects.create_user("stu2", "stu2@x.com", "pass12345!")
        self.staff = User.objects.create_user("coord", "c@x.com", "pass12345!", is_staff=True)
        self.w = Workshop.objects.create(
            **{**valid_data(), "session_date": timezone.localdate() + timedelta(days=5), "seat_limit": 1,
               "created_by": self.staff, "status": Workshop.Status.APPROVED})

    def test_student_can_register_and_cancel(self):
        self.client.login(username="stu", password="pass12345!")
        self.client.post(reverse("workshops:register", args=[self.w.pk]))
        self.assertEqual(Registration.objects.count(), 1)
        self.client.post(reverse("workshops:register", args=[self.w.pk]))  # duplicate ignored
        self.assertEqual(Registration.objects.count(), 1)
        self.client.post(reverse("workshops:unregister", args=[self.w.pk]))
        self.assertEqual(Registration.objects.count(), 0)

    def test_full_workshop_blocks_registration(self):
        Registration.objects.create(workshop=self.w, user=self.student)
        self.client.login(username="stu2", password="pass12345!")
        self.client.post(reverse("workshops:register", args=[self.w.pk]))
        self.assertEqual(Registration.objects.count(), 1)

    def test_register_requires_login(self):
        resp = self.client.post(reverse("workshops:register", args=[self.w.pk]))
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(Registration.objects.count(), 0)

    def test_cannot_register_for_pending_workshop(self):
        self.w.status = Workshop.Status.PENDING
        self.w.save()
        self.client.login(username="stu", password="pass12345!")
        resp = self.client.post(reverse("workshops:register", args=[self.w.pk]))
        self.assertEqual(resp.status_code, 404)

    def test_seat_limit_cannot_drop_below_registrations(self):
        Registration.objects.create(workshop=self.w, user=self.student)
        self.w.seat_limit = 5
        self.w.save()
        Registration.objects.create(workshop=self.w, user=self.student2)
        form = WorkshopForm(valid_data(seat_limit=1, session_date=self.w.session_date.isoformat()), instance=self.w)
        self.assertIn("seat_limit", form.errors)

    def test_only_staff_see_queue_and_approve_publishes(self):
        self.client.login(username="stu", password="pass12345!")
        self.client.post(reverse("workshops:create"), valid_data(title="Student proposal title"))
        p = Workshop.objects.get(title="Student proposal title")
        self.assertEqual(p.status, Workshop.Status.PENDING)
        self.assertEqual(self.client.get(reverse("workshops:pending")).status_code, 403)
        self.assertEqual(self.client.post(reverse("workshops:approve", args=[p.pk])).status_code, 403)
        self.client.login(username="coord", password="pass12345!")
        self.assertContains(self.client.get(reverse("workshops:pending")), "Student proposal title")
        self.client.post(reverse("workshops:approve", args=[p.pk]), {"from_queue": "1"})
        p.refresh_from_db()
        self.assertEqual(p.status, Workshop.Status.APPROVED)
        self.client.logout()
        self.assertEqual(self.client.get(p.get_absolute_url()).status_code, 200)  # public now

    def test_reject_then_resubmit(self):
        self.client.login(username="stu", password="pass12345!")
        self.client.post(reverse("workshops:create"), valid_data(title="Needs changes here"))
        p = Workshop.objects.get(title="Needs changes here")
        self.client.login(username="coord", password="pass12345!")
        self.client.post(reverse("workshops:reject", args=[p.pk]))
        p.refresh_from_db()
        self.assertEqual(p.status, Workshop.Status.REJECTED)
        self.client.login(username="stu", password="pass12345!")
        self.client.post(reverse("workshops:update", args=[p.pk]), valid_data(title="Needs changes here v2"))
        p.refresh_from_db()
        self.assertEqual(p.status, Workshop.Status.PENDING)

    def test_my_pages_render(self):
        Registration.objects.create(workshop=self.w, user=self.student)
        self.client.login(username="stu", password="pass12345!")
        self.assertContains(self.client.get(reverse("workshops:my_registrations")), self.w.title)
        self.assertEqual(self.client.get(reverse("workshops:my_proposals")).status_code, 200)
        self.client.login(username="coord", password="pass12345!")
        self.assertContains(self.client.get(self.w.get_absolute_url()), "Registered students")
