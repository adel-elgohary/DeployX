"""Data models for the Reddit-style site.

Concepts:
  Community -> a "subreddit" (called r/name in the UI)
  Post      -> a submission inside a community
  Comment   -> a comment on a post; `parent` makes comments nest (replies)
  PostVote / CommentVote -> one +1 / -1 vote per user per item
"""
from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class Community(models.Model):
    name = models.SlugField(max_length=30, unique=True,
                            help_text="Letters, numbers, - and _ only")
    description = models.TextField(blank=True, max_length=500)
    creator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name="created_communities")
    members = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="joined_communities",
                                     blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "communities"
        ordering = ["name"]

    def __str__(self):
        return f"r/{self.name}"

    def get_absolute_url(self):
        return reverse("community", args=[self.name])


class Post(models.Model):
    community = models.ForeignKey(Community, on_delete=models.CASCADE, related_name="posts")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                               related_name="posts")
    title = models.CharField(max_length=200)
    body = models.TextField(blank=True)
    url = models.URLField(blank=True, help_text="Optional link")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("post_detail", args=[self.pk, slugify(self.title)[:50] or "post"])


class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                               related_name="comments")
    # A reply points to its parent comment; top-level comments have parent = None.
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE,
                               related_name="replies")
    body = models.TextField(max_length=5000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.author} on {self.post_id}: {self.body[:30]}"


VOTE_CHOICES = [(1, "Upvote"), (-1, "Downvote")]


class PostVote(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="votes")
    value = models.SmallIntegerField(choices=VOTE_CHOICES)

    class Meta:
        # a user can only have one vote per post
        constraints = [models.UniqueConstraint(fields=["user", "post"], name="one_vote_per_post")]


class CommentVote(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    comment = models.ForeignKey(Comment, on_delete=models.CASCADE, related_name="votes")
    value = models.SmallIntegerField(choices=VOTE_CHOICES)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "comment"],
                                               name="one_vote_per_comment")]
