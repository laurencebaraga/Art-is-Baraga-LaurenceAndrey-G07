from django.urls import path
from . import views

urlpatterns = [
    path('', views.gallery_list, name='gallery'),
    path('mine/', views.my_artworks, name='my_artworks'),
    path('upload/', views.artwork_create, name='artwork_create'),
    path('<int:pk>/', views.artwork_detail, name='artwork_detail'),
    path('<int:pk>/edit/', views.artwork_update, name='artwork_update'),
    path('<int:pk>/delete/', views.artwork_delete, name='artwork_delete'),
    path('<int:pk>/critique/', views.critique_create, name='critique_create'),
    path('critique/<int:pk>/edit/', views.critique_update, name='critique_update'),
    path('critique/<int:pk>/delete/', views.critique_delete, name='critique_delete'),
    path('<int:pk>/like/', views.like_toggle, name='like_toggle'),
    path('<int:pk>/comment/', views.comment_create, name='comment_create'),
    path('comment/<int:pk>/edit/', views.comment_update, name='comment_update'),
    path('comment/<int:pk>/delete/', views.comment_delete, name='comment_delete'),
]

