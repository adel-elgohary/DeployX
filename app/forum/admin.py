from django.contrib import admin

from .models import Comment, CommentVote, Community, Post, PostVote


@admin.register(Community)
class CommunityAdmin(admin.ModelAdmin):
    list_display = ("name", "creator", "created_at")
    search_fields = ("name", "description")


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ("title", "community", "author", "created_at")
    list_filter = ("community",)
    search_fields = ("title", "body")


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("author", "post", "created_at")
    search_fields = ("body",)


admin.site.register(PostVote)
admin.site.register(CommentVote)
