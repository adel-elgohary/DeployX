"""Fill the database with demo data:  python manage.py seed

Creates users (password for all: "demo12345"), communities, posts,
nested comments and votes. Safe to run twice: it skips if data exists.
"""
import random
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from forum.models import Comment, CommentVote, Community, Post, PostVote

USERS = ["ahmed", "sara", "mostafa", "nour", "omar", "mariam"]
COMMUNITIES = {
    "python": "Everything about the Python language, libraries and tips.",
    "django": "Questions, tutorials and show-offs for the Django web framework.",
    "university": "Student life: exams, study tips, and surviving finals.",
    "football": "Match talk, transfers and hot takes.",
    "movies": "Classic and new films. Egyptian cinema welcome!",
}
POSTS = [
    ("python", "What is the difference between a list and a tuple?", "I keep seeing both. When should I use which one?"),
    ("python", "Tip: use enumerate instead of range(len(x))", "It is cleaner and less error-prone:\n\nfor i, item in enumerate(items): ..."),
    ("python", "Just finished my first web scraper!", "Used requests and BeautifulSoup to collect book prices."),
    ("django", "How do you structure big Django projects?", "One app per feature, or a few big apps? What works for you?"),
    ("django", "The ORM annotate() trick that saved me hours", "Use Subquery to avoid double counting when you Sum and Count together."),
    ("django", "Deploying Django for free?", "Any recommendations for a student project?"),
    ("university", "Study schedule that worked for finals", "Pomodoro + past papers + sleep. Sleep matters most."),
    ("university", "How do you remember formulas?", "I make a one-page cheat sheet and rewrite it every day."),
    ("university", "Group projects: how to deal with slackers?", "Set clear deadlines early and split tasks in writing."),
    ("football", "Best derby of all time?", "Cairo derby atmosphere is unmatched in my opinion."),
    ("football", "Who is your underrated player this season?", "Mine is a young midfielder nobody talks about."),
    ("movies", "Best Egyptian comedy ever?", "Hard to pick one. Drop your favorites below!"),
    ("movies", "Underrated classics you recommend", "Looking for old black-and-white gems."),
]
COMMENT_TEXTS = [
    "Great question, I wondered the same thing.", "Totally agree with this.",
    "I would add that it depends on your use case.", "Thanks for sharing!",
    "Not sure about that, here is a different view.", "This helped me a lot, thank you.",
    "Can you give an example?", "Good point, I had not thought about it that way.",
]


class Command(BaseCommand):
    help = "Create demo users, communities, posts, comments and votes"

    def handle(self, *args, **opts):
        if Community.objects.exists():
            self.stdout.write("Data already exists, skipping.")
            return
        rnd = random.Random(42)  # fixed seed -> same demo data every time
        users = [User.objects.create_user(n, f"{n}@example.com", "demo12345") for n in USERS]
        now = timezone.now()

        comms = {}
        for name, desc in COMMUNITIES.items():
            c = Community.objects.create(name=name, description=desc, creator=rnd.choice(users))
            c.members.set(rnd.sample(users, rnd.randint(2, len(users))))
            comms[name] = c

        for cname, title, body in POSTS:
            p = Post.objects.create(community=comms[cname], author=rnd.choice(users),
                                    title=title, body=body)
            # backdate so the "hot / new" sorting has something to show
            Post.objects.filter(pk=p.pk).update(created_at=now - timedelta(hours=rnd.randint(1, 120)))
            for u in users:
                if rnd.random() < 0.7:
                    PostVote.objects.create(user=u, post=p, value=rnd.choice([1, 1, 1, -1]))
            made = []
            for _ in range(rnd.randint(2, 6)):
                parent = rnd.choice(made) if made and rnd.random() < 0.6 else None
                c = Comment.objects.create(post=p, author=rnd.choice(users), parent=parent,
                                           body=rnd.choice(COMMENT_TEXTS))
                made.append(c)
                for u in users:
                    if rnd.random() < 0.4:
                        CommentVote.objects.create(user=u, comment=c, value=rnd.choice([1, 1, -1]))
        self.stdout.write(self.style.SUCCESS(
            'Seeded. Log in as "ahmed" with password "demo12345".'))
