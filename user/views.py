from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import TemplateView, ListView, DetailView, CreateView
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.utils import timezone
from django.urls import reverse_lazy
from django.db.models import Q
from django.http import Http404
from django.contrib import messages
from django.core.exceptions import PermissionDenied

from shop.models import *
from user.models import *


class UserHomeView(LoginRequiredMixin, ListView):
    model = Product
    context_object_name = 'userproduct'
    template_name = 'home.html'
    login_url = '/login/'
    # paginate_by = 12

    def get_queryset(self):
        queryset = Product.objects.select_related('category') \
                                  .filter(status='available') \
                                  .order_by('category__name', 'name')

        search_query = self.request.GET.get('search', '').strip()
        category_id = self.request.GET.get('category', '').strip()

        # Filter by search term (only within available products)
        if search_query:
            queryset = queryset.filter(
                Q(name__icontains=search_query) |
                Q(category__name__icontains=search_query) |
                Q(description__icontains=search_query)
            )

        # Filter by category (only within available products)
        if category_id:
            try:
                category_id = int(category_id)
                queryset = queryset.filter(category__id=category_id)
            except (ValueError, TypeError):
                pass  # Ignore invalid category ID

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all().order_by('name')
        context['current_search'] = self.request.GET.get('search', '')
        context['current_category'] = self.request.GET.get('category', '')
        return context


    
class ProductDetails(DetailView):
    model = Product
    context_object_name = 'productdetails'
    fields = ['name', 'description']  
    template_name = 'product_details.html'
    
    def get_object(self, queryset=None):
        """Override to handle product not found"""
        try:
            return super().get_object(queryset)
        except Http404:
            messages.error(self.request, "The product you're looking for doesn't exist.")
            return None
    
    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object is None:
            return redirect('home')  # or render custom 404
        context = self.get_context_data(object=self.object)
        return self.render_to_response(context)


@login_required(login_url='/login/')  # Specify login URL
def add_to_cart(request, product_id):
    try:
        user = request.user
        if not user.is_authenticated:
            messages.error(request, "Please log in to add items to cart.")
            return redirect('login')
            
        product = get_object_or_404(Product, id=product_id)

        qty_to_add = int(request.GET.get('qty', 1))
        
        # Validate quantity
        if qty_to_add <= 0:
            messages.error(request, "Invalid quantity specified.")
            return redirect('product_details', pk=product_id)

        # Step 1: Get or create pending order for user
        order, created = OrderMaster.objects.get_or_create(
            user=user,
            status='pending',
            defaults={'total': 0, 'date': timezone.now()}
        )

        # Step 2: Check if product already in orderdetails
        order_detail_qs = OrderDetails.objects.filter(ordermaster=order, product=product)
        
        if order_detail_qs.exists():
            detail = order_detail_qs.first()
            detail.qty += qty_to_add
            detail.amount = detail.qty * product.price
            detail.save()
            messages.success(request, f"Updated {product.name} quantity in cart.")
        else:
            OrderDetails.objects.create(
                ordermaster=order,
                product=product,
                qty=qty_to_add,
                amount=qty_to_add * product.price,
                date=timezone.now()
            )
            messages.success(request, f"Added {product.name} to cart.")

        # Step 3: Update order total
        total = sum(d.amount for d in OrderDetails.objects.filter(ordermaster=order))
        order.total = total
        order.save()

        return redirect('Viewcart')
        
    except Product.DoesNotExist:
        messages.error(request, "Product not found.")
        return redirect('home')
    except ValueError:
        messages.error(request, "Invalid quantity specified.")
        return redirect('home')
    except Exception as e:
        messages.error(request, "An error occurred while adding to cart.")
        return redirect('home')


@login_required(login_url='/login/')
def increase_qty(request, item_id):
    try:
        if not request.user.is_authenticated:
            raise PermissionDenied("Authentication required")
            
        item = get_object_or_404(
            OrderDetails, 
            id=item_id, 
            ordermaster__user=request.user, 
            ordermaster__status='pending'
        )
        
        item.qty += 1
        item.amount = item.qty * item.product.price
        item.save()

        # Update total
        order = item.ordermaster
        order.total = sum(d.amount for d in order.details.all())
        order.save()

        messages.success(request, f"Increased {item.product.name} quantity.")
        return redirect('Viewcart')
        
    except OrderDetails.DoesNotExist:
        messages.error(request, "Cart item not found.")
        return redirect('Viewcart')
    except PermissionDenied:
        return redirect('login')
    except Exception as e:
        messages.error(request, "An error occurred while updating quantity.")
        return redirect('Viewcart')


@login_required(login_url='/login/')
def decrease_qty(request, item_id):
    try:
        if not request.user.is_authenticated:
            raise PermissionDenied("Authentication required")
            
        item = get_object_or_404(
            OrderDetails, 
            id=item_id, 
            ordermaster__user=request.user, 
            ordermaster__status='pending'
        )

        if item.qty > 1:
            item.qty -= 1
            item.amount = item.qty * item.product.price
            item.save()
            messages.success(request, f"Decreased {item.product.name} quantity.")
        else:
            product_name = item.product.name
            item.delete()
            messages.success(request, f"Removed {product_name} from cart.")

        # Update total
        order = item.ordermaster
        remaining_items = order.details.all()
        if remaining_items.exists():
            order.total = sum(d.amount for d in remaining_items)
            order.save()
        else:
            order.total = 0
            order.save()

        return redirect('Viewcart')
        
    except OrderDetails.DoesNotExist:
        messages.error(request, "Cart item not found.")
        return redirect('Viewcart')
    except PermissionDenied:
        return redirect('login')
    except Exception as e:
        messages.error(request, "An error occurred while updating quantity.")
        return redirect('Viewcart')


class ViewCart(LoginRequiredMixin, ListView):
    model = OrderDetails
    template_name = 'Viewcart.html'
    context_object_name = 'cart_items'
    login_url = '/login/'  # Specify login URL
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.info(request, "Please log in to view your cart.")
            return redirect(self.get_login_url())
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        try:
            self.order = OrderMaster.objects.get(
                user=self.request.user, 
                status='pending'
            )
            return OrderDetails.objects.filter(ordermaster=self.order)
        except OrderMaster.DoesNotExist:
            self.order = None
            return OrderDetails.objects.none()
        except Exception as e:
            messages.error(self.request, "Error loading cart items.")
            self.order = None
            return OrderDetails.objects.none()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['order'] = self.order
        if self.order is None:
            context['cart_empty'] = True
        return context


@login_required(login_url='/login/')
def remove_from_cart(request, pk):
    try:
        if not request.user.is_authenticated:
            raise PermissionDenied("Authentication required")
            
        item = get_object_or_404(
            OrderDetails, 
            id=pk, 
            ordermaster__user=request.user, 
            ordermaster__status='pending'
        )
        
        product_name = item.product.name
        order = item.ordermaster
        item.delete()

        # Update total
        remaining_items = OrderDetails.objects.filter(ordermaster=order)
        if remaining_items.exists():
            order.total = sum(detail.amount for detail in remaining_items)
        else:
            order.total = 0
        order.save()

        messages.success(request, f"Removed {product_name} from cart.")
        return redirect('Viewcart')
        
    except OrderDetails.DoesNotExist:
        messages.error(request, "Cart item not found.")
        return redirect('Viewcart')
    except PermissionDenied:
        return redirect('login')
    except Exception as e:
        messages.error(request, "An error occurred while removing item.")
        return redirect('Viewcart')


class ViewMyOrders(LoginRequiredMixin, ListView):
    model = OrderMaster
    context_object_name = 'orders'
    template_name = 'viewmyorders.html'
    login_url = '/login/'
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.info(request, "Please log in to view your orders.")
            return redirect(self.get_login_url())
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        try:
            return OrderMaster.objects.filter(
                user=self.request.user
            ).filter(
                Q(status='paid') | Q(status='pickup') | Q(status='delivered') | 
                Q(status='cancelled') | Q(status='processing') |Q(status='cash on delivery')
            ).order_by('-date')
        except Exception as e:
            messages.error(self.request, "Error loading your orders.")
            return OrderMaster.objects.none()


@login_required(login_url='/login/')
def cancelled(request, order_id):
    try:
        if not request.user.is_authenticated:
            raise PermissionDenied("Authentication required")
            
        order = get_object_or_404(
            OrderMaster.objects.filter(
                Q(status='paid') | Q(status='pickup') | Q(status='processing'),
                id=order_id,
                user=request.user  # Ensure user owns the order
            )
        )
        
        order.status = 'cancelled'
        order.save()
        messages.success(request, f"Order #{order.id} has been cancelled.")
        return redirect('viewmyorders')
        
    except OrderMaster.DoesNotExist:
        messages.error(request, "Order not found or cannot be cancelled.")
        return redirect('viewmyorders')
    except PermissionDenied:
        return redirect('login')
    except Exception as e:
        messages.error(request, "An error occurred while cancelling the order.")
        return redirect('viewmyorders')
    
    

class MakePayment(LoginRequiredMixin, CreateView):
    model = Payment
    fields = []
    template_name = 'make_payment.html'
    success_url = reverse_lazy('home')
    context_object_name = 'payment'
    login_url = '/login/'

    def dispatch(self, request, *args, **kwargs):
        try:
            self.order = get_object_or_404(
                OrderMaster,
                id=self.kwargs['order_id'],
                user=request.user,
                status='pending'
            )
            return super().dispatch(request, *args, **kwargs)
        except OrderMaster.DoesNotExist:
            messages.error(request, "Order not found or cannot be processed.")
            return redirect('viewmyorders')
        except PermissionDenied:
            return redirect('login')
        except Exception:
            messages.error(request, "An error occurred while processing the request.")
            return redirect('viewmyorders')

    def form_valid(self, form):
        try:
            post = self.request.POST
            payment_method = post.get('payment_method')

            form.instance.user = self.request.user
            form.instance.ordermaster = self.order
            form.instance.total = self.order.total
            form.instance.method = payment_method

            if payment_method == 'upi':
                form.instance.upi_id = post.get('upi_id')
                new_order_status = 'processing'  # For UPI, processing status

            elif payment_method == 'cod':
                form.instance.captcha_input = post.get('captcha_input')
                new_order_status = 'cash on delivery'  # Custom status for COD

            else:
                form.add_error(None, "Invalid payment method selected.")
                return self.form_invalid(form)

            response = super().form_valid(form)

            # Update order status based on method
            self.order.status = new_order_status
            self.order.save()

            messages.success(self.request, "Payment successful.")
            return response

        except Exception:
            messages.error(self.request, "An error occurred while submitting payment.")
            return redirect('viewmyorders')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['order'] = self.order
        context['cart_items'] = OrderDetails.objects.filter(ordermaster=self.order)
        context['total'] = self.order.total
        return context
    
    
def download_invoice(request, order_id):
    order = get_object_or_404(OrderMaster, id=order_id)
    order_details = OrderDetails.objects.filter(ordermaster=order)

    context = {
        'order': order,
        'order_details': order_details,
        'user': order.user,  # assuming ForeignKey from OrderMaster to User
    }
    return render(request, 'download_invoice.html', context)


# Custom error handlers (add to urls.py)
def custom_404_view(request, exception):
    """Custom 404 error handler"""
    return render(request, '404.html', status=404)

def custom_500_view(request):
    """Custom 500 error handler"""
    return render(request, '500.html', status=500)

def custom_403_view(request, exception):
    """Custom 403 error handler"""
    return render(request, '403.html', status=403)


