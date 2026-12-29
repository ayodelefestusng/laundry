# Create your models here.
import logging
from math import log
from pyclbr import Class
import random
import uuid
from attr import has
from django.db import models, transaction
import logging
from django.db import models, transaction

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from django.utils.crypto import get_random_string
import uuid
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey
from django.db import models
from django.core.validators import RegexValidator
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from decimal import Decimal
from django.db import models
# org/managers.py
from django.db import models
import logging
import sys
import os
from logging.handlers import RotatingFileHandler



import logging
from django.db import models
from django.utils import timezone

import logging
from django.db import models
from django.utils import timezone



from .middleware import _thread_locals



logger = logging.getLogger(__name__)
# logger = logging.getLogger("HR_AGENT")
logger.propagate = True 

LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "laundry.log")

if not logger.handlers:
    logging.captureWarnings(True)
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s [%(levelname)s] %(name)s:%(funcName)s:%(lineno)d - %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            RotatingFileHandler(LOG_FILE, maxBytes=5*1024*1024, backupCount=0, encoding="utf-8"),
        ],
        force=True,
    )
    
    

logger.propagate = True # Flow to root logger for persistence

# Suppress noisy libraries
logging.getLogger("watchfiles").setLevel(logging.WARNING)
logging.getLogger("aiosqlite").setLevel(logging.INFO)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("urllib3").setLevel(logging.WARNING)
logging.getLogger("langsmith").setLevel(logging.INFO)

def log_with_context(level, message, user):
    tenant = getattr(user, "tenant", "Global")
    username = getattr(user, "username", None) or str(user)
    logger.log(level, f"tenant={tenant}|user={username}|{message}")
# Auth user model instance
# ✅ Valid Nigerian phone prefixes (4-digit only)
VALID_PREFIXES = {
    '0809', '0817', '0818', '0909', '0908',  # 9mobile
    '0701', '0708', '0802', '0808', '0812', '0901', '0902', '0904', '0907', '0912', '0911',  # Airtel
    '0705', '0805', '0807', '0811', '0815', '0905', '0915',  # Glo
    '0804',  # Mtel
    '0703', '0706', '0803', '0806', '0810', '0813', '0814', '0816', '0903', '0906', '0913', '0916', '0704', '0707'  # MTN
}

# 📞 Validator for Nigerian phone prefixes
def validate_nigerian_phone(value):
    if not value.isdigit():
        raise ValidationError("Phone number must contain only digits.")
    if len(value) != 11:
        raise ValidationError("Phone number must be exactly 11 digits.")
    if value[:4] not in VALID_PREFIXES:
        raise ValidationError(f"Phone number must start with a valid Nigerian prefix. Got '{value[:4]}'.")




class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        # Pass extra_fields (like 'name') into the model constructor
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, phone=None, **extra_fields):
        user = self.create_user(email, password, **extra_fields)
        user.is_superuser = True
        user.is_staff = True
        if phone:
            user.phone = phone  
        user.save(using=self._db)
        return user



class CustomUser(AbstractBaseUser, PermissionsMixin):
    username = None  # 👈 Explicitly remove username field
    tenant = models.ForeignKey(
        "Tenant", on_delete=models.PROTECT, null=True, blank=True  # allow NULL
    )

    email = models.EmailField(unique=True)
    name = models.CharField(max_length=255, blank=True, null=True)
    phone = models.CharField(max_length=15, blank=True, null=True, validators=[validate_nigerian_phone])
    state = models.ForeignKey('State', on_delete=models.SET_NULL, null=True, blank=True)
    town = models.ForeignKey('Town', on_delete=models.SET_NULL, null=True, blank=True)
    address = models.CharField(max_length=255, blank=True, null=True, help_text="House/Street address")
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    line_manager = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="downline")
    deputy_person = models.ForeignKey("self", on_delete=models.SET_NULL, null=True, blank=True, related_name="deputy_for", help_text="Deputy head for automatic delegation.")

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)

    is_seller = models.BooleanField(default=False)
    is_buyer = models.BooleanField(default=True)

    mfa_secret = models.CharField(max_length=16, blank=True, null=True)
    mfa_enabled = models.BooleanField(default=False)

    groups = models.ManyToManyField(
        "auth.Group",
        related_name="myapp_users",
        blank=True,
        help_text="The groups this user belongs to.",
    )
    user_permissions = models.ManyToManyField(
        "auth.Permission",
        related_name="myapp_user_permissions",
        blank=True,
        help_text="Specific permissions for this user.",
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name"]

    objects = CustomUserManager()
    # Add this to your User model in user/models.py

    def __str__(self):
        return self.email

    class Meta:
        verbose_name = "User"
        verbose_name_plural = "Users"

    @property
    def is_employee(self):
        return self.groups.filter(name="Employee").exists()

    @property
    def is_hr_officer(self):
        return self.groups.filter(name="HR Officer").exists()

    @property
    def is_manager(self):
        return self.groups.filter(name="Manager").exists()

    @property
    def is_hr_manager(self):
        return self.groups.filter(name="HR Manager").exists()

    @property
    def is_hr_admin(self):
        return self.groups.filter(name="HR Admin").exists()

    @property
    def is_aggregator(self):
        return self.groups.filter(name="Aggregator").exists()
    @property
    def is_customer(self):
        return self.groups.filter(name="Customer").exists()



# class CustomUser1(AbstractBaseUser, PermissionsMixin):
#     email = models.EmailField(unique=True)
#     name =models.CharField( max_length=50,null=True)
#     phone = models.IntegerField()
#     is_active = models.BooleanField(default=True)
#     is_staff = models.BooleanField(default=False)

#     USERNAME_FIELD = "email"
#     phone = models.IntegerField(null=True, blank=True)

#     objects = CustomUserManager()

#     def __str__(self):
#         return self.email


# from .managers import CustomUserManager
ORDER_STATUS = (
    ('pending', 'Pending'),
     ('invoice_sent', 'Invoice Sent'),
    ('commented', 'Commented'),
    ('confirmed', 'Confirmed Order'),
    ('in_progress', 'In Progress'),
    ('ready_for_dispatch', 'Ready for Dispatch'),
    ('awaiting_dispatch', 'Awaiting Dispatch'),
    ('assigned_to_dispatcher', 'Assigned to Dispatcher'),
    ('paid', 'Paid'),
    ('delivered', 'Delivered'),
    ('canceled', 'Canceled'),
)
# Workflow Stages for a single laundry item
WORKFLOW_STAGES = (
    ('pending_dispatch', 'Pending Dispatch'),
    ('in_transit', 'In Transit'),
    ('at_facility', 'At Facility'),
    ('washing', 'Washing'),
    ('drying', 'Drying'),
    ('ironing', 'Ironing'),
    ('packaging', 'Packaging'),
    ('ready_for_pickup', 'Ready for Pickup/Dispatch'),
    ('completed', 'Completed'),
)



# class CustomUser(AbstractUser):
#     username = None
#     email = models.EmailField('email address', unique=True)
#     phone_number = models.CharField(max_length=15, blank=True, null=True)
#     address = models.CharField(max_length=255, blank=True, null=True)
#     USERNAME_FIELD = 'email'
#     REQUIRED_FIELDS = []
#     objects = CustomUserManager()
#     groups = models.ManyToManyField(
#         'auth.Group',
#         related_name='customuser_set',
#         blank=True,
#         help_text='The groups this user belongs to. A user will get all permissions granted to each of their groups.',
#         verbose_name='groups',
#     )
#     user_permissions = models.ManyToManyField(
#         'auth.Permission',
#         related_name='customuser_permissions_set',
#         blank=True,
#         help_text='Specific permissions for this user.',
#         verbose_name='user permissions',
#     )
#     def __str__(self):
#         return self.email


import logging
import os

logger = logging.getLogger(__name__)

def tenant_directory_path(instance, filename):
    """
    Dynamic path generator for multi-tenant assets.
    Standardized to: MEDIA_ROOT/tenant_<id>/<model_name>/filename
    """
    try:
        model_name = instance.__class__.__name__.lower()
        
        # Determine the tenant ID safely
        if model_name == "tenant":
            tenant_id = instance.id
        else:
            # Using getattr to avoid AttributeError if tenant hasn't been assigned yet
            tenant = getattr(instance, 'tenant', None)
            tenant_id = tenant.id if tenant else "shared"

        # Ensure filename is sanitized or localized
        path = f"tenant_{tenant_id}/{model_name}/{filename}"
        return path

    except Exception as e:
        # Fallback to a 'general' folder so the upload doesn't crash the request
        logger.error(f"Error generating tenant path for {filename}: {str(e)}", exc_info=True)
        return f"general/misc/{filename}"
def tenant_directory_pathv1(instance, filename):
    # file will be uploaded to MEDIA_ROOT/tenant_<id>/<model_name>/filename
    # For Tenant model itself, use instance.id; for other models, use instance.tenant.id
    model_name = instance.__class__.__name__.lower()
    tenant_id = instance.id if model_name == "tenant" else instance.tenant.id
    return f"tenant_{tenant_id}/{model_name}/{filename}"




from django.db.models.signals import post_save
from django.dispatch import receiver

# Add post_save signal for Partner Assignment
@receiver(post_save, sender=CustomUser)
def assign_partner_group(sender, instance, created, raw, **kwargs):
    if raw:
        return
    if created and instance.tenant and instance.is_staff and not instance.is_superuser:
        from django.contrib.auth.models import Group
        group, _ = Group.objects.get_or_create(name='Partner')
        instance.groups.add(group)

class State(models.Model):
    name = models.CharField(max_length=100, unique=True)
    class Meta:
        ordering = ['id']
    def __str__(self):
        return self.name

class Town(models.Model):
    name = models.CharField(max_length=100)
    state = models.ForeignKey(State, on_delete=models.CASCADE, related_name='towns')
    class Meta:
        ordering = ['id']
        unique_together = ('name', 'state')
    def __str__(self):
        return f"{self.name}, {self.state.name}"

class TenantManager(models.Manager):
    def get_queryset(self):
        qs = super().get_queryset()
        
        # If the thread has a tenant_id, filter by it automatically
        tenant_id = getattr(_thread_locals, 'tenant_id', None)
        
        # We skip filtering for superusers or if no tenant is set (e.g. background tasks)
        if tenant_id and not getattr(_thread_locals, 'is_superuser', False):
            return qs.filter(tenant_id=tenant_id)
        
        return qs

class ServiceChargeTier(models.Model):
    name = models.CharField(max_length=100)
    charge = models.IntegerField(help_text="Charge percentage (e.g. 3 for 3%)")

    def __str__(self):
        return f"{self.name} ({self.charge}%)"

class Tenant(models.Model):
    name = models.CharField(max_length=255,default="Dignity", help_text="Tenant name, e.g., Dignity")
    service_charge_tier = models.ForeignKey(ServiceChargeTier, on_delete=models.SET_NULL, null=True, blank=True, help_text="Service charge tier applied to this tenant")
    code = models.CharField(
        max_length=50,
        unique=True,
        default="DMC",
        help_text="Short unique code for the tenant (e.g., MSFT)",
    )
    subdomain = models.CharField(max_length=50, unique=True, default="127.0.0.1", help_text="Subdomain for the tenant (e.g., dignity)")
    email = models.EmailField(null=True, blank=True, help_text="Primary email for the tenant contact")
    vectra_email = models.EmailField(null=True, blank=True, help_text="SMTP email username")
    password = models.CharField(max_length=255, null=True, blank=True, help_text="SMTP email password")
    phone = models.CharField(max_length=20, null=True, blank=True, help_text="Primary phone for the tenant contact")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_tenants',
        help_text="The user (superuser/aggregator) who created this tenant."
    )

    def __str__(self):
        return f"{self.name} ({self.code})"

class TenantModel(models.Model):
    # tenant = models.ForeignKey('org.Tenant', on_delete=models.CASCADE)
    tenant = models.ForeignKey(
       Tenant, on_delete=models.CASCADE, null=True, blank=True
    )

    # Use the custom manager
    objects = TenantManager()
    # Keep the original manager for cases where you NEED to see all data
    all_objects = models.Manager()

    class Meta:
        abstract = True

class TenantAttribute(TenantModel):
    tenant = models.OneToOneField(Tenant, on_delete=models.CASCADE, related_name='attribute')
    brand_name = models.CharField(max_length=210, default="Dignity", help_text="Brand name , e.g., Dignity")
    
    logo = models.ImageField(upload_to=tenant_directory_path, null=True, blank=True, help_text="Primary logo for the tenant (displayed in header)")
    favicon = models.ImageField(upload_to=tenant_directory_path, null=True, blank=True, help_text="Tenant-specific favicon")
    primary_color = models.CharField(max_length=7, default="#4f46e5", help_text="Brand primary color (Hex), e.g., #4f46e5")
    secondary_color = models.CharField(max_length=7, default="#6366f1", help_text="Brand secondary color (Hex), e.g., #6366f1")
    font_family = models.CharField(max_length=255, default="'Inter', sans-serif", help_text="CSS Font family for the tenant")
    custom_css = models.TextField(blank=True, help_text="Custom CSS overrides for this tenant")

    component_restrictions = models.CharField(max_length=50, default="NG", help_text="ISO country code for Places API")
    strict_bounds = models.BooleanField(default=True)
    
    southwest_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    southwest_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    northeast_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    northeast_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    
    location_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    location_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    whatsapp_number = models.CharField(max_length=20, default="+2349068770054", help_text="WhatsApp phone number")
    address = models.CharField(max_length=255, blank=True, null=True, help_text="Tenant physical address")
    operation_hours = models.CharField(max_length=255, blank=True, null=True, help_text="e.g., 8:00 AM - 8:00 PM")
    operation_days = models.JSONField(default=list, blank=True, help_text="List of operation days, e.g., ['Mon', 'Tue']")

    def __str__(self):
        return f"{self.tenant.name} Attributes"
    
    @classmethod
    def get_admin_list_display(cls):
        # Limit to only 3 fields
        return ['brand_name', 'whatsapp_number', 'address']
    # def __str__(self):
    #     return f"{self.name} ({self.code})"



class Cluster(TenantModel):
    name = models.CharField(max_length=100)
    towns = models.ManyToManyField(Town, related_name='clusters')
    
    
    class Meta:
        ordering = ["name"]
        unique_together = ("name", "tenant")
    def __str__(self):
        return f"{self.name} Cluster"

    
    def clean(self):
        super().clean()
        
        # Only perform Many-to-Many validation if the object has been saved
        if self.pk:
            try:
                # Restrict towns to those in clusters AND under the selected state
                for town in self.towns.all():
                    if Cluster.objects.filter(tenant=self.tenant, towns=town).exclude(pk=self.pk).exists():
                        raise ValidationError(
                            {"towns": f"Town '{town.name}' is already assigned to another cluster for this tenant."}
                        )
            except ValidationError:
                # Re-raise validation errors so Django can catch them
                raise
            except Exception as e:
                logger.error(f"Unexpected error during Cluster validation for ID {self.pk}: {e}")
                raise ValidationError("An unexpected error occurred during validation.")
 
                
class DeliveryPricing(TenantModel):
    """Cluster-based pricing."""
    cluster = models.ForeignKey(Cluster, on_delete=models.CASCADE, related_name='delivery_prices', null=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = "Delivery Pricing"
        verbose_name_plural = "Delivery Pricing Tiers"

    def __str__(self):
        return f"{self.cluster.name}: {self.price}"

class PremiumClient(TenantModel):
    name = models.CharField(max_length=100, unique=True)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15, unique=True)
    address = models.CharField(max_length=255, blank=True, null=True)
    def __str__(self):
        return self.name


class ServiceCategory(TenantModel):
    name = models.CharField(max_length=100)
    
    class Meta:
        unique_together = ('name', 'tenant')

    def __str__(self):
        return self.name

class ServiceChoices(TenantModel):
    name = models.CharField(max_length=100)

    class Meta:
        unique_together = ('name', 'tenant')

    def __str__(self):
        return self.name


class Color(TenantModel):
    """Per-tenant color palette for garment identification."""
    name = models.CharField(max_length=100)
    hex_code = models.CharField(max_length=7, default='#000000', help_text='Hex color code, e.g. #FF5733')

    class Meta:
        ordering = ['name']
        unique_together = ('name', 'tenant')

    def __str__(self):
        return f"{self.name} ({self.hex_code})"

    @property
    def color_display(self):
        return self.name
   



    
     
    
    
    
    
    
WORKFLOW_STAGES1 = (
    ('pending_dispatch', 'Pending Dispatch'),
    ('in_transit', 'In Transit'),
    ('at_facility', 'At Facility'),
    ('washing', 'Washing'),
    ('drying', 'Drying'),
    ('ironing', 'Ironing'),
    ('packaging', 'Packaging'),
    ('ready_for_pickup', 'Ready for Pickup/Dispatch'),
    ('completed', 'Completed'),
)


class Package(TenantModel):
    category = models.ForeignKey(ServiceCategory, on_delete=models.CASCADE, related_name='services',help_text="Category of service")
    service_type = models.ForeignKey(ServiceChoices, on_delete=models.SET_NULL, null=True, blank=True, related_name='packages',help_text="Type of service")
    price = models.DecimalField(max_digits=10, decimal_places=2,help_text="Price of service")
    delivery_time_days = models.IntegerField(help_text="Estimated delivery time in days.")
    class Meta:
        unique_together = ('category', 'service_type', 'tenant')
        ordering = ["category", 'service_type']
        
    def __str__(self):
        return f"{self.category.name}-{self.id} - {self.service_type.name if self.service_type else 'Uncategorized'}"

def generate_order_code():
    return get_random_string(8).upper()
  
QR_STATUS_CHOICES = (
    ('unused', 'Unused'),
    ('assigned', 'Assigned'),
    ('invalid', 'Invalid'),
)

class QR(TenantModel):
    code = models.CharField(max_length=100, unique=True)
    status = models.CharField(max_length=20, choices=QR_STATUS_CHOICES, default='unused')
    created_by = models.ForeignKey('CustomUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='qrs')
    date_created = models.DateTimeField(auto_now_add=True)
    # order_item = models.OneToOneField('OrderItem', on_delete=models.CASCADE, related_name='qr_codes', null=True, blank=True)
    def __str__(self):
        return f"{self.code}  in Order #{self.status}"
    
    
class Order(TenantModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    # order_code = models.CharField(max_length=12, unique=False, editable=True, default=get_random_string(8).upper)
    # order_code = models.CharField(max_length=12, unique=True, blank=True, null=True)
    order_code = models.CharField(max_length=12, unique=True,  editable=True, default=generate_order_code)
    # user = models.ForeignKey(CustomUser, on_delete=models.SET_DEFAULT, default="missing_id",related_name='laundry_orders')
    status = models.CharField(max_length=120, choices=ORDER_STATUS, default='pending')
    customer_name = models.CharField(max_length=100, blank=True, null=True)
    customer_email = models.EmailField(blank=True, null=True)
    customer_phone = models.CharField(max_length=15, blank=True, null=True)
    state = models.ForeignKey('State', on_delete=models.SET_NULL, null=True, blank=True, related_name='pickup_orders',help_text="State to pick up from")
    town = models.ForeignKey('Town', on_delete=models.SET_NULL, null=True, blank=True, related_name='pickup_orders',help_text="Town to pick up from")
    address = models.CharField(max_length=255, blank=True, null=True, help_text="House/Street address")
    pickup_latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    pickup_longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    # pickup_date = models.DateField(default=timezone.now)
    pickup_date = models.DateTimeField(default=timezone.now, help_text="Date and time to pick up your Laundry")

    special_instructions = models.TextField(blank=True, null=True)
    total_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    estimated_delivery_date = models.DateField(null=True, blank=True)
    reschedule_date = models.DateTimeField(null=True, blank=True, help_text="Date and time for rescheduling")
    delivered_date = models.DateTimeField(null=True, blank=True, help_text="Actual date/time the order was delivered")
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    has_confirmation_received=models.BooleanField(default=False)
    has_invoice_sent=models.BooleanField(default=False)
    has_payment_received=models.BooleanField(default=False)
    has_comment_from_customer=models.BooleanField(default=False)
    work_initiator = models.ForeignKey(
        CustomUser, on_delete=models.SET_NULL, related_name="initiated_orders", null=True, blank=True, limit_choices_to={'is_staff': True}
    )
    
    # Dispatch & Delivery Fields
    dispatched_by = models.CharField(max_length=255, blank=True, null=True)
    delivered_by = models.CharField(max_length=255, blank=True, null=True)
    received_by_name = models.CharField(max_length=255, blank=True, null=True)
    received_by_phone = models.CharField(max_length=50, blank=True, null=True)
    sentiment_analysis = models.CharField(max_length=50, blank=True, null=True, help_text="Sentiment analysis label/score")
    qr_secure_token = models.CharField(max_length=255, unique=True, null=True, blank=True)
    
    # New Fields for Advanced Order Management
    user = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name="laundry_orders")
    delivery_option = models.CharField(
        max_length=20, 
        choices=[('home_delivery', 'Home Delivery'), ('on_premise', 'On-Premise Pickup')], 
        default='home_delivery'
    )
    shipping_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    
    # Recipient Info (for Home Delivery)
    recipient_name = models.CharField(max_length=100, blank=True, null=True)
    recipient_email = models.EmailField(blank=True, null=True)
    recipient_phone = models.CharField(max_length=15, blank=True, null=True)
    recipient_state = models.ForeignKey('State', on_delete=models.SET_NULL, null=True, blank=True, related_name='delivery_orders')
    recipient_town = models.ForeignKey('Town', on_delete=models.SET_NULL, null=True, blank=True, related_name='delivery_orders')
    recipient_address = models.CharField(max_length=255, null=True, blank=True, help_text="House/Street address")
    recipient_latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    recipient_longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    
    def check_and_update_status(self, user=None):
        """
        Logic to transition order to 'in_progress' if all items have QR codes.
        """
        try:
            items = self.items.all()
            if not items.exists():
                return False

            # Efficiently check if any item is missing a QR code
            # This is faster than a Python loop for large orders
            any_missing = items.filter(
                models.Q(qr_code__isnull=True) | models.Q(qr_code='')
            ).exists()

            if not any_missing and self.status != 'in_progress':
                self.status = 'in_progress'
                self.has_confirmation_received = True

                # Determine the latest updated item to adopt its qr_initiator
                latest_item = items.order_by('-updated_at').first()
                if latest_item and latest_item.qr_initiator:
                    self.work_initiator = latest_item.qr_initiator
                elif user and user.is_staff:
                    self.work_initiator = user
                else:
                    self.work_initiator = CustomUser.objects.filter(tenant=self.tenant, is_staff=True).first()

                self.save(update_fields=['status', 'has_confirmation_received', 'updated_at', 'work_initiator'])
                logger.info(f"Order {self.order_code} transitioned to in_progress. Initiator: {self.work_initiator}")
                
                # --- TRIGGER WORKFLOWS FOR EACH ORDER ITEM ---
                initiator = self.work_initiator
                logger.info(f"Initiating workflow trigger for Order {self.order_code} with initiator {initiator}.")
                if items.exists():
                    order_item_ct = ContentType.objects.get_for_model(items.first())
                    for item in items:
                        workflow = item.package.workflows.first()
                        if workflow:
                            # Prevent duplicate workflow instance creation
                            if not WorkflowInstance.objects.filter(content_type=order_item_ct, object_id=item.id).exists():
                                logger.info(f"Starting workflow '{workflow.name}' for OrderItem {item.id} (Package: {item.package}).")
                                first_stage = workflow.stages.order_by('sequence').first()
                                if first_stage and initiator:
                                    WorkflowInstance.objects.create(
                                        tenant=self.tenant,
                                        workflow=workflow,
                                        content_type=order_item_ct,
                                        object_id=item.id,
                                        current_stage=first_stage,
                                        initiated_by=initiator
                                    )
                                    logger.info(f"Triggered workflow '{workflow.name}' for OrderItem {item.id}")
                                else:
                                    val = "stages" if not first_stage else "initiator"
                                    logger.warning(f"Could not start workflow '{workflow.name}': Missing {val}.")
                        else:
                            logger.info(f"No workflow attached to Package for OrderItem {item.id}")

                return True
        except Exception as e:
                logger.error(f"Error updating status for Order {self.order_code}: {e}")
                return False
    def clean(self):
        """
        Dynamically calculate shipping price based on delivery option and recipient town.
        """
        super().clean()
        if self.delivery_option == 'on_premise':
            self.shipping_price = Decimal('0.00')
        elif self.delivery_option == 'home_delivery':
            # Use recipient town if available, fallback to customer town
            target_town = self.recipient_town or self.town
            if target_town:
                # Find a Pricing record via a Cluster that includes this town
                pricing = DeliveryPricing.objects.filter(
                    cluster__towns=target_town
                ).first()
                if pricing:
                    self.shipping_price = pricing.price
                else:
                    # Fallback or default if no pricing is found
                    self.shipping_price = Decimal('0.00')
            else:
                self.shipping_price = Decimal('0.00')

    def save(self, *args, **kwargs):
        # Ensure shipping is calculated before save
        self.clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Order {self.order_code} for {self.customer_email}"


class OrderItem(TenantModel):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    package = models.ForeignKey(Package, on_delete=models.CASCADE, related_name='order_items')
    name = models.CharField(max_length=100)
    color = models.ForeignKey(
        'Color', on_delete=models.SET_NULL, null=True, blank=True, related_name='order_items'
    )
    color_custom = models.CharField(max_length=100, blank=True, null=True, help_text="Custom color name when 'Other' is selected")
    quantity = models.PositiveIntegerField(default=1, help_text="Number of this item")
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    delivery_time_days = models.IntegerField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=WORKFLOW_STAGES, default='pending_dispatch')
    qr_code = models.CharField(max_length=100, unique=True, blank=True, null=True)

    qr_initiator = models.ForeignKey(
        CustomUser, on_delete=models.SET_NULL, related_name="qr_assigned_items", null=True, blank=True, limit_choices_to={'is_staff': True}
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def color_display(self):
        """Returns the display name for the item's color."""
        if self.color_custom:
            return self.color_custom
        if self.color:
            return self.color.name
        return '—'

    @property
    def effective_price(self):
        """Price × quantity."""
        if self.price and self.quantity:
            return self.price * self.quantity
        return self.price or Decimal('0.00')
    def save(self, *args, **kwargs):
        try:
            # Atomic transaction to ensure data integrity during the double save
            with transaction.atomic():
                is_new_qr = False
                
                if self.pk:
                    old_instance = OrderItem.objects.filter(pk=self.pk).first()
                    if old_instance and not old_instance.qr_code and self.qr_code:
                        is_new_qr = True
                elif self.qr_code:
                    is_new_qr = True

                super().save(*args, **kwargs)

                # If a QR code was just added, trigger the check on the parent Order
                if is_new_qr:
                    self.order.check_and_update_status()

        except Exception as e:
            logger.error(f"Failed to save OrderItem or update Order status: {str(e)}", exc_info=True)
            raise e
    
    def __str__(self):
        return f"{self.name}  in Order #{self.order.id}"

class WorkflowHistory(TenantModel):
    item = models.ForeignKey(OrderItem, on_delete=models.CASCADE, related_name='workflow_history')
    from_stage = models.CharField(max_length=50, blank=True, null=True)
    to_stage = models.CharField(max_length=50)
    actor = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='actions_performed', limit_choices_to={'is_staff': True})
    previous_actor = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='previous_actions', limit_choices_to={'is_staff': True})
    timestamp = models.DateTimeField(auto_now_add=True)
    action = models.CharField(max_length=50, help_text="Accept, Reject, Escalate, etc.")

    def __str__(self):
        return f"{self.item.name} moved to {self.to_stage} by {self.actor}"

ACTOR = (
    ('customer', 'Csutomer'),
     ('staff', 'Staff'),

)

class Comment(TenantModel):
    order = models.ForeignKey(Order, 
        on_delete=models.SET_NULL, 
        related_name='comments', 
        null=True, 
        blank=True)
    actor=models.CharField(max_length=20, choices=ACTOR, default='customer')
    # user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='comments', null=True, blank=True)
    body = models.TextField()
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return f"Comment on Order #{self.order.id}"



class Payment(TenantModel):
    """Tracks Paystack transactions."""
    # order = models.ForeignKey(Order, on_delete=models.SET_NULL)
    order = models.ForeignKey(Order, on_delete=models.SET_NULL, null=True)
    amount = models.IntegerField() # In kobo
    reference = models.CharField(max_length=100, unique=True)
    verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Payment for {self.order.user.name} - {self.reference}"
    
class Workflow(TenantModel):
    """Defines a process (e.g., 'Annual Leave Process')"""
    service=models.ForeignKey(Package, on_delete=models.CASCADE, related_name='workflows', null=True, blank=True)
    name = models.CharField(max_length=255, help_text="Descriptive name of the workflow, e.g., 'Annual Leave Process'")
    code = models.SlugField(
        help_text="Defines code of the workflow eg 'leave-approval'"
    )  # e.g., 'leave-approval'
 

    def __str__(self):
        return (
            f"{self.name} - code {self.code}"
        )

    class Meta:
        # ordering = ["last_name", "first_name"]
        verbose_name = "Workflow Record"
        verbose_name_plural = "Workflow Records"
        # indexes = [
        #     models.Index(fields=["first_name", "last_name", "tenant"]),
        #     models.Index(fields=["employee_email", "tenant"]),
        # ]
class WorkflowStage(TenantModel):
    """
    Represents a step in the workflow with time-based escalation logic.
    """

    workflow = models.ForeignKey(
        Workflow, on_delete=models.CASCADE, related_name="stages"
    )
    # Changed from CharField to ForeignKey as requested
    responsible_officer = models.ForeignKey(
        CustomUser, 
        on_delete=models.CASCADE, 
        related_name="approver_stages",
        help_text="The employee responsible for handling this stage.",
        limit_choices_to={'is_staff': True}
    )
    # name = models.CharField(max_length=255, choices=WORKFLOW_STAGES, help_text="Descriptive name of the stage, e.g., 'Manager Approval'")
    service_action = models.ForeignKey(
    ServiceChoices,
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
    help_text="Descriptive name of the stage, e.g., 'In Washing'"
)
    sequence = models.PositiveIntegerField(
        help_text="Order of execution (e.g., 1, 2, 3)"
    )
    turnaround_time = models.PositiveIntegerField(
        default=24, help_text="Maximum hours allowed for action before escalation."
    )
    is_final_stage = models.BooleanField(default=False)

    # Required for the Dashboard weight logic we built earlier

    completed_status = models.BooleanField(default=False)

    class Meta:
        ordering = ["sequence"]
        unique_together = ("workflow", "sequence", "tenant")

    
    def clean(self):
        super().clean()
        if self.sequence < 1:
            raise ValidationError("Sequence must start from 1.")
        
        # FIX: Only run the database filter if the parent workflow already exists
        if self.workflow and self.workflow.pk:
            existing_stages = WorkflowStage.objects.filter(
                workflow=self.workflow, 
                tenant=self.tenant
            ).exclude(pk=self.pk).values_list('sequence', flat=True)

            if existing_stages:
                max_seq = max(existing_stages)
                if self.sequence > max_seq + 1:
                    raise ValidationError(
                        f"Sequence is not consecutive. The next sequence should be {max_seq + 1}."
                    )
        else:
            # Logic for brand new Workflow records (Optional)
            # You can't easily check 'existing_stages' here because they aren't saved yet.
            # Usually, it's safe to let the first save happen, then validate on updates.
            pass
    def cleanv1(self):
        super().clean()
        if self.sequence < 1:
            raise ValidationError("Sequence must start from 1.")
        
        # Check for gaps in sequence within the same workflow
        existing_stages = WorkflowStage.objects.filter(
            workflow=self.workflow, 
            tenant=self.tenant
        ).exclude(pk=self.pk).values_list('sequence', flat=True)

        if existing_stages:
            max_seq = max(existing_stages)
            if self.sequence > max_seq + 1:
                raise ValidationError(f"Sequence is not consecutive. The next sequence should be {max_seq + 1}.")
        
        
        # earlier_final_stage = WorkflowStage.objects.filter(
        #     workflow=self.workflow,
        #     sequence__lt=self.sequence,
        #     is_final_stage=True,
        #     tenant=self.tenant
        # ).exists()

        # if earlier_final_stage:
        #     raise ValidationError(
        #         f"Cannot create stage {self.sequence}. A previous stage is already marked as the final stage."
        #     )
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
        
    
    def __str__(self):
        return (
            f"{self.workflow.name} - Stage {self.sequence}: "
        )

STATUS_CHOICES =[
        ("pending", "Pending"), 
        ("rejected_for_amendment", "Rejected for Amendment"), 
        ("closed", "Approved"), 
        ("rejected", "Rejected")]
class WorkflowInstance(TenantModel):
    """A live instance of a workflow (e.g., John Doe's Leave Request #402)"""

    workflow = models.ForeignKey(Workflow, on_delete=models.CASCADE, help_text="")
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()  # ID of the LeaveRequest or Expense
    target = GenericForeignKey("content_type", "object_id")
    current_stage = models.ForeignKey(WorkflowStage, on_delete=models.PROTECT)
    initiated_by = models.ForeignKey(
        CustomUser, on_delete=models.CASCADE, related_name="initiated_workflows"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    closure_ref = models.CharField(
        max_length=100, unique=True, blank=True, null=True, editable=False
    )
 

    def save(self, *args, **kwargs):
        # Apply the unique reference logic from your project
        if not self.closure_ref and self.completed_at:
            date_str = timezone.now().strftime("%Y%m%d")
            rand_suffix = str(random.randint(1000, 9999))
            self.closure_ref = f"{self.workflow.code.upper()}/{date_str}/{rand_suffix}"
            # self.closure_ref = f"/{date_str}/{rand_suffix}"
        super().save(*args, **kwargs)

    def track_history(self, actor, description, is_approved=None):
        """Narrative history log inspired by your previous project."""
        return HistoricalRecord.objects.create(
            tenant=self.tenant,
            instance=self,  # Linked to this workflow
            actor=actor,
            action_description=description,
            is_closed=is_approved,
        )
    # Inside class WorkflowInstance(TenantModel):

    # Inside class WorkflowInstance

  
    def move_to_next_stage(self):
        try:
            next_stage = WorkflowStage.objects.filter(
                workflow=self.workflow,
                sequence__gt=self.current_stage.sequence
            ).order_by('sequence').first()

            if not next_stage:
                return self.complete(actor=None)

            next_approvers = self.get_approver_for_stage(next_stage)
            
            # If the initiator is the approver, skip and notify
            if self.initiated_by in next_approvers:
                self.send_auto_approval_email(next_stage) # NEW
                self.track_history(None, f"System: Auto-approved stage {next_stage.sequence} (Requester is Approver).")
                
                self.current_stage = next_stage
                self.save()
                return self.move_to_next_stage() 

            self.current_stage = next_stage
            self.save()
            
        except Exception as e:
            logger.error(f"Error in move_to_next_stage: {e}", exc_info=True)

    def send_auto_approval_email(self, stage):
        """Sends a notification to the user that their request skipped a level."""
        subject = f"Auto-Approved: {self.workflow.name} - Stage {stage.sequence}"
        message = f"Your request {self.approval_ref} has been auto-approved at the '{stage.approver_type.name}' level because you are the designated approver."
        # send_mail(subject, message, 'hr@company.com', [self.initiated_by.employee_email])
    def get_approver_for_stage(self, stage, level_offset=0):
        """
        Logic 2b: Stage 3 -> Manager, Stage 5 -> Manager's Manager.
        """
        # 1. Direct Role Check
        if stage.approver_type and stage.approver_type.job_role and level_offset == 0:
            holders = Employee.objects.filter(grade__roles=stage.approver_type.job_role, tenant=self.tenant)
            if holders.exists(): return holders

        # 2. Sequential Hierarchy (Stage 1=Mgr, Stage 2=Grand-Mgr, etc.)
        target = self.initiated_by.line_manager
        # We climb up based on (sequence + offset)
        depth = stage.sequence + level_offset
        
        for _ in range(1, depth):
            if target and target.line_manager:
                target = target.line_manager
            else:
                break # CEO level reached
                
        return Employee.objects.filter(id=target.id) if target else Employee.objects.filter(is_hr_admin=True)
    
    
    @transaction.atomic
    def escalate_to_next_manager(self):
        """
        System-forced move up the chain due to turnaround_time breach.
        """
        try:
            # We look for the manager 1 level above the current sequence
            higher_approvers = self.get_approver_for_stage(self.current_stage, level_offset=1)
            
            approver_names = ", ".join([e.full_name for e in higher_approvers])
            
            # Log the escalation in history
            self.track_history(
                actor=None, 
                description=f"AUTO-ESCALATED: Responsibility shifted to {approver_names} due to SLA breach."
            )
            
            # If you have a 'current_assignee' field on the instance, update it here:
            # self.current_assignee = higher_approvers.first() 
            # self.save()

            log_with_context(logging.WARNING, f"Instance {self.approval_ref} escalated to {approver_names}", None)
            
        except Exception as e:
            logger.error(f"Escalation failed for Workflow {self.id}: {e}", exc_info=True)

    @transaction.atomic
    def complete(self, actor):
        """
        Generic completion logic that works for ANY model.
        """
        self.status = "APPROVED"
        self.completed_at = timezone.now()
        self.save()

        # Check if the target model has a custom finalization method
        # This makes it robust for Leave, Payroll, etc.

        # This is where we use the state name you requested
        if hasattr(self.target, "status"):
            self.target.status = "leave_application"
            
        if hasattr(self.target, "finalize_workflow"):
            try:
                self.target.finalize_workflow(actor)
                log_with_context(logging.INFO, f"Workflow {self.approval_ref} finalized by target logic.", actor.user)
            except Exception as e:
                logger.error(f"Finalization failed for {self.target}: {e}", exc_info=True)
                raise  # Rollback transaction if business logic fails
        
        self.track_history(actor, "Workflow completed successfully.", is_approved=True)
        logger.info(f"WorkflowInstance {self.id} completed by {actor.full_name}")

    @property
    def get_progress_data(self):
        stages = self.workflow.stages.all()
        history = self.actions.all()

        nodes = []
        for stage in stages:
            status = "pending"
            actor_name = stage.approver_type.name

            # Check if this stage was already completed
            action = history.filter(step=stage).first()
            if action:
                status = "completed" if action.action == "APP" else "rejected"
                actor_name = action.actor.full_name

            nodes.append(
                {
                    "name": stage.approver_type.name,
                    "status": status,
                    "actor": actor_name,
                    "is_current": (self.current_stage == stage),
                }
            )
        return nodes



    def __str__(self):
        return f"{self.workflow.name} for {self.target}"

    def get_approver_for_stagev1(self, stage, level_offset=0):
        """
        Calculates approver based on Stage Sequence + Offset.
        level_offset=0: Current intended approver.
        level_offset=1: The current approver's manager (Escalation).
        """
        # 1. If a specific Job Role is defined, try that first
        if stage.approver_type and stage.approver_type.job_role and level_offset == 0:
            holders = Employee.objects.filter(
                grade__roles=stage.approver_type.job_role,
                tenant=self.tenant,
                is_active=True
            )
            if holders.exists():
                return holders

        # 2. Hierarchy Logic: Start with the initiator's manager
        # Base depth is the stage sequence + any escalation offset
        depth = stage.sequence + level_offset
        
        target_approver = self.initiated_by.line_manager
        last_valid = target_approver

        for _ in range(1, depth):
            if target_approver and target_approver.line_manager:
                target_approver = target_approver.line_manager
                last_valid = target_approver
            else:
                # We hit the top of the Org Chart (e.g., CEO)
                target_approver = last_valid
                break

        if target_approver:
            return Employee.objects.filter(id=target_approver.id)

        # 3. Ultimate Fallback: HR Admin
        return Employee.objects.filter(is_hr_admin=True, tenant=self.tenant)
    def move_to_next_stagev1(self):
        """
        Finds the next stage, skipping if the initiator is the approver.
        """
        try:
            log_with_context(logging.INFO, f"Skipping Stage {next_stage.user.full_name}: Requester is approver.", None)
            next_stage = WorkflowStage.objects.filter(
                workflow=self.workflow,
                sequence__gt=self.current_stage.sequence
            ).order_by('sequence').first()
            log_with_context(logging.INFO, f"Skipping Stage {next_stage.sequence}: Requester is approver.", None)
            if not next_stage:
                return self.complete(actor=None) # Final Stage reached

            # Logic 2a: Check if Requester is the Approver for the next stage
            next_approvers = self.get_approver_for_stage(next_stage)
            if self.initiated_by in next_approvers:
                log_with_context(logging.INFO, f"Skipping Stage {next_stage.sequence}: Requester is approver.", None)
                self.current_stage = next_stage
                self.save()
                return self.move_to_next_stage() # Recursively check the next one

            self.current_stage = next_stage
            self.save()
            
        except Exception as e:
            logger.error(f"Error moving to next stage: {e}", exc_info=True)
    # Inside WorkflowInstance



class HistoricalRecord(TenantModel):
    instance = models.ForeignKey(
        WorkflowInstance, on_delete=models.CASCADE, related_name="history"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    actor = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True)
    action_description = models.TextField()
    is_closed = models.BooleanField(
        null=True,
        blank=True,
        help_text="True if action was an closed, False if rejection, None otherwise",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.instance.workflow.name} - {self.action_description[:30]}"


class Commission_Structure(models.Model):
    aggregator = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, limit_choices_to={'groups__name': 'Aggregator'})
    aggregator_commission = models.IntegerField(help_text="Percentage of Dignity's charge")
    dignity_commission = models.IntegerField(help_text="Percentage of Dignity's charge")
    dsa_commission = models.IntegerField(editable=False, help_text="Auto-calculated")

    def save(self, *args, **kwargs):
        self.dsa_commission = 100 - (self.aggregator_commission + self.dignity_commission)
        if self.dsa_commission < 0:
            raise ValidationError("Total commission exceeds 100%")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Structure for {self.aggregator}"

class Commission(TenantModel):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="commission_record")
    total_order_value = models.DecimalField(max_digits=10, decimal_places=2)
    service_charge_percentage = models.IntegerField()
    dignity_portion = models.DecimalField(max_digits=10, decimal_places=2)
    tenant_share = models.DecimalField(max_digits=10, decimal_places=2)
    
    dsa = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="dsa_commissions")
    aggregator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="aggregator_commissions")
    
    aggregator_commission_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    dsa_commission_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    net_dignity_commission = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Commission for Order {self.order.order_code}"

@receiver(post_save, sender=Order)
def create_commission_on_paid(sender, instance, created, **kwargs):
    if instance.status == 'paid' and not hasattr(instance, 'commission_record'):
        tenant = instance.tenant
        if not tenant:
            return
            
        tier = getattr(tenant, 'service_charge_tier', None)
        charge_pct = tier.charge if tier else 0
        total_val = instance.total_price or Decimal('0.00')
        
        dignity_portion = (Decimal(charge_pct) / Decimal('100.0')) * total_val
        tenant_share = total_val - dignity_portion
        
        dsa = tenant.created_by
        aggregator = dsa.line_manager if (dsa and hasattr(dsa, 'line_manager')) else None
        
        agg_amt = Decimal('0.00')
        dsa_amt = Decimal('0.00')
        net_dig = dignity_portion
        
        if aggregator:
            structure = Commission_Structure.objects.filter(aggregator=aggregator).first()
            if structure:
                agg_amt = (Decimal(structure.aggregator_commission) / Decimal('100.0')) * dignity_portion
                dsa_amt = (Decimal(structure.dsa_commission) / Decimal('100.0')) * dignity_portion
                net_dig = (Decimal(structure.dignity_commission) / Decimal('100.0')) * dignity_portion
        
        Commission.objects.create(
            tenant=tenant,
            order=instance,
            total_order_value=total_val,
            service_charge_percentage=charge_pct,
            dignity_portion=dignity_portion,
            tenant_share=tenant_share,
            dsa=dsa,
            aggregator=aggregator,
            aggregator_commission_amount=agg_amt,
            dsa_commission_amount=dsa_amt,
            net_dignity_commission=net_dig
        )

class InjectionStation(models.Model):
    name = models.CharField(max_length=150, unique=True, db_index=True)
    town = models.ForeignKey(
        Town,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='injection_stations',
    )
    created_date = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ['name']
        indexes = [
            models.Index(fields=['name'], name='idx_inj_station_name'),
        ]

    def __str__(self):
        if self.town:
            return f"{self.name} ({self.town.name})"
        return self.name


class Feeder(models.Model):
    BAND_CHOICES = [
        ('A', 'Band A'),
        ('B', 'Band B'),
        ('C', 'Band C'),
        ('D', 'Band D'),
        ('E', 'Band E'),
        ('F', 'Band F'),
    ]
    PUBLICATION_CHOICES = [
        ('publish', 'Publish'),
        ('unpublish', 'Unpublish'),
    ]
    name = models.CharField(max_length=255, unique=True)
    primary_recipient = models.TextField(
        blank=True, null=True,
        help_text="Comma-separated WhatsApp numbers and/or group IDs (legacy / fallback)"
    )
    # Dedicated WhatsApp recipients for power alerts
    whatsapp_primary = models.CharField(
        max_length=255, blank=True, null=True,
        default="2348021299221, 2349068770054",
        help_text="Comma-separated primary WhatsApp numbers (e.g. 2348021299221, 2349068770054)"
    )
    whatsapp_group = models.CharField(
        max_length=255, blank=True, null=True,
        default="120363410539285836@g.us, 120363429032532411@g.us, 120363429460546485@g.us",
        help_text="Comma-separated WhatsApp group IDs (e.g. 120363410539285836@g.us, 120363429032532411@g.us)"
    )
    # Renamed from contact_phone to registered_phone
    registered_phone = models.CharField(max_length=50, blank=True, null=True)
    msisdn = models.CharField(max_length=50, blank=True, null=True)
    # Custodian information and SIM serial
    custodian_name = models.CharField(max_length=255, blank=True, null=True)
    custodian_phone = models.CharField(max_length=50, blank=True, null=True)
    sim_serial = models.CharField(max_length=100, blank=True, null=True)
    band = models.CharField(max_length=1, choices=BAND_CHOICES, default='A')
    publication_status = models.CharField(
        max_length=20,
        choices=PUBLICATION_CHOICES,
        default='unpublish',
        db_index=True,
        help_text="Controls public visibility across dashboards and reporting forms"
    )
    station = models.ForeignKey(
        InjectionStation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='feeders',
        db_index=True,
    )
    primary_tid = models.OneToOneField(
        'Terminal',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='primary_for_feeder',
    )
    created_date = models.DateTimeField(default=timezone.now, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def is_published(self):
        return self.publication_status == 'publish'

    @property
    def publication(self):
        return self.publication_status

    @publication.setter
    def publication(self, value):
        self.publication_status = value

    @property
    def transformer_name(self):
        t = self.transformers.first()
        return t.name if t else None

    @property
    def transformer_code(self):
        t = self.transformers.first()
        return t.transformer_code if t else None

    @property
    def code(self):
        """Concise alphanumeric code (3-6 chars) for tracking IDs and references."""
        import re
        clean = re.sub(r'[^A-Za-z0-9\s]', ' ', self.name).strip()
        words = clean.split()
        if len(words) >= 3:
            return ''.join(w[0] for w in words).upper()[:6]
        elif len(words) == 2:
            w1 = words[0][:2] if len(words[0]) >= 2 else words[0]
            w2 = words[1][:2] if len(words[1]) >= 2 else words[1]
            return (w1 + w2).upper()
        elif len(words) == 1:
            return words[0][:4].upper()
        return f"FDR{self.id}"

    @property
    def contact_phone(self):
        return self.registered_phone

    @contact_phone.setter
    def contact_phone(self, value):
        self.registered_phone = value

    def clean(self):
        super().clean()
        import re
        if self.whatsapp_primary:
            primaries = []
            for part in re.split(r'[,\n;\r]+', str(self.whatsapp_primary)):
                p = part.strip()
                if not p:
                    continue
                p_clean = re.sub(r'[\+\s\-\(\)]', '', p)
                if p_clean.startswith('0') and len(p_clean) == 11 and p_clean.isdigit():
                    p_clean = '234' + p_clean[1:]
                if p_clean and p_clean not in primaries:
                    primaries.append(p_clean)
            self.whatsapp_primary = ', '.join(primaries)

        if self.whatsapp_group:
            groups = []
            for part in re.split(r'[,\n;\r]+', str(self.whatsapp_group)):
                g = part.strip()
                if g and g not in groups:
                    groups.append(g)
            self.whatsapp_group = ', '.join(groups)

        if self.primary_tid_id is not None:
            if self.primary_tid.feeder_id != self.id:
                raise ValidationError({
                    'primary_tid': 'Primary terminal must belong to this feeder.'
                })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def get_whatsapp_recipients(self):
        """
        Return a deduplicated list of WhatsApp recipient IDs.
        Priority: whatsapp_primary + whatsapp_group fields.
        Falls back to primary_recipient (legacy) if dedicated fields are empty.
        """
        import re
        recipients = []
        if self.whatsapp_primary:
            for part in re.split(r'[,\n;\r]+', str(self.whatsapp_primary)):
                p = part.strip()
                if not p:
                    continue
                p_clean = re.sub(r'[\+\s\-\(\)]', '', p)
                if p_clean.startswith('0') and len(p_clean) == 11 and p_clean.isdigit():
                    p_clean = '234' + p_clean[1:]
                if p_clean:
                    formatted = f"{p_clean}@s.whatsapp.net" if "@" not in p_clean else p_clean
                    if formatted not in recipients:
                        recipients.append(formatted)

        if self.whatsapp_group:
            for part in re.split(r'[,\n;\r]+', str(self.whatsapp_group)):
                g = part.strip()
                if g and g not in recipients:
                    recipients.append(g)

        # Legacy fallback
        if not recipients and self.primary_recipient:
            for part in re.split(r'[,\n;\r]+', str(self.primary_recipient)):
                part = part.strip().replace("(", "").replace(")", "")
                if not part:
                    continue
                if "@" in part:
                    if part not in recipients:
                        recipients.append(part)
                else:
                    clean = re.sub(r'[\+\s\-\(\)]', '', part)
                    if clean.startswith('0') and len(clean) == 11 and clean.isdigit():
                        clean = '234' + clean[1:]
                    if clean:
                        formatted = f"{clean}@s.whatsapp.net"
                        if formatted not in recipients:
                            recipients.append(formatted)
        return recipients

    def __str__(self):
        return self.name

class PowerStatus(models.Model):
    event_id = models.UUIDField(default=uuid.uuid4, unique=True, null=True, editable=False, db_index=True)
    whatsapp_status = models.CharField(
        max_length=20,
        choices=[('delivered', 'Delivered'), ('undelivered', 'Undelivered')],
        default='undelivered',
        db_index=True
    )
    feeder = models.ForeignKey(Feeder, on_delete=models.CASCADE, related_name='updates')
    status = models.CharField(max_length=50)  # e.g. "ON", "OFF" (combined / legacy)
    timestamp = models.BigIntegerField()       # device timestamp / uptime
    peak_a0 = models.IntegerField(default=0)
    server_time = models.DateTimeField(default=timezone.now)
    sim_serial = models.CharField(max_length=100, blank=True, null=True)
    msisdn = models.CharField(max_length=50, blank=True, null=True)

    # ── Device / DT identifier ───────────────────────────────
    dt = models.CharField(
        max_length=100, blank=True, null=True,
        help_text="Device type identifier, e.g. PEARL"
    )

    # ── Three-phase readings (populated for PEARL DT and future 3-phase nodes) ──
    volt_r = models.FloatField(default=0.0, help_text="Red phase RMS voltage (V)")
    stat_r = models.CharField(
        max_length=10, blank=True, null=True,
        help_text="Red phase status: ON or OFF"
    )
    volt_y = models.FloatField(default=0.0, help_text="Yellow phase RMS voltage (V)")
    stat_y = models.CharField(
        max_length=10, blank=True, null=True,
        help_text="Yellow phase status: ON or OFF"
    )
    volt_b = models.FloatField(default=0.0, help_text="Blue phase RMS voltage (V)")
    stat_b = models.CharField(
        max_length=10, blank=True, null=True,
        help_text="Blue phase status: ON or OFF"
    )

    @property
    def contact_phone(self):
        return self.sim_serial

    @contact_phone.setter
    def contact_phone(self, value):
        self.sim_serial = value

    @property
    def is_three_phase(self):
        """True if this record carries three-phase data."""
        return bool(self.dt and self.stat_r is not None)

    def __str__(self):
        if self.is_three_phase:
            return (
                f"{self.feeder.name} [{self.dt}] "
                f"R:{self.stat_r}/{self.volt_r:.1f}V "
                f"Y:{self.stat_y}/{self.volt_y:.1f}V "
                f"B:{self.stat_b}/{self.volt_b:.1f}V "
                f"@ {self.server_time}"
            )
        return f"{self.feeder.name} - {self.status} at {self.server_time}"


# Alias for backward compatibility with status logging views
PowerStatusLog = PowerStatus


class Terminal(models.Model):
    TELCO_CHOICES = [
        ('MTN', 'MTN'),
        ('Airtel', 'Airtel'),
        ('Glo', 'Glo'),
        ('9mobile', '9mobile'),
    ]

    tid = models.CharField(
        max_length=32,
        unique=True,
        db_index=True,
        blank=True,
        help_text="Unique terminal identifier (auto-generated if left blank)",
    )
    name = models.CharField(max_length=150)
    town = models.ForeignKey(
        Town,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='terminals',
    )
    feeder = models.ForeignKey(
        Feeder,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='terminals',
        db_index=True,
    )
    auth_code = models.CharField(
        max_length=64,
        blank=True,
        help_text="Terminal authentication credential (auto-generated if left blank)",
    )
    created_date = models.DateTimeField(default=timezone.now, db_index=True)
    telco = models.CharField(max_length=20, choices=TELCO_CHOICES, default='MTN', db_index=True)
    msisdn = models.CharField(max_length=30, blank=True, db_index=True)
    address = models.TextField(blank=True)
    gps = models.CharField(max_length=100, blank=True)
    data_expiry = models.DateField(null=True, blank=True, db_index=True)
    custodian_address = models.TextField(blank=True)
    custodian_name = models.CharField(max_length=150, blank=True)
    custodian_email = models.EmailField(blank=True)

    # Operational & monitoring metadata
    is_active = models.BooleanField(default=True, db_index=True)
    last_seen = models.DateTimeField(null=True, blank=True, db_index=True)
    firmware_version = models.CharField(max_length=50, default='arduino v1')
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['tid']
        indexes = [
            models.Index(fields=['tid'], name='idx_terminal_tid'),
            models.Index(fields=['feeder', 'is_active'], name='idx_terminal_feeder_active'),
            models.Index(fields=['last_seen'], name='idx_terminal_last_seen'),
        ]

    @staticmethod
    def generate_unique_tid():
        existing = set(Terminal.objects.values_list('tid', flat=True))
        numeric_ids = [int(t) for t in existing if str(t).isdigit()]
        next_num = (max(numeric_ids) + 1) if numeric_ids else 1
        candidate = f"{next_num:04d}"
        while candidate in existing:
            next_num += 1
            candidate = f"{next_num:04d}"
        return candidate

    @staticmethod
    def generate_auth_code(length=16):
        import secrets
        alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghjkmnpqrstuvwxyz23456789"
        return "".join(secrets.choice(alphabet) for _ in range(length))

    def rotate_auth_code(self, save=True):
        self.auth_code = self.generate_auth_code()
        if save:
            self.save(update_fields=['auth_code', 'updated_at'])
        return self.auth_code

    @property
    def is_primary(self):
        return bool(self.feeder_id and getattr(self.feeder, 'primary_tid_id', None) == self.id)

    @property
    def priority_label(self):
        return 'PRIMARY' if self.is_primary else 'SECONDARY'

    def connectivity_status(self, offline_threshold_minutes=45):
        latest_ts = self.last_seen
        if latest_ts is None:
            latest_hb = self.heartbeats.order_by('-received_at').values_list('received_at', flat=True).first()
            latest_ts = latest_hb
        if latest_ts is None:
            return 'Never reported'
        age = timezone.now() - latest_ts
        if age.total_seconds() <= offline_threshold_minutes * 60:
            return 'Online'
        return 'Offline'

    def clean(self):
        super().clean()
        if self.pk:
            # Prevent unlinking a terminal that is currently designated as its feeder's primary_tid
            primary_feeder = getattr(self, 'primary_for_feeder', None)
            if primary_feeder and self.feeder_id != primary_feeder.id:
                raise ValidationError({
                    'feeder': f"Cannot reassign or unlink {self.tid} while it is the primary terminal for {primary_feeder.name}."
                })

    def save(self, *args, **kwargs):
        if not self.tid:
            self.tid = self.generate_unique_tid()
        if not self.auth_code:
            self.auth_code = self.generate_auth_code()
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        feeder_label = self.feeder.name if self.feeder else 'Unassigned'
        return f"{self.tid} - {self.name} ({feeder_label})"


class TerminalHeartbeat(models.Model):
    terminal = models.ForeignKey(
        Terminal,
        on_delete=models.CASCADE,
        related_name='heartbeats',
        db_index=True,
    )
    feeder = models.ForeignKey(
        Feeder,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='heartbeats',
    )
    feeder_name = models.CharField(max_length=255)
    power_status = models.CharField(max_length=20)
    received_at = models.DateTimeField(default=timezone.now, db_index=True)
    device_timestamp = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-received_at']
        indexes = [
            models.Index(fields=['terminal', '-received_at'], name='idx_hb_terminal_received'),
            models.Index(fields=['received_at'], name='idx_hb_received_at'),
        ]

    def __str__(self):
        return f"{self.terminal.tid} ({self.feeder_name}) - {self.power_status} @ {self.received_at}"


class TerminalTelemetry(models.Model):
    PRIORITY_CHOICES = [
        ('PRIMARY', 'Primary'),
        ('SECONDARY', 'Secondary'),
    ]

    terminal = models.ForeignKey(
        Terminal,
        on_delete=models.CASCADE,
        related_name='telemetry_records',
        db_index=True,
    )
    feeder = models.ForeignKey(
        Feeder,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='telemetry_records',
        db_index=True,
    )
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='SECONDARY', db_index=True)
    timestamp = models.BigIntegerField(db_index=True)
    status = models.CharField(max_length=20)
    peak_a0 = models.IntegerField(default=0)
    received_at = models.DateTimeField(default=timezone.now, db_index=True)
    device_timestamp = models.DateTimeField(null=True, blank=True)
    message_id = models.CharField(max_length=64, unique=True, null=True, blank=True, db_index=True)

    class Meta:
        ordering = ['-received_at']
        indexes = [
            models.Index(fields=['terminal', '-received_at'], name='idx_tel_terminal_received'),
            models.Index(fields=['feeder', '-received_at'], name='idx_tel_feeder_received'),
        ]

    def __str__(self):
        return f"{self.terminal.tid} [{self.priority}] {self.status} @ {self.received_at}"

class Transformer(models.Model):
    PUBLICATION_CHOICES = [
        ('publish', 'Publish'),
        ('unpublish', 'Unpublish'),
    ]
    feeder = models.ForeignKey(Feeder, related_name='transformers', on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    transformer_code = models.CharField(max_length=100, help_text="e.g., DT01")
    admin_main = models.EmailField(blank=True, null=True)
    admin_secondary = models.EmailField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    publication_status = models.CharField(
        max_length=20,
        choices=PUBLICATION_CHOICES,
        default='publish',
        db_index=True,
        help_text="Controls public visibility across dashboards and reporting forms"
    )

    @property
    def is_published(self):
        return self.publication_status == 'publish'

    @property
    def publication(self):
        return self.publication_status

    @publication.setter
    def publication(self, value):
        self.publication_status = value

    class Meta:
        unique_together = ('feeder', 'transformer_code')

    def __str__(self):
        return f"{self.transformer_code} - {self.name} ({self.feeder.name})"


class IncidentSequence(models.Model):
    date = models.DateField(unique=True)
    last_sequence = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"Sequence for {self.date}: {self.last_sequence}"

class Incident(models.Model):
    INCIDENT_TYPES = [
        ('LOSS_OF_PHASE', 'Loss of Phase'),
        ('LOW_VOLTAGE', 'Low Voltage'),
        ('VANDALISM', 'Vandalism'),
        ('FAULTY_TRANSFORMER', 'Faulty Transformer'),
        ('CABLE_CUT', 'Cable Cut'),
        ('LOAD_SHEDDING', 'Load Shedding'),
        ('OTHERS', 'Others'),
    ]

    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('IN_PROGRESS', 'Work in Progress'),
        ('RESOLVED', 'Resolved'),
    ]

    APPROVAL_CHOICES = [
        ('PENDING', 'Pending Review'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]

    tracking_id = models.CharField(max_length=64, unique=True, db_index=True, editable=False)
    feeder = models.ForeignKey(Feeder, on_delete=models.PROTECT)
    transformer = models.ForeignKey(Transformer, on_delete=models.PROTECT)
    contact_email = models.EmailField()
    incident_date = models.DateTimeField()
    incident_type = models.CharField(max_length=30, choices=INCIDENT_TYPES)
    custom_description = models.TextField(blank=True, null=True)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    approval = models.CharField(max_length=20, choices=APPROVAL_CHOICES, default='PENDING')
    rejection_reason = models.TextField(blank=True, null=True)
    
    # Stores the raw signature portion to guarantee one-time usage
    approval_token_signature = models.CharField(max_length=255, blank=True, null=True, unique=True)
    
    date_created = models.DateTimeField(auto_now_add=True)
    date_resolved = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ['-date_created']

    def __str__(self):
        return f"Incident {self.tracking_id} - {self.approval}"





class DailyFeederMetric(models.Model):
    feeder = models.ForeignKey(
        'Feeder',
        related_name='daily_metrics',
        on_delete=models.CASCADE
    )
    date = models.DateField(db_index=True)

    # Durations stored in raw seconds
    total_uptime_seconds = models.PositiveIntegerField(default=0)
    total_outage_seconds = models.PositiveIntegerField(default=0)
    outage_count = models.PositiveIntegerField(default=0)

    # Time-slot segmented uptimes (in seconds)
    business_uptime_seconds = models.PositiveIntegerField(
        default=0,
        help_text="Mon-Fri 07:00-18:00 uptime in seconds"
    )
    family_uptime_seconds = models.PositiveIntegerField(
        default=0,
        help_text="Mon-Fri 18:00-22:00 uptime in seconds"
    )
    weekend_uptime_seconds = models.PositiveIntegerField(
        default=0,
        help_text="Sat-Sun 07:00-22:00 uptime in seconds"
    )
    overnight_uptime_seconds = models.PositiveIntegerField(
        default=0,
        help_text="Mon-Sun 22:00-07:00 uptime in seconds"
    )

    last_calculated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date']
        constraints = [
            models.UniqueConstraint(
                fields=['feeder', 'date'],
                name='unique_feeder_daily_metric'
            )
        ]
        indexes = [
            models.Index(fields=['feeder', 'date']),
        ]

    def __str__(self):
        return f"{self.feeder.name} - {self.date} ({self.availability_percentage}%)"

    # Convenience helper properties for templates & serializers
    @property
    def total_uptime_hours(self) -> float:
        return round(self.total_uptime_seconds / 3600, 2)

    @property
    def total_outage_hours(self) -> float:
        return round(self.total_outage_seconds / 3600, 2)

    @property
    def availability_percentage(self) -> float:
        total_tracked = self.total_uptime_seconds + self.total_outage_seconds
        if total_tracked == 0:
            return 0.0
        return round((self.total_uptime_seconds / total_tracked) * 100, 2)

    @property
    def business_uptime_hours(self) -> float:
        return round(self.business_uptime_seconds / 3600, 2)

    @property
    def family_uptime_hours(self) -> float:
        return round(self.family_uptime_seconds / 3600, 2)

    @property
    def weekend_uptime_hours(self) -> float:
        return round(self.weekend_uptime_seconds / 3600, 2)

    @property
    def overnight_uptime_hours(self) -> float:
        return round(self.overnight_uptime_seconds / 3600, 2)


class School_tenant(models.Model):
    tenant_name = models.CharField(max_length=255)
    tenant_code = models.CharField(max_length=100, unique=True, null=True, blank=True)
    evolution_instance = models.CharField(max_length=255)
    evolution_api = models.CharField(max_length=255)

    def __str__(self):
        return f"{self.tenant_name} ({self.tenant_code})"


class Student_profile(models.Model):
    tenant_name = models.ForeignKey(School_tenant, on_delete=models.CASCADE, related_name='students')
    student_firstname = models.CharField(max_length=255)
    student_lastname = models.CharField(max_length=255)
    student_id = models.CharField(max_length=100)
    student_email = models.EmailField()
    phone_number = models.CharField(max_length=20)
    guardian_name = models.CharField(max_length=255)
    guardian_phone = models.CharField(max_length=20)
    guardian_email = models.EmailField()
    student_photo = models.ImageField(upload_to='student_photos/', blank=True, null=True)
    created = models.DateTimeField(auto_now_add=True)

    @property
    def student_name(self):
        return f"{self.student_firstname} {self.student_lastname}"

    def __str__(self):
        return f"{self.student_name} ({self.student_id})"


class Attendance_log(models.Model):
    student = models.ForeignKey(Student_profile, on_delete=models.CASCADE, related_name='attendance_logs')
    status = models.CharField(max_length=10, choices=[('in', 'In'), ('out', 'Out')])
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.student_name if self.student else 'Unknown'} - {self.status} at {self.created}"


from .landing_models import *  # noqa: E402, F401, F403

