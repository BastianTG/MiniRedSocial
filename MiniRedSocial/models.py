from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

# 1. Modelo de Perfil (Extiende al usuario base)
class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    bio = models.TextField(max_length=500, blank=True, verbose_name="Biografía")
    location = models.CharField(max_length=30, blank=True, verbose_name="Ubicación")
    avatar = models.ImageField(upload_to='avatars/', default='avatars/default.png')

    
    # Sistema de Seguidores (Relación asimétrica: Yo te sigo, tú no necesariamente a mí)
    following = models.ManyToManyField(
        "self",
        symmetrical=False,
        related_name='followers',
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Perfil de {self.user.username}'

    # Métodos auxiliares para templates
    def followers_count(self):
        return self.followers.count()

    def following_count(self):
        return self.following.count()


# 2. Modelo de Publicación (Post)
class Post(models.Model):
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posts')
    content = models.TextField(verbose_name="Contenido")
    image = models.ImageField(upload_to='posts_img/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Likes: Usuarios que han dado "me gusta" a este post
    likes = models.ManyToManyField(User, related_name='liked_posts', blank=True)

    class Meta:
        ordering = ['-created_at'] # Los posts más nuevos primero

    def __str__(self):
        return f'{self.author.username}: {self.content[:20]}...'

    def total_likes(self):
        return self.likes.count()


# 3. Modelo de Comentario
class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='comments')
    content = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Comentario de {self.author.username} en {self.post}'


# 4. Modelo de Mensajes para chat entre usuarios
class Message(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f'Message from {self.sender.username} to {self.recipient.username} at {self.created_at}'


# --- SEÑALES (SIGNALS) ---
# Esto crea automáticamente un Perfil cuando se registra un Usuario nuevo
@receiver(post_save, sender=User)
def manage_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)
    else:
        instance.profile.save()
# --------------------------------