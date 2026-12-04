from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Comment, Community, Post


class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=False)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")


class CommunityForm(forms.ModelForm):
    class Meta:
        model = Community
        fields = ("name", "description")
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ("community", "title", "body", "url")
        widgets = {"body": forms.Textarea(attrs={"rows": 6})}


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ("body",)
        widgets = {"body": forms.Textarea(attrs={"rows": 3, "placeholder": "What are your thoughts?"})}
        labels = {"body": ""}
