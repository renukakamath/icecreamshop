from django.urls import path
from api.views import *

urlpatterns = [
    path('', IndexView.as_view(), name='index'),
    path('register/', RegistrationView.as_view(), name='register'),
    path('shopreg/', ShopRegistrationView.as_view(), name='shopreg'),
    path('login/', LoginView.as_view(), name='login'),
     path('logout/',signout,name='logout'),
      path('submit-contact/', submit_contact, name='submit_contact'),
]
