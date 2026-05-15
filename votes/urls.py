from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/',  views.voting_dashboard,  name='voting-dashboard'),
    path('input/',  views.voting_input,  name='voting-input'),
    path('toggle/',  views.voting_toggle, name='voting-toggle'),
    path('success/',  views.voting_success, name='voting-success'),
    path('api/realtime/',views.voting_realtime_api, name='voting-realtime-api'),
    path('assign-delegate/', views.voting_assign_delegate, name='voting-assign-delegate'),
]