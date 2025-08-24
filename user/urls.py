

# user/urls.py (user app urls)
from django.urls import path
from . import views

urlpatterns = [
    path('', views.UserHomeView.as_view(), name='home'),
    path('product/<int:pk>/', views.ProductDetails.as_view(), name='product_details'),
    path('add-to-cart/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/', views.ViewCart.as_view(), name='Viewcart'),
    path('increase-qty/<int:item_id>/', views.increase_qty, name='increase_qty'),
    path('decrease-qty/<int:item_id>/', views.decrease_qty, name='decrease_qty'),
    path('remove-from-cart/<int:pk>/', views.remove_from_cart, name='remove_from_cart'),
    path('my-orders/', views.ViewMyOrders.as_view(), name='viewmyorders'),
    path('cancelled/<int:order_id>/', views.cancelled, name='cancelled'),
    path('payment/<int:order_id>/', views.MakePayment.as_view(), name='make_payment'),
     path('download_invoice/<int:order_id>/', views.download_invoice, name='download_invoice'),
]