from django.db import models
from django.contrib.auth.models import User
from api.models import *
from shop.models import Product  # ensure Product model is properly defined in shops.models


class OrderMaster(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    total = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateTimeField(auto_now_add=True)

    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('cash on delivery', 'Cash on Delivery'),
        ('pickup', 'pickup'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
        ('paid', 'Paid'),
        ('fake order','fake order')
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    def __str__(self):
        return f"Order #{self.id} by {self.user.username}"


class OrderDetails(models.Model):
    ordermaster = models.ForeignKey(OrderMaster, on_delete=models.CASCADE, related_name='details')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    qty = models.PositiveIntegerField()
    date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.product.name} x {self.qty} for Order #{self.ordermaster.id}"


class Payment(models.Model):
    ordermaster = models.ForeignKey(OrderMaster, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateTimeField(auto_now_add=True)


    # Optional fields for different methods
   

    def __str__(self):
        return f"Payment #{self.id} for Order #{self.ordermaster.id}"


