from django.contrib import admin
from .models import Profile, Post, Comment
from django.contrib.auth.models import User

# Register your models here.
admin.site.register(Profile)
admin.site.register(Post)
admin.site.register(Comment)

