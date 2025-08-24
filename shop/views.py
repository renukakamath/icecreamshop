from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import TemplateView, CreateView, ListView, DeleteView, UpdateView
from shop.models import *
from django.urls import reverse_lazy
from user.models import *
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Sum, Q
from django.contrib.auth.models import User
from django.contrib.auth import logout
from django.contrib import messages
from django.http import HttpResponseRedirect
from django.utils.decorators import method_decorator
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from datetime import datetime
import matplotlib.pyplot as plt
import calendar
import os
from io import BytesIO
import base64


# Decorator to prevent logged-in users from accessing login page
def anonymous_required(view_func):
    def wrapped_view(request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('shophome')  # Redirect to shop home if already logged in
        return view_func(request, *args, **kwargs)
    return wrapped_view


# Decorator to prevent caching and browser back button issues
def prevent_back_after_logout(view_func):
    @never_cache
    @csrf_protect
    def wrapped_view(request, *args, **kwargs):
        response = view_func(request, *args, **kwargs)
        response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response['Pragma'] = 'no-cache'
        response['Expires'] = '0'
        return response
    return wrapped_view

@method_decorator([login_required, never_cache], name='dispatch')
class Shophome(TemplateView):
    template_name = 'shophome.html'

    def dispatch(self, request, *args, **kwargs):
        response = super().dispatch(request, *args, **kwargs)
        response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response['Pragma'] = 'no-cache'
        response['Expires'] = '0'
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # 📊 Basic stats
        context['total_products'] = Product.objects.count()
        context['total_orders'] = OrderMaster.objects.filter(status='delivered').count()
        context['total_customers'] = User.objects.filter(customer_profile__usertype='user').count()

        total_revenue = OrderMaster.objects.filter(status='delivered').aggregate(total=Sum('total'))['total'] or 0
        context['total_revenue'] = total_revenue

        # 🎯 Target revenue
        target_amount = 35000
        context['target_amount'] = target_amount

        # 📅 Month filter
        selected_month = self.request.GET.get('month')
        context['selected_month'] = selected_month

        if selected_month:
            try:
                month_date = datetime.strptime(selected_month, "%Y-%m")
                filtered_orders = OrderMaster.objects.filter(
                    date__year=month_date.year,
                    date__month=month_date.month,
                    status='delivered'
                )
                monthly_total = filtered_orders.aggregate(total=Sum('total'))['total'] or 0
                context['monthly_total'] = monthly_total

                # 🥧 Pie chart for selected month vs target
                achieved = monthly_total
                remaining = max(target_amount - achieved, 0)
                values = [achieved, remaining]
                labels = [f"Achieved ₹{achieved}", f"Remaining ₹{remaining}"]
                colors = ['#4CAF50', "#FF0707"]

                fig, ax = plt.subplots(figsize=(6, 6))
                ax.pie(values  , labels=labels, autopct='%1.1f%%', startangle=90, colors=colors)
                ax.set_title(f"Sales Progress for {calendar.month_name[month_date.month]} {month_date.year}")
                ax.axis('equal')

            except ValueError:
                context['monthly_total'] = 0
                fig, ax = plt.subplots(figsize=(6, 6))
                ax.text(0.5, 0.5, 'Invalid month format', horizontalalignment='center', verticalalignment='center')
                ax.axis('off')
        else:
            context['monthly_total'] = None
            fig, ax = plt.subplots(figsize=(6, 6))
            ax.text(0.5, 0.5, 'No month selected', horizontalalignment='center', verticalalignment='center')
            ax.axis('off')

        # 🔄 Convert chart to base64
        buffer = BytesIO()
        plt.savefig(buffer, format='png')
        buffer.seek(0)
        image_png = buffer.getvalue()
        buffer.close()
        chart_base64 = base64.b64encode(image_png).decode('utf-8')
        chart_url = f'data:image/png;base64,{chart_base64}'
        context['chart_url'] = chart_url

        return context

class AddCategory(LoginRequiredMixin, CreateView):
    model = Category
    fields = ['name', 'description' , 'cimage']
    template_name = 'addcategory.html'
    success_url = reverse_lazy('addcategory')
    login_url = reverse_lazy('login')  # Use reverse_lazy for URL resolution

    @method_decorator(never_cache)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)
    
    
@login_required
def toggle_product_status(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        product.status = 'not_available' if product.status == 'available' else 'available'
        product.save()
    return redirect('viewproduct')  # Or your actual view name


class Addproduct(LoginRequiredMixin, CreateView):
    model = Product
    fields = ['category', 'name', 'description', 'price', 'image', 'quantity' ,'status']
    template_name = 'addproduct.html'
    success_url = reverse_lazy('addproduct')
    login_url = reverse_lazy('login')

    @method_decorator(never_cache)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)


class ViewProduct(LoginRequiredMixin, ListView):
    model = Product
    context_object_name = 'product'
    template_name = 'viewproduct.html'
    login_url = reverse_lazy('login')

    def get_queryset(self):
        return Product.objects.all().order_by('quantity')

    @method_decorator(never_cache)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)


class ViewCategory(LoginRequiredMixin, ListView):
    model = Category
    fields = ['name', 'description','cimage']
    context_object_name = 'category'
    template_name = 'viewcategory.html'
    login_url = reverse_lazy('login')

    @method_decorator(never_cache)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)


class EditCategoryView(LoginRequiredMixin, UpdateView):
    model = Category
    fields = ['name', 'description' ,'cimage']
    template_name = 'addcategory.html'
    success_url = reverse_lazy('viewcategory')
    login_url = reverse_lazy('login')

    @method_decorator(never_cache)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)


@login_required
@never_cache
def delete_category(request, pk):
    category = get_object_or_404(Category, pk=pk)
    category.delete()
    messages.success(request, 'Category deleted successfully!')
    return redirect('viewcategory')


class Updateproduct(LoginRequiredMixin, UpdateView):
    model = Product
    fields = ['category', 'name', 'description', 'price', 'image', 'quantity']
    template_name = 'addproduct.html'
    success_url = reverse_lazy('viewproduct')
    login_url = reverse_lazy('login')

    @method_decorator(never_cache)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)


@login_required
@never_cache
def delete_product(request, pk):
    product = get_object_or_404(Product, pk=pk)
    product.delete()
    messages.success(request, 'Product deleted successfully!')
    return redirect('viewproduct')



class ShopVieworders(LoginRequiredMixin, ListView):
    model = OrderMaster
    context_object_name = 'orders'
    template_name = 'shop_vieworders.html'
    login_url = reverse_lazy('login')

    @method_decorator(never_cache)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        selected_status = self.request.GET.get('status')
        valid_statuses = [
            'paid', 'pickup', 'processing', 'delivered',
            'cancelled', 'fake order', 'cash on delivery'
        ]

        if selected_status in valid_statuses:
            return OrderMaster.objects.filter(status=selected_status).select_related('user').order_by('-date')

        return OrderMaster.objects.filter(
            Q(status__in=valid_statuses)
        ).select_related('user').order_by('-date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['status_list'] = [
            'paid', 'cancelled', 'cash on delivery',
            'pickup', 'processing', 'delivered', 'fake order'
        ]
        return context



from django.db.models import Q

@login_required
@never_cache
def pickup(request, order_id):
    order = get_object_or_404(
        OrderMaster.objects.filter(
            Q(status='paid') | Q(status='cash on delivery'),
            id=order_id
        )
    )
    order.status = 'pickup'
    order.save()
    messages.success(request, f'Order #{order_id} marked as pickup!')
    return redirect('shop_vieworders')


@login_required
@never_cache
def delivered(request, order_id):
    order = get_object_or_404(OrderMaster, id=order_id, status='pickup')
    order.status = 'delivered'
    order.save()
    messages.success(request, f'Order #{order_id} marked as delivered!')
    return redirect('shop_vieworders')


@login_required
@never_cache
def fake(request, order_id):
    order = get_object_or_404(OrderMaster, id=order_id, status='processing')
    order.status = 'fake order'
    order.save()
    messages.warning(request, f'Order #{order_id} marked as fake order!')
    return redirect('shop_vieworders')

@login_required
@never_cache
def paid(request, order_id):
    # Step 1: Get the order (must be in processing status)
    order = get_object_or_404(OrderMaster, id=order_id, status='processing')

    # Step 2: Fetch order items
    order_items = OrderDetails.objects.filter(ordermaster=order)

    # Step 3: Check and reduce stock
    for item in order_items:
        product = item.product
        if product.quantity >= item.qty:
            product.quantity -= item.qty
            product.save()
        else:
            messages.error(
                request,
                f'❌ Not enough stock for {product.name}. Available: {product.quantity}, Required: {item.qty}'
            )
            return redirect('shop_vieworders')

    # Step 4: Update order status
    order.status = 'paid'
    order.save()

    # Step 5: Create a Payment entry
    Payment.objects.create(
        ordermaster=order,
        user=order.user,
        total=order.total,
        date=timezone.now()
    )

    # Step 6: Show confirmation
    messages.success(request, f'✅ Order #{order_id} marked as paid and stock updated. Payment recorded.')

    return redirect('shop_vieworders')



@prevent_back_after_logout
def shop_logout(request):
    """Custom logout view with cache prevention"""
    logout(request)
    messages.success(request, 'You have been successfully logged out!')
    response = redirect('login')  # Redirect to login page
    
    # Clear all cache-related headers
    response['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0'
    response['Pragma'] = 'no-cache'
    response['Expires'] = '0'
    
    return response


# View for login page (add this to your login app or wherever you handle login)
@anonymous_required
@prevent_back_after_logout
def shop_login_view(request):
    """
    Custom login view that prevents logged-in users from accessing login page
    Add this to your login handling views
    """
    # Your login logic here
    if request.method == 'POST':
        # Handle login form submission
        pass
    
    return render(request, 'login.html')  # Your login template


@login_required
@require_GET
def check_pending_orders(request):
    has_pending = OrderMaster.objects.filter(
        status__in=['processing', 'cash on delivery']
    ).exists()
    return JsonResponse({'has_pending': has_pending})

