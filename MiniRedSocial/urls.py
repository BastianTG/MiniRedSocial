from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# ==============================================================================
# API URL Patterns (usando Django REST Framework)
# ==============================================================================

# Creamos un router para registrar automáticamente las URLs de los ViewSets.
router = DefaultRouter()
router.register(r'profiles', views.ProfileViewSet, basename='profile')
router.register(r'posts', views.PostViewSet, basename='post')
router.register(r'comments', views.CommentViewSet, basename='comment')

# ==============================================================================
# URL Patterns para las plantillas (las que usará el usuario)
# ==============================================================================

urlpatterns = [
    # Rutas de la aplicación principal
    path('', views.inicio, name='inicio'),
    path('perfil/', views.perfil, name='perfil'),
    path('amigos/', views.amigos, name='amigos'),
    path('mensajes/', views.mensajes, name='mensajes'),
    path('notificaciones/', views.notificaciones, name='notificaciones'),
    path('buscar/', views.buscar, name='buscar'),

    # Ruta para alternar 'me gusta' en posts
    path('post/<int:post_id>/like/', views.like_post, name='like_post'),
    # Ruta para seguir / dejar de seguir a un perfil
    path('amigos/toggle/<int:profile_id>/', views.toggle_friend, name='toggle_friend'),

    # Rutas de Autenticación
    # Nota: Django tiene vistas de login/logout incorporadas, pero aquí usamos las personalizadas.
    path('registro/', views.registro, name='registro'),
    path('login/', views.login_view, name="login"),
    path('logout/', views.logout_view, name="logout"),

    # Rutas de páginas estáticas
    path('acerca/', views.acerca, name='acerca'),
    path('ayuda/', views.ayuda, name='ayuda'),
    path('privacidad/', views.privacidad, name='privacidad'),
    path('terminos/', views.terminos, name='terminos'),
    path('contacto/', views.contacto, name='contacto'),

    # Rutas de la API
    path('api/', include(router.urls)),
]