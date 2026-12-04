"""Views (the "controller" layer). Each function handles one page or action."""
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Count, IntegerField, OuterRef, Q, Subquery, Sum
from django.db.models.functions import Coalesce
from django.http import Http404, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import CommentForm, CommunityForm, PostForm, SignUpForm
from .models import Comment, CommentVote, Community, Post, PostVote

PER_PAGE = 10


# ---------------------------------------------------------------- helpers
def posts_with_stats(qs):
    """Add `score` and `comment_count` to each post.

    Subqueries are used (instead of Sum + Count joins) so the two numbers
    do not multiply each other.
    """
    score = (PostVote.objects.filter(post=OuterRef("pk")).values("post")
             .annotate(s=Sum("value")).values("s"))
    ccount = (Comment.objects.filter(post=OuterRef("pk")).values("post")
              .annotate(c=Count("pk")).values("c"))
    return qs.select_related("author", "community").annotate(
        score=Coalesce(Subquery(score, output_field=IntegerField()), 0),
        comment_count=Coalesce(Subquery(ccount, output_field=IntegerField()), 0),
    )


def attach_user_votes(user, posts):
    """Mark each post with `user_vote` (+1, -1 or 0) so the UI can highlight arrows."""
    posts = list(posts)
    mine = {}
    if user.is_authenticated:
        mine = dict(PostVote.objects.filter(user=user, post__in=posts)
                    .values_list("post_id", "value"))
    for p in posts:
        p.user_vote = mine.get(p.pk, 0)
    return posts


def sort_posts(qs, sort):
    """Return a list of posts ordered by hot / new / top."""
    qs = posts_with_stats(qs)
    if sort == "new":
        return list(qs.order_by("-created_at"))
    if sort == "top":
        return list(qs.order_by("-score", "-created_at"))
    # "hot": score decays with age, like the classic Reddit formula (simplified)
    now = timezone.now()
    posts = list(qs.order_by("-created_at")[:300])
    def hot(p):
        hours = (now - p.created_at).total_seconds() / 3600
        return (p.score + 1) / (hours + 2) ** 1.5
    return sorted(posts, key=hot, reverse=True)


def paginate(request, items):
    return Paginator(items, PER_PAGE).get_page(request.GET.get("page"))


def safe_next(request, default):
    nxt = request.POST.get("next") or request.GET.get("next") or ""
    ok = url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()})
    return nxt if ok else default


def sidebar_context():
    return {"popular_communities": Community.objects.annotate(
        n=Count("members")).order_by("-n", "name")[:6]}


# ---------------------------------------------------------------- feeds
def home(request):
    sort = request.GET.get("sort", "hot")
    posts = sort_posts(Post.objects.all(), sort)
    page = paginate(request, posts)
    page.object_list = attach_user_votes(request.user, page.object_list)
    return render(request, "forum/home.html",
                  {"page": page, "sort": sort, "title": "Home", **sidebar_context()})


def search(request):
    q = request.GET.get("q", "").strip()
    posts, communities = [], []
    if q:
        qs = Post.objects.filter(Q(title__icontains=q) | Q(body__icontains=q))
        posts = posts_with_stats(qs).order_by("-created_at")
        communities = Community.objects.filter(
            Q(name__icontains=q) | Q(description__icontains=q))
    page = paginate(request, posts)
    page.object_list = attach_user_votes(request.user, page.object_list)
    return render(request, "forum/search.html",
                  {"q": q, "page": page, "communities": communities, **sidebar_context()})


def community_list(request):
    comms = Community.objects.annotate(n=Count("members")).order_by("-n", "name")
    return render(request, "forum/community_list.html", {"communities": comms})


def community_detail(request, name):
    community = get_object_or_404(Community, name__iexact=name)
    sort = request.GET.get("sort", "hot")
    page = paginate(request, sort_posts(community.posts.all(), sort))
    page.object_list = attach_user_votes(request.user, page.object_list)
    joined = request.user.is_authenticated and community.members.filter(pk=request.user.pk).exists()
    return render(request, "forum/community.html", {
        "community": community, "page": page, "sort": sort, "joined": joined,
        "member_count": community.members.count(), **sidebar_context()})


def profile(request, username):
    user = get_object_or_404(User, username=username)
    posts = posts_with_stats(user.posts.all()).order_by("-created_at")
    page = paginate(request, posts)
    page.object_list = attach_user_votes(request.user, page.object_list)
    comments = user.comments.select_related("post")[:10]
    karma = (PostVote.objects.filter(post__author=user).aggregate(s=Sum("value"))["s"] or 0) + \
            (CommentVote.objects.filter(comment__author=user).aggregate(s=Sum("value"))["s"] or 0)
    return render(request, "forum/profile.html", {
        "profile_user": user, "page": page, "comments": comments, "karma": karma})


# ---------------------------------------------------------------- accounts
def signup(request):
    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Welcome aboard! Your account was created.")
        return redirect("home")
    return render(request, "registration/signup.html", {"form": form})


# ---------------------------------------------------------------- communities
@login_required
def community_create(request):
    form = CommunityForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        community = form.save(commit=False)
        community.creator = request.user
        community.save()
        community.members.add(request.user)
        messages.success(request, f"Created {community}.")
        return redirect(community)
    return render(request, "forum/form.html", {"form": form, "heading": "Create a community"})


@login_required
@require_POST
def community_join(request, name):
    """Toggle membership: join if not a member, leave if already a member."""
    community = get_object_or_404(Community, name=name)
    if community.members.filter(pk=request.user.pk).exists():
        community.members.remove(request.user)
    else:
        community.members.add(request.user)
    return redirect(community)


# ---------------------------------------------------------------- posts
@login_required
def post_create(request):
    initial = {}
    if request.GET.get("community"):
        c = Community.objects.filter(name=request.GET["community"]).first()
        if c:
            initial["community"] = c
    form = PostForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        PostVote.objects.create(user=request.user, post=post, value=1)  # like Reddit: self-upvote
        return redirect(post)
    return render(request, "forum/form.html", {"form": form, "heading": "Create a post"})


def build_tree(comments, user):
    """Turn a flat list of comments into a nested tree (each node gets `.children`)."""
    mine = {}
    if user.is_authenticated:
        mine = dict(CommentVote.objects.filter(user=user, comment__in=comments)
                    .values_list("comment_id", "value"))
    by_id = {c.pk: c for c in comments}
    roots = []
    for c in comments:
        c.children = []
        c.user_vote = mine.get(c.pk, 0)
    for c in comments:
        if c.parent_id and c.parent_id in by_id:
            by_id[c.parent_id].children.append(c)
        else:
            roots.append(c)
    return roots


def post_detail(request, pk, slug=None):
    post = get_object_or_404(posts_with_stats(Post.objects.all()), pk=pk)
    post.user_vote = 0
    if request.user.is_authenticated:
        v = PostVote.objects.filter(user=request.user, post=post).first()
        post.user_vote = v.value if v else 0
    score = (CommentVote.objects.filter(comment=OuterRef("pk")).values("comment")
             .annotate(s=Sum("value")).values("s"))
    comments = list(post.comments.select_related("author").annotate(
        score=Coalesce(Subquery(score, output_field=IntegerField()), 0)))
    return render(request, "forum/post_detail.html", {
        "post": post, "tree": build_tree(comments, request.user),
        "form": CommentForm(), **sidebar_context()})


@login_required
@require_POST
def post_delete(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if post.author != request.user and not request.user.is_staff:
        return HttpResponseForbidden("You can only delete your own posts.")
    community = post.community
    post.delete()
    messages.info(request, "Post deleted.")
    return redirect(community)


# ---------------------------------------------------------------- comments
@login_required
@require_POST
def comment_create(request, pk):
    post = get_object_or_404(Post, pk=pk)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.post, comment.author = post, request.user
        parent_id = request.POST.get("parent")
        if parent_id:
            # the parent must belong to the same post
            comment.parent = get_object_or_404(Comment, pk=parent_id, post=post)
        comment.save()
    else:
        messages.error(request, "Comment cannot be empty.")
    return redirect(post)


@login_required
@require_POST
def comment_delete(request, pk):
    comment = get_object_or_404(Comment, pk=pk)
    if comment.author != request.user and not request.user.is_staff:
        return HttpResponseForbidden("You can only delete your own comments.")
    post = comment.post
    comment.delete()  # replies are deleted too (CASCADE)
    return redirect(post)


# ---------------------------------------------------------------- voting
@login_required
@require_POST
def vote(request, kind, pk, direction):
    """Vote on a post or comment. Clicking the same arrow again removes the vote."""
    if direction not in ("up", "down"):
        raise Http404
    value = 1 if direction == "up" else -1
    if kind == "post":
        model, field, target = PostVote, "post", get_object_or_404(Post, pk=pk)
    elif kind == "comment":
        model, field, target = CommentVote, "comment", get_object_or_404(Comment, pk=pk)
    else:
        raise Http404
    existing = model.objects.filter(user=request.user, **{field: target}).first()
    if existing and existing.value == value:
        existing.delete()
    elif existing:
        existing.value = value
        existing.save()
    else:
        model.objects.create(user=request.user, value=value, **{field: target})
    post = target if kind == "post" else target.post
    return redirect(safe_next(request, post.get_absolute_url()))
