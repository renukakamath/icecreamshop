"""
URL configuration for newproject project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path,include

from shop.views import *

urlpatterns = [
   
 
 path('', Shophome.as_view(), name='shophome'),
 path('addcategory/',AddCategory.as_view(),name='addcategory'),
 path('addproduct/',Addproduct.as_view(),name='addproduct'),
 path('viewcategory/',ViewCategory.as_view(),name='viewcategory'),
 path('viewproduct/',ViewProduct.as_view(),name='viewproduct'),
path('edit_category/<int:pk>/', EditCategoryView.as_view(), name='edit_category'),
path('delete_category/<int:pk>/', delete_category, name='delete_category'),
path('edit_product/<int:pk>/', Updateproduct.as_view(), name='edit_product'),
path('delete_product/<int:pk>/', delete_product, name='delete_product'),
path('shop_vieworders',ShopVieworders.as_view(),name='shop_vieworders'),
path('pickup/<int:order_id>/', pickup, name='pickup'),
path('delivered/<int:order_id>/',delivered, name='delivered'),
path('paid/<int:order_id>/',paid, name='paid'),
path('fake/<int:order_id>/',fake, name='fake')   ,
path('product/<int:pk>/toggle-status/', toggle_product_status, name='toggle_product_status'),
path('check-pending-orders/', check_pending_orders, name='check_pending_orders'),

]
