from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from .models import Comment, Post

MAX_IMAGE_UPLOAD_SIZE = 5 * 1024 * 1024


def validate_uploaded_image(uploaded_image):
    if uploaded_image.size > MAX_IMAGE_UPLOAD_SIZE:
        raise ValidationError("Each image must be 5 MB or smaller.")

    forms.ImageField().clean(uploaded_image)
    uploaded_image.seek(0)
    return uploaded_image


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