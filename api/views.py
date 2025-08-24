from django.views import View
from django.views.generic import TemplateView, FormView
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login as auth_login ,logout
from django.contrib.auth.models import User
from django.contrib import messages
from api.models import*
from django.template.loader import render_to_string

from django.views.generic import TemplateView
from shop.models import Product

from django.core.mail import EmailMessage
from django.conf import settings

from django.utils.html import strip_tags

import logging
import traceback

from django.views import View
from django.shortcuts import render, redirect


from django.db import IntegrityError




def signout(request):
    logout(request)
    return redirect('index')

class IndexView(TemplateView):
    template_name = "index.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['range_products'] = Product.objects.all().order_by('category__name', 'name')
        return context

from .models import Customer  # adjust import as needed

logger = logging.getLogger(__name__)

class RegistrationView(View):
    def get(self, request):
        return render(request, "register.html")

    def post(self, request):
        if 'register' in request.POST:
            username = request.POST.get('username', '').strip()
            password = request.POST.get('password', '').strip()
            email = request.POST.get('email', '').strip()
            address = request.POST.get('address', '').strip()
            phone = request.POST.get('phone', '').strip()

            # Basic validation
            if not all([username, password, email, address, phone]):
                messages.error(request, 'All fields are required.')
                return render(request, "register.html")

            if User.objects.filter(username=username).exists():
                messages.error(request, 'Username already taken.')
                return render(request, "register.html")

            try:
                user = User.objects.create_user(
                    username=username,
                    password=password,
                    email=email
                )
                Customer.objects.create(
                    name=username,
                    user=user,
                    address=address,
                    phone=phone,
                    usertype='user'
                )
                messages.success(request, 'Registration successful. Please log in.')
                return redirect('login')

            except IntegrityError as e:
                logger.error(f"Integrity error during registration: {e}")
                messages.error(request, 'Duplicate username or invalid data.')
            except Exception as e:
                logger.exception(f"Unexpected error during registration: {e}")
                messages.error(request, 'An unexpected error occurred. Please try again.')

        return render(request, "register.html")

    
    
    
class ShopRegistrationView(View):
    def get(self, request):
        return render(request, "shopreg.html")

    def post(self, request):
        if 'shopreg' in request.POST:
            username = request.POST.get('username')
            password = request.POST.get('password')
            email = request.POST.get('email')
            address = request.POST.get('address')
            phone = request.POST.get('phone')

            try:
                print("enter into try catch")
                user = User.objects.create_user(username=username, password=password, email=email)
                Customer.objects.create(name=username, user=user, address=address, phone=phone, usertype='shop')
                
                return redirect('login')
            except Exception:
                messages.error(request, 'Duplicate username or invalid')

        return render(request, "shopreg.html")
class LoginView(View):
    def get(self, request):
        return render(request, "login.html")

    def post(self, request):
        if 'login' in request.POST:
            username = request.POST.get('username')
            password = request.POST.get('password')
            user = authenticate(request, username=username, password=password)

            if user:
                auth_login(request, user)
                try:
                    customer = user.customer_profile
                    if customer.usertype == 'user':
                        return redirect('home')
                    elif customer.usertype == 'shop':
                        return redirect('shophome')
                    else:
                        messages.error(request, 'Unknown user type.')
                except Customer.DoesNotExist:
                    messages.error(request, 'User profile not found.')
            else:
                messages.error(request, 'Invalid username or password.')

        return render(request, "login.html")
    



logger = logging.getLogger(__name__)

def submit_contact(request):
    if request.method == 'POST':
        try:
            name = request.POST.get('name', '').strip()
            email = request.POST.get('email', '').strip()
            phone = request.POST.get('phone', '').strip()
            subject = request.POST.get('subject', '').strip()
            message_text = request.POST.get('message', '').strip()

            if not all([name, email, phone, subject, message_text]):
                messages.error(request, 'Please fill in all required fields.')
                return redirect('/')

            contact_submission = ContactSubmission.objects.create(
                name=name,
                email=email,
                phone=phone,
                subject=subject,
                message=message_text,
            )

            # Email to admin
            email_context = {
                'name': name,
                'email': email,
                'phone': phone,
                'subject': subject,
                'message': message_text,
                'submitted_at': contact_submission.submitted_at,
                'submission_id': contact_submission.id,
            }

            html_message = render_to_string('email/contact_notification.html', email_context)
            plain_message = strip_tags(html_message)
            
            
        
            # Email to admin
            admin_email = EmailMessage(
                subject=f'New Contact Form Submission - {subject}',
                body=plain_message,
                from_email=settings.EMAIL_HOST_USER,  # must match Gmail account
                to=['reshmakamath163@gmail.com'],
            )
            admin_email.content_subtype = 'html'
            admin_email.send()
            

            # Confirmation email to user
            user_context = {
                'name': name,
                'email': email,
                'subject': subject,
            }
            
            print(email)

            user_html = render_to_string('email/contact_confirmation.html', user_context)
            user_plain = strip_tags(user_html)

            # Confirmation email to user
            user_email_msg = EmailMessage(
                subject='Thank you for contacting Lazza Ice Cream!',
                body=user_plain,
                from_email=settings.EMAIL_HOST_USER,
              
                to=[email],
            )
            user_email_msg.content_subtype = 'html'
            user_email_msg.send(fail_silently=True)

            messages.success(request, 'Thank you for your message! We\'ll get back to you soon.')
            logger.info(f'Contact form submitted successfully by {name} ({email})')

        except Exception as e:
            logger.error(f'Email sending failed: {str(e)}\n{traceback.format_exc()}')
            messages.success(request, 'Your message has been saved, but there was an issue sending the email notification.' )

    return redirect('/')
