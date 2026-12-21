from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Post
from .models import Comment


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ["title", "content", "image"]
        widgets = {
            "title": forms.TextInput(attrs={
                "placeholder": "Enter your post title"
            }),
            "content": forms.Textarea(attrs={
                "placeholder": "Write your blog content...",
                "rows": 6
            }),
            "image": forms.ClearableFileInput(attrs={
                "accept": "image/*"
            }),
        }

class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["text"]
        widgets = {
            "text": forms.Textarea(attrs={
                "placeholder": "Write your comment...",
                "rows": 3,
            }),
        }