
from mongoengine import Document, StringField, EmailField, BooleanField,ListField, DictField,IntField, DateTimeField
import mongoengine as me
from datetime import datetime
from django.utils import timezone
import hashlib
import math
from typing import Union, Tuple

# Unified User model with roles


class Admin(me.Document):
    username = me.StringField(required=True, unique=True)
    email = EmailField(required=True, unique=True)
    password = me.StringField(required=True)  # store hashed password
    name = me.StringField(default="Admin User")
    role = me.StringField(default="Administrator")
    image = me.StringField()  # 🔹 store image URL or Base64

    meta = {'collection': 'admins'}

class AdminOTP(Document):
    email = StringField(required=True)
    otp = StringField(required=True)

    @staticmethod
    def generate_otp():
        return str(random.randint(100000, 999999))

# ========================= NEW PHONE OTP MODEL FOR SIGNUP =========================
class PhoneOTP(Document):
    phone = StringField(required=True, unique=True)
    otp = IntField(required=True)
    created_at = DateTimeField(default=datetime.utcnow)

    def is_expired(self):
        return datetime.utcnow() > self.created_at + timedelta(minutes=5)

    meta = {'collection': 'phone_otps'}
# =============================================================================

DEPARTMENT_CHOICES = [
    "Software",
    "Hardware",
    "Academy",
    "DigitalDesign",
    "HR",
   "Industrial",
]

# Create default admin if not exists
def create_default_admin():
    if not Admin.objects(username="admin").first():
        hashed_password = hashlib.sha256("admin123".encode()).hexdigest()
        Admin(
            username="admin",
            email="ruthestherjoy214@gmail.com",
            password=hashed_password,
            name="Admin User",
            role="Administrator",
            image=None
        ).save()
        print("Default admin created successfully")
    else:
        print("Admin already exists")
class Employee(Document):
    name = StringField(required=True, max_length=100)
    emp_id = StringField(required=True, unique=True, max_length=50)
    role = StringField(required=True, max_length=50)
    gmail = StringField(required=True, unique=True)
    phone = StringField(max_length=15, required=True)
    department = StringField(choices=DEPARTMENT_CHOICES, required=True) 
    password = StringField(required=True)
    otp = StringField()
    is_verified = BooleanField(default=False)
    is_removed = BooleanField(default=False)
    
    # Extra fields from database
    work_mode = StringField(choices=['WFO', 'WFH', 'Hybrid'], default='WFO')
    home_coords = DictField(default={})
    home_location_status = StringField(default="Not Set")
    location_radius = IntField(default=0)
    
    employment_type = StringField(choices=['WFO', 'WFH', 'Hybrid'], default='WFO')
    is_work_mode_set_by_admin = BooleanField(default=False)
    home_location = DictField(default={})
    home_address = StringField(default="")

    meta = {
        'collection': 'employee',
        'strict': False  # allows extra fields in MongoDB
    }


class PermissionRequest(me.Document):
    user_id = me.StringField(required=True)
    user_name = me.StringField(required=True)
    user_email = me.StringField(required=True)
    department = me.StringField(required=True)
    time = me.StringField(required=True)  # Time of permission (e.g. "2:00 PM")
    reason = me.StringField(required=True)  # Reason for asking permission
    duration_minutes = me.IntField(required=True)  # Duration in minutes
    duration_text = me.StringField(required=True)  # Duration in readable format (e.g. "2 hours")
    permission_type = me.StringField(required=True, choices=['punch-in','punch-out','onsite-in','onsite-out',
    'lunch-in','lunch-out','tea-in','tea-out','OT','fresh-in','fresh-out','site-office-logout',
    'site-client-login','site-client-logout','site-office-login','Others'])
    status = me.StringField(default="Pending")  # Pending / Approved / Rejected
    created_at = me.DateTimeField(default=datetime.utcnow)  # When request was created
    date = me.DateTimeField(required=False)

class LunchRecord(me.Document):
    user_id = me.StringField(required=True)
    user_name = me.StringField(required=True)
    user_email = me.StringField(required=True)
    event = me.StringField(required=True, choices=["in", "out"])
    timestamp = me.DateTimeField(required=True)
    coords = me.DictField()
    office_coords = me.DictField()
    distance_m = me.IntField()
    device_tz_offset_min = me.IntField()

class TeaRecord(me.Document):
    user_id = me.StringField(required=True)
    user_name = me.StringField(required=True)
    user_email = me.StringField(required=True)
    event = me.StringField(required=True, choices=["in", "out"])
    timestamp = me.DateTimeField(required=True)
    coords = me.DictField()
    office_coords = me.DictField()
    distance_m = me.IntField()
    device_tz_offset_min = me.IntField()

class FreshUpRecord(me.Document):
    user_id = me.StringField(required=True)
    user_name = me.StringField(required=True)
    user_email = me.StringField(required=True)
    event = me.StringField(required=True, choices=["in", "out"])
    timestamp = me.DateTimeField(required=True)
    coords = me.DictField()
    office_coords = me.DictField()
    distance_m = me.IntField()
    device_tz_offset_min = me.IntField()

class SiteSession(me.Document):
    meta = {'collection': 'site_sessions'}

    # User info
    user_id = me.StringField(required=True)
    user_name = me.StringField(required=True)
    user_email = me.StringField(required=True)

    # Office logout info
    office_logout_time = me.DateTimeField(default=datetime.utcnow)
    office_logout_coords = me.DictField()
    office_logout_distance_m = me.IntField()
    office_logout_reason = me.StringField(default="")  # <-- Add this


    # Client login info
    client_login_time = me.DateTimeField(default=datetime.utcnow)
    client_login_coords = me.DictField()
    client_login_distance_m = me.IntField()
    client_address = me.StringField()


    # Client logout info
    client_logout_time = me.DateTimeField(default=datetime.utcnow)
    client_logout_coords = me.DictField()
    client_logout_distance_m = me.IntField()

    # Office login info
    office_login_time = me.DateTimeField(default=datetime.utcnow)
    office_login_coords = me.DictField()
    office_login_distance_m = me.IntField()

    # Computed durations
    client_duration_minutes = me.IntField()        # client login → client logout
    total_duration_minutes = me.IntField()         # office logout → office login

    # Computed distance
    client_distance_km = me.FloatField()           # office logout → client login
    client_distance_m = me.IntField()              # same distance in meters

    # Timestamps
    created_at = me.DateTimeField(default=datetime.utcnow)
    updated_at = me.DateTimeField(default=datetime.utcnow)



    # ---------------- Utility Methods ----------------

    def compute_total_duration(self):
        """Compute total duration (office logout → office login) in minutes"""
        if self.office_logout_time and self.office_login_time:
            start = self.office_logout_time
            end = self.office_login_time
            if timezone.is_naive(start):
                start = timezone.make_aware(start)
            if timezone.is_naive(end):
                end = timezone.make_aware(end)
            delta = end - start
            return int(delta.total_seconds() / 60)
        return None

    def compute_client_duration(self):
        """Compute client duration (client login → client logout) in minutes"""
        if self.client_login_time and self.client_logout_time:
            start = self.client_login_time
            end = self.client_logout_time
            if timezone.is_naive(start):
                start = timezone.make_aware(start)
            if timezone.is_naive(end):
                end = timezone.make_aware(end)
            delta = end - start
            return int(delta.total_seconds() / 60)
        return None

    def compute_distance_km(self):
        """Compute distance between office logout and client login in kilometers"""
        if not self.office_logout_coords or not self.client_login_coords:
            return None

        lat1 = self.office_logout_coords.get('latitude')
        lon1 = self.office_logout_coords.get('longitude')
        lat2 = self.client_login_coords.get('latitude')
        lon2 = self.client_login_coords.get('longitude')

        if None in [lat1, lon1, lat2, lon2]:
            return None

        R = 6371.0  # Radius of Earth in km

        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        delta_phi = math.radians(lat2 - lat1)
        delta_lambda = math.radians(lon2 - lon1)

        # Haversine formula
        a = (math.sin(delta_phi / 2) ** 2 +
             math.cos(phi1) * math.cos(phi2) *
             math.sin(delta_lambda / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

        return R * c

    def compute_distance_m(self):
        """Compute distance between office logout and client login in meters"""
        distance_km = self.compute_distance_km()
        if distance_km is not None:
            return int(distance_km * 1000)
        return None

    # ---------------- Save Hook ----------------
    def clean(self):
        """Called automatically before saving"""
        self.updated_at = datetime.utcnow()

        # Compute durations
        self.client_duration_minutes = self.compute_client_duration()
        self.total_duration_minutes = self.compute_total_duration()

        # Compute distances
        distance_km = self.compute_distance_km()
        distance_m = self.compute_distance_m()

        if distance_km is not None:
            self.client_distance_km = round(distance_km, 4)
        if distance_m is not None:
            self.client_distance_m = distance_m
  

class LeaveRequest(me.Document):
    user_id = me.StringField(required=True)     # emp_id
    user_name = me.StringField(required=True) 
    department = me.StringField(required=True)
    from_date = me.DateTimeField(required=True)
    to_date = me.DateTimeField(required=True)
    is_sick_leave = me.BooleanField(default=False)
    reason = me.StringField(required=True)
    status = me.StringField(default="Pending")  # always Pending at creation
    created_at = me.DateTimeField(default=datetime.utcnow)


#team leader 
# empmanage/models.py
from mongoengine import Document, StringField, EmailField, DateTimeField
from datetime import datetime
import random
import string

class TeamLeader(Document):
    emp_id = StringField(required=True, unique=True)
    name = StringField(required=True)
    email = EmailField(required=True, unique=True)
    role = StringField(required=True, default="TeamLeader")
    password = StringField(required=True)
    department = StringField(
        required=True,
        choices=["Software", "Hardware", "Academy", "DigitalDesign", "HR", "Industrial"]
    )
    team_members = ListField(StringField())
    image = StringField()
    meta = {"collection": "teamleaders"}


class TeamLeaderOTP(Document):
    email = EmailField(required=True, unique=True)
    otp = StringField(required=True)
    created_at = DateTimeField(default=datetime.utcnow)

    meta = {"collection": "teamleader_otps"}

    @staticmethod
    def generate_otp():
        return ''.join(random.choices(string.digits, k=6))



import mongoengine as me
from datetime import datetime

class OldEmployee(me.Document):
    emp_id = me.StringField(required=True)
    name = me.StringField(required=True)
    gmail = me.StringField(required=True)
    role = me.StringField(default="OldEmployee")
    department = StringField(choices=DEPARTMENT_CHOICES, required=True)
    removed_date = me.DateTimeField(default=datetime.utcnow)
    removed_by = me.StringField(max_length=100)

    meta = {"collection": "old_employees"}

import mongoengine as me
from datetime import datetime

class RequestHistory(me.Document):
    request_id = me.StringField(required=True)
    request_type = me.StringField(required=True, choices=["leave", "permission"])
    user_id = me.StringField(required=True)
    user_name = me.StringField(required=True)
    department = me.StringField()
    reason = me.StringField(null=True)

    # ✅ Not required anymore (leave requests don't need it)
    permission_type = me.StringField(
        required=False, 
        null=True,
        choices=[
            'punch-in','punch-out',
            'onsite-in','onsite-out',
            'lunch-in','lunch-out',
            'tea-in','tea-out',
            'fresh-in','fresh-out',
            'site-office-logout',
            'site-client-login','site-client-logout',
            'site-office-login',
            'Others'
        ]
    )

    status = me.StringField(default="Pending")
    action_by = me.StringField(null=True)
    action_at = me.DateTimeField(default=datetime.utcnow)

    # Leave request fields
    from_date = me.DateTimeField(null=True)
    to_date = me.DateTimeField(null=True)

    # Permission request fields
    duration_text = me.StringField(max_length=100, null=True)
    time = me.StringField(max_length=50, null=True)
    duration_minutes = me.IntField(null=True)
    created_at = me.DateTimeField(default=datetime.utcnow)


class RemovedUser(Document):
    emp_id = me.StringField(max_length=100)
    name = me.StringField(max_length=255)
    email = me.EmailField()
    role = me.StringField(max_length=100)
    department = StringField(choices=DEPARTMENT_CHOICES, required=True)
    phone=me.StringField(max_length=15)
    removed_by = me.StringField(max_length=100)
    removed_date = me.DateTimeField(default=datetime.utcnow)
    removed_at = me.DateTimeField()

#VDESK Models

# from mongoengine import Document, StringField, DateField ,BooleanField, DateTimeField, ReferenceField, ImageField
# from datetime import datetime


# class User(Document):
#     full_name = StringField(required=True, max_length=100, unique=True)
#     password = StringField(required=True, max_length=100)
#     meta = {'collection': 'users'}

# class Staff(Document):
#     name = StringField(required=True, max_length=100)
#     email = StringField(required=False)
#     phone = StringField(max_length=15)
#     location = StringField(max_length=200)
#     photo_url = StringField()
#     is_active = BooleanField(default=True)
#     created_at = DateTimeField(default=datetime.utcnow) 

#     meta = {'collection': 'staffs'}

# class DeletedStaff(Document):
#     name = StringField(required=True, max_length=100)
#     email = StringField(required=False)
#     phone = StringField(max_length=15)
#     location = StringField(max_length=200)
#     photo_url = StringField()
#     deleted_at = DateTimeField(default=datetime.utcnow)

#     meta = {'collection': 'deleted_staffs'}

# class SentEmail(Document):
#     to = StringField(required=True)
#     subject = StringField(required=True)
#     message = StringField(required=True)
#     sent_at = DateTimeField(default=datetime.utcnow)

    
# from mongoengine import DictField
# class BookServiceComplaint(Document):
#     # --- Booking Details ---
#     complaint_no = StringField(max_length=50, unique=True, required=True)
#     company = StringField(max_length=50)    
#     customer_name = StringField(max_length=100, required=True)
#     customer_email = StringField(max_length=100)
#     phone = StringField(max_length=15, required=True)
#     address = StringField(required=True)
#     product_id = StringField(max_length=50)
#     invoice_id = StringField(null=True)
#     completed_date = DateField(required=False, null=True)
#     details = StringField()
#     customer_type = StringField(max_length=50)   
#     assigned = BooleanField(default=False)
#     staff_name = StringField()
#     assigned_at = DateTimeField(default=datetime.utcnow)
#     status = StringField(max_length=50, default="pending")  
#     payment_method = StringField(max_length=20, null=True)
#     payment_done = BooleanField(default=False) 
#     invoice_image = DictField(null=True)
#     remarks = StringField(null=True)
#     date_created = DateTimeField(default=datetime.utcnow)
#     due_date = DateTimeField(null=True, blank=True)

#     def __str__(self):
#         return f"{self.complaint_no} - {self.customer_name} ({self.status})"
    
#     meta = {'collection': 'book_service_complaints'}
