from django.urls import path
from . import views

urlpatterns = [
    path('google/', views.google_oauth, name='google_oauth'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.user_profile, name='user_profile'),
]