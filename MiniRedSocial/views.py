from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import Group
from django.contrib.auth import login, logout, authenticate
from rest_framework import viewsets

from .models import Comment, Post, Profile, Message
from django.db.models import Q
from .serializer import CommentSerializer, ProfileSerializer, PostSerializer
from .forms import RegistrationForm

# ==============================================================================
# ViewSets para la API REST
# ==============================================================================

class ProfileViewSet(viewsets.ModelViewSet):
    """
    API endpoint que permite ver o editar perfiles.
    """
    queryset = Profile.objects.all()
    serializer_class = ProfileSerializer


class PostViewSet(viewsets.ModelViewSet):
    """
    API endpoint que permite ver o editar posts.
    """
    queryset = Post.objects.all()
    serializer_class = PostSerializer


class CommentViewSet(viewsets.ModelViewSet):
    """
    API endpoint que permite ver o editar comentarios.
    """
    queryset = Comment.objects.all()
    serializer_class = CommentSerializer


# ==============================================================================
# Vistas basadas en plantillas (las que usará el usuario)
# ==============================================================================

def inicio(request):
    """
    Muestra la página de inicio. Para usuarios autenticados, podría ser un feed
    de actividad. Para visitantes, una página de bienvenida.
    Renderiza: 'inicio.html'
    """
    # Manejo de creación de un nuevo post desde el feed
    if request.method == 'POST':
        if not request.user.is_authenticated:
            return redirect('login')
        contenido = request.POST.get('contenido_post', '').strip()
        if contenido:
            Post.objects.create(author=request.user, content=contenido)
        return redirect('inicio')

    # Obtener posts recientes para mostrar en el feed
    posts = Post.objects.select_related('author').all().order_by('-created_at')[:50]
    context = {
        'posts': posts,
    }
    return render(request, 'inicio.html', context)


def buscar(request):
    """
    Busca en la red social.
    """
    query = request.GET.get('q', '')
    context = {
        'query': query,
        'resultados': [] # Placeholder para los resultados de la búsqueda
    }
    return render(request, 'buscar_resultados.html', context)


# --- Vistas de Autenticación ---

def registro(request):
    """
    Maneja el registro de nuevos usuarios.
    Si la petición es POST, procesa el formulario.
    Si es GET, muestra un formulario en blanco.
    """
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            # Crea el objeto de usuario pero no lo guardes todavía
            new_user = form.save(commit=False)
            # Establece la contraseña de forma segura (con hashing)
            new_user.set_password(form.cleaned_data['password'])
            new_user.save()

            # Asigna el nuevo usuario al grupo 'usuarios'
            try:
                group = Group.objects.get(name='usuarios')
                new_user.groups.add(group)
            except Group.DoesNotExist:
                # Asegúrate de que el grupo 'usuarios' exista en el admin de Django.
                # Si no existe, esta parte se omitirá sin errores.
                pass

            login(request, new_user) # Inicia sesión para el nuevo usuario
            return redirect('inicio') # Redirige a la página de inicio
    else:
        form = RegistrationForm()
    return render(request, 'registro.html', {'form': form})

def login_view(request):
    """Muestra el formulario de inicio de sesión y procesa el login. Renderiza: 'login.html'"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # Autentica al usuario
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            # Si el usuario existe y la contraseña es correcta, inicia sesión
            login(request, user)
            return redirect('inicio')
        else:
            # Si la autenticación falla, vuelve a mostrar el formulario con un mensaje de error
            context = {'error': 'Nombre de usuario o contraseña incorrectos.'}
            return render(request, 'login.html', context)
    
    # Si es GET, solo muestra el formulario
    return render(request, 'login.html')

def logout_view(request):
    """Cierra la sesión del usuario."""
    logout(request)
    return redirect('inicio')


def like_post(request, post_id):
    """Alterna el 'me gusta' para una publicación.

    Si el usuario no está autenticado, redirige a login. Recibe POST desde
    un formulario en la plantilla y redirige a la página anterior.
    """
    if not request.user.is_authenticated:
        return redirect('login')

    post = get_object_or_404(Post, id=post_id)

    if request.method == 'POST':
        if request.user in post.likes.all():
            post.likes.remove(request.user)
        else:
            post.likes.add(request.user)

    # Volver a la página desde donde vino la petición (referer) o a 'inicio'
    return redirect(request.META.get('HTTP_REFERER', 'inicio'))

# --- Vistas de Perfil y Seguimiento ---

def perfil(request):
    """Muestra el perfil del usuario autenticado."""
    if not request.user.is_authenticated:
        return redirect('login')

    # Mostrar historial de publicaciones que el usuario ha creado en el feed
    posts = Post.objects.filter(author=request.user).order_by('-created_at')
    context = {
        'posts': posts,
    }
    return render(request, 'perfil.html', context)

def amigos(request):
    """Muestra la lista de amigos (personas que sigue el usuario)."""
    if not request.user.is_authenticated:
        return redirect('login')
    # Perfil actual
    try:
        current_profile = request.user.profile
    except Profile.DoesNotExist:
        # Si por alguna razón no existe el perfil, crear uno
        current_profile = Profile.objects.create(user=request.user)

    # Lista de todos los perfiles excepto el propio
    all_profiles = Profile.objects.exclude(id=current_profile.id).select_related('user')

    # Construir lista marcando si el usuario ya sigue a cada perfil
    profiles = []
    following_ids = set(current_profile.following.values_list('id', flat=True))
    for p in all_profiles:
        profiles.append({
            'profile': p,
            'is_following': p.id in following_ids,
        })

    context = {
        'profiles': profiles,
        'following_count': current_profile.following.count(),
        'followers_count': current_profile.followers.count(),
    }
    return render(request, 'amigos.html', context)


def toggle_friend(request, profile_id):
    """Agrega o elimina un amigo (seguir/dejar de seguir) desde la interfaz de amigos.

    Se espera un POST desde la plantilla. Redirige a la página anterior.
    """
    if not request.user.is_authenticated:
        return redirect('login')

    current_profile = get_object_or_404(Profile, user=request.user)
    target = get_object_or_404(Profile, id=profile_id)

    if request.method == 'POST':
        if target in current_profile.following.all():
            current_profile.following.remove(target)
        else:
            current_profile.following.add(target)

    return redirect(request.META.get('HTTP_REFERER', 'amigos'))

# --- Vistas de Mensajería ---

def mensajes(request):
    """Muestra los mensajes del usuario."""
    if not request.user.is_authenticated:
        return redirect('login')
    # Perfil actual
    try:
        current_profile = request.user.profile
    except Profile.DoesNotExist:
        current_profile = Profile.objects.create(user=request.user)

    # Determinar los "amigos" como perfiles con relación mutua (ambos se siguen)
    friends = []
    for p in current_profile.following.all().select_related('user'):
        if current_profile in p.following.all():
            friends.append(p)

    # Usuario seleccionado en la conversación (username pasado por GET)
    selected_username = request.GET.get('u')
    selected_user = None
    messages = []

    if selected_username:
        try:
            selected_profile = Profile.objects.select_related('user').get(user__username=selected_username)
            selected_user = selected_profile.user
            # Solo permitir ver/mandar mensajes si son amigos mutuos
            if selected_profile in friends:
                messages = Message.objects.filter(
                    Q(sender=request.user, recipient=selected_user) |
                    Q(sender=selected_user, recipient=request.user)
                ).order_by('created_at')[:200]
            else:
                selected_user = None
        except Profile.DoesNotExist:
            selected_user = None

    # Envío de mensaje (form en la misma página)
    if request.method == 'POST':
        recipient_username = request.POST.get('recipient')
        content = request.POST.get('content', '').strip()
        if recipient_username and content:
            try:
                recipient_profile = Profile.objects.select_related('user').get(user__username=recipient_username)
                recipient_user = recipient_profile.user
                # Permitir enviar solo si son amigos mutuos
                if recipient_profile in friends:
                    Message.objects.create(sender=request.user, recipient=recipient_user, content=content)
            except Profile.DoesNotExist:
                pass
        # Redirigir a la conversación del destinatario
        return redirect(f"{request.path}?u={recipient_username}")

    context = {
        'friends': friends,
        'selected_user': selected_user,
        'messages': messages,
    }
    return render(request, 'mensajes.html', context)

def notificaciones(request):
    """Muestra las notificaciones del usuario."""
    if not request.user.is_authenticated:
        return redirect('login')
    return render(request, 'notificaciones.html')

# --- Vistas de Páginas Estáticas ---

def acerca(request):
    """Página de información sobre la aplicación."""
    return render(request, 'acerca.html')

def ayuda(request):
    """Página de ayuda y soporte."""
    return render(request, 'ayuda.html')

def privacidad(request):
    """Política de privacidad."""
    return render(request, 'privacidad.html')

def terminos(request):
    """Términos de servicio."""
    return render(request, 'terminos.html')

def contacto(request):
    """Formulario de contacto."""
    return render(request, 'contacto.html')