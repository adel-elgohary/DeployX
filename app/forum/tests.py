from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Comment, CommentVote, Community, Post, PostVote


class BaseCase(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice", password="pw12345pw")
        self.bob = User.objects.create_user("bob", password="pw12345pw")
        self.comm = Community.objects.create(name="python", description="py", creator=self.alice)
        self.post = Post.objects.create(community=self.comm, author=self.alice,
                                        title="Hello World", body="first post")


class AccountTests(BaseCase):
    def test_signup_logs_user_in(self):
        r = self.client.post(reverse("signup"), {
            "username": "newbie", "password1": "Str0ng-pass-99", "password2": "Str0ng-pass-99"})
        self.assertRedirects(r, reverse("home"))
        self.assertTrue(User.objects.filter(username="newbie").exists())

    def test_login_required_for_posting(self):
        r = self.client.get(reverse("post_create"))
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login/", r.url)


class CommunityTests(BaseCase):
    def test_create_and_join(self):
        self.client.login(username="bob", password="pw12345pw")
        r = self.client.post(reverse("community_create"), {"name": "chess", "description": "x"})
        self.assertEqual(r.status_code, 302)
        chess = Community.objects.get(name="chess")
        self.assertIn(self.bob, chess.members.all())
        self.client.post(reverse("community_join", args=["python"]))
        self.assertIn(self.bob, self.comm.members.all())
        self.client.post(reverse("community_join", args=["python"]))  # toggle off
        self.assertNotIn(self.bob, self.comm.members.all())

    def test_community_page(self):
        r = self.client.get(self.comm.get_absolute_url())
        self.assertContains(r, "Hello World")


class PostTests(BaseCase):
    def test_create_post(self):
        self.client.login(username="bob", password="pw12345pw")
        r = self.client.post(reverse("post_create"), {
            "community": self.comm.pk, "title": "My post", "body": "text", "url": ""})
        post = Post.objects.get(title="My post")
        self.assertRedirects(r, post.get_absolute_url())
        self.assertEqual(PostVote.objects.get(post=post).value, 1)  # auto self-upvote

    def test_only_author_can_delete(self):
        self.client.login(username="bob", password="pw12345pw")
        r = self.client.post(reverse("post_delete", args=[self.post.pk]))
        self.assertEqual(r.status_code, 403)
        self.client.login(username="alice", password="pw12345pw")
        self.client.post(reverse("post_delete", args=[self.post.pk]))
        self.assertFalse(Post.objects.filter(pk=self.post.pk).exists())

    def test_delete_requires_post_method(self):
        self.client.login(username="alice", password="pw12345pw")
        self.assertEqual(self.client.get(reverse("post_delete", args=[self.post.pk])).status_code, 405)


class VoteTests(BaseCase):
    def vote(self, kind, pk, value):
        d = {1: "up", -1: "down", 5: "sideways"}[value]
        return self.client.post(reverse("vote", args=[kind, pk, d]))

    def test_vote_toggle_and_switch(self):
        self.client.login(username="bob", password="pw12345pw")
        self.vote("post", self.post.pk, 1)
        self.assertEqual(PostVote.objects.get().value, 1)
        self.vote("post", self.post.pk, 1)       # same arrow again removes the vote
        self.assertEqual(PostVote.objects.count(), 0)
        self.vote("post", self.post.pk, 1)
        self.vote("post", self.post.pk, -1)      # switching changes the value
        self.assertEqual(PostVote.objects.get().value, -1)

    def test_score_shown_and_one_vote_per_user(self):
        self.client.login(username="bob", password="pw12345pw")
        self.vote("post", self.post.pk, 1)
        self.client.login(username="alice", password="pw12345pw")
        self.vote("post", self.post.pk, 1)
        self.assertEqual(PostVote.objects.filter(post=self.post).count(), 2)
        r = self.client.get(reverse("home"))
        self.assertEqual(r.context["page"].object_list[0].score, 2)

    def test_vote_needs_login_and_valid_value(self):
        self.assertEqual(self.vote("post", self.post.pk, 1).status_code, 302)
        self.assertEqual(PostVote.objects.count(), 0)
        self.client.login(username="bob", password="pw12345pw")
        self.assertEqual(self.vote("post", self.post.pk, 5).status_code, 404)

    def test_comment_vote(self):
        c = Comment.objects.create(post=self.post, author=self.alice, body="hi")
        self.client.login(username="bob", password="pw12345pw")
        self.vote("comment", c.pk, -1)
        self.assertEqual(CommentVote.objects.get().value, -1)

    def test_open_redirect_blocked(self):
        self.client.login(username="bob", password="pw12345pw")
        r = self.client.post(reverse("vote", args=["post", self.post.pk, "up"]),
                             {"next": "https://evil.example/"})
        self.assertEqual(r.url, self.post.get_absolute_url())


class CommentTests(BaseCase):
    def test_nested_comments(self):
        self.client.login(username="bob", password="pw12345pw")
        url = reverse("comment_create", args=[self.post.pk])
        self.client.post(url, {"body": "top level"})
        top = Comment.objects.get(body="top level")
        self.client.post(url, {"body": "a reply", "parent": top.pk})
        self.client.post(url, {"body": "deep reply", "parent": Comment.objects.get(body="a reply").pk})
        r = self.client.get(self.post.get_absolute_url())
        tree = r.context["tree"]
        self.assertEqual(len(tree), 1)
        self.assertEqual(tree[0].children[0].children[0].body, "deep reply")
        self.assertContains(r, "deep reply")

    def test_parent_must_be_same_post(self):
        other = Post.objects.create(community=self.comm, author=self.bob, title="other")
        foreign = Comment.objects.create(post=other, author=self.bob, body="x")
        self.client.login(username="bob", password="pw12345pw")
        r = self.client.post(reverse("comment_create", args=[self.post.pk]),
                             {"body": "bad", "parent": foreign.pk})
        self.assertEqual(r.status_code, 404)

    def test_delete_cascades_to_replies(self):
        top = Comment.objects.create(post=self.post, author=self.bob, body="t")
        Comment.objects.create(post=self.post, author=self.alice, body="r", parent=top)
        self.client.login(username="bob", password="pw12345pw")
        self.client.post(reverse("comment_delete", args=[top.pk]))
        self.assertEqual(Comment.objects.count(), 0)

    def test_empty_comment_rejected(self):
        self.client.login(username="bob", password="pw12345pw")
        self.client.post(reverse("comment_create", args=[self.post.pk]), {"body": " "})
        self.assertEqual(Comment.objects.count(), 0)


class SearchAndFeedTests(BaseCase):
    def test_search(self):
        r = self.client.get(reverse("search"), {"q": "hello"})
        self.assertContains(r, "Hello World")
        r = self.client.get(reverse("search"), {"q": "zzzz"})
        self.assertNotContains(r, "Hello World")

    def test_sorts_and_pagination(self):
        for i in range(25):
            Post.objects.create(community=self.comm, author=self.bob, title=f"P{i}")
        for sort in ("hot", "new", "top"):
            r = self.client.get(reverse("home"), {"sort": sort})
            self.assertEqual(r.status_code, 200)
            self.assertEqual(len(r.context["page"].object_list), 10)
        self.assertEqual(self.client.get(reverse("home"), {"page": 3}).status_code, 200)

    def test_comment_count_not_multiplied_by_votes(self):
        PostVote.objects.create(user=self.alice, post=self.post, value=1)
        PostVote.objects.create(user=self.bob, post=self.post, value=1)
        for _ in range(3):
            Comment.objects.create(post=self.post, author=self.bob, body="c")
        p = self.client.get(reverse("home")).context["page"].object_list[0]
        self.assertEqual((p.score, p.comment_count), (2, 3))

    def test_profile_and_misc_pages(self):
        for name, args in [("profile", ["alice"]), ("community_list", []), ("login", []), ("signup", [])]:
            self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 200)
