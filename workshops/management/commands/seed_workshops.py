from datetime import time, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from workshops.models import Workshop

TOPICS = [
    ("Hands-on Django ORM", "Dr. Asha Rao"), ("Intro to Machine Learning Pipelines", "Prof. Vikram Nair"),
    ("Git & GitHub for Teams", "Meera Iyer"), ("Docker for Data Scientists", "Arjun Menon"),
    ("Research Colloquium: Graph Neural Networks", "Dr. Lakshmi Pillai"), ("REST API Design Workshop", "Rohit Sharma"),
    ("Data Visualisation with Python", "Dr. Sana Khan"), ("Cloud Deployment on Render", "Kevin Joseph"),
    ("Cybersecurity Essentials", "Prof. Anil Kumar"), ("SQL Performance Tuning", "Divya Thomas"),
    ("Seminar: Responsible AI", "Dr. Neha Gupta"), ("Frontend Testing with Selenium", "Faisal Ahmed"),
]


class Command(BaseCommand):
    help = "Creates sample approved workshops (useful to demo pagination)."

    def handle(self, *args, **options):
        today = timezone.localdate()
        created = 0
        for i, (title, speaker) in enumerate(TOPICS, start=1):
            _, was_created = Workshop.objects.get_or_create(
                title=title,
                session_date=today + timedelta(days=i * 3),
                defaults=dict(
                    speaker_name=speaker,
                    speaker_email=f"speaker{i}@university.edu",
                    start_time=time(10 + i % 5, 0),
                    duration_minutes=90 + 30 * (i % 4),
                    venue=f"Seminar Hall {1 + i % 3}",
                    seat_limit=20 + i * 5,
                    description=f"A practical session on {title} for postgraduate students.",
                    status=Workshop.Status.APPROVED,
                ),
            )
            created += was_created
        self.stdout.write(self.style.SUCCESS(f"Created {created} sample workshops."))
