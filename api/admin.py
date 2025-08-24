from django.contrib import admin

from user.models import *
from shop.models import *

# Register your models here.
admin.site.register(OrderMaster)
admin.site.register(OrderDetails)
admin.site.register(Payment)
admin.site.register(Product)




# admin.py
from django.contrib import admin
from .models import ContactSubmission

@admin.register(ContactSubmission)
class ContactSubmissionAdmin(admin.ModelAdmin):
    list_display = ['name', 'email', 'subject', 'submitted_at', 'is_read']
    list_filter = ['subject', 'is_read', 'submitted_at']
    search_fields = ['name', 'email', 'subject']
    readonly_fields = ['submitted_at']
    list_per_page = 20
    
    fieldsets = (
        ('Contact Information', {
            'fields': ('name', 'email', 'phone')
        }),
        ('Message Details', {
            'fields': ('subject', 'message')
        }),
        ('Metadata', {
            'fields': ('submitted_at', 'is_read'),
            'classes': ('collapse',)
        }),
    )
    
    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)
        self.message_user(request, f"{queryset.count()} submissions marked as read.")
    
    mark_as_read.short_description = "Mark selected submissions as read"
    
    actions = [mark_as_read]
