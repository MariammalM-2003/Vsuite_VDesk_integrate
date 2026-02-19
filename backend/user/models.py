from mongoengine import Document, StringField, DateField ,BooleanField, DateTimeField, ReferenceField, ImageField
from datetime import datetime

class ClientDetails(Document):
    customer_id = StringField(required=False, null=True)
    customer_name = StringField(max_length=100, required=True)
    customer_email = StringField(max_length=100, null=True)
    phone = StringField(max_length=15, required=True, unique=True)
    address = StringField(required=True)
    customer_type = StringField(
        choices=['our_customer', 'external_customer'],
        default='our_customer',
        required=True
    )

    # def save(self, *args, **kwargs):
    #     # Auto-generate customer_id only for new records
    #     if not self.customer_id:
    #         last = ClientDetails.objects.order_by('-id').first()
    #         if last and last.customer_id:
    #             try:
    #                 number = int(last.customer_id.replace("CUST_", ""))
    #             except:
    #                 number = 0
    #             new_number = number + 1
    #         else:
    #             new_number = 1
    #         self.customer_id = f"CUST_{new_number}"
    #     super().save(*args, **kwargs)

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

class SentEmail(Document):
    to = StringField(required=True)
    subject = StringField(required=True)
    message = StringField(required=True)
    sent_at = DateTimeField(default=datetime.utcnow)

class Product(Document):
    product_name = StringField(max_length=100, required=True, unique=True)
    description = StringField(null=True)
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)

    meta = {'collection': 'products'}

    
from mongoengine import (
    Document,
    StringField,
    BooleanField,
    DateTimeField,
    DateField,
    DictField
)
from datetime import datetime


class BookServiceComplaint(Document):
    # --- Booking Details ---
    complaint_no = StringField(max_length=50, unique=True, required=True)
    company = StringField(max_length=50)

    customer_name = StringField(max_length=100, required=True)
    customer_email = StringField(max_length=100)
    customer_id = StringField(max_length=50, null=True)  # Customer identification number
    phone = StringField(max_length=15, required=True)
    address = StringField(required=True)
    alternate_number = StringField(max_length=15, null=True)
    product_id = StringField(max_length=50, null=True)   # ✅ NEW
    product_name = StringField(max_length=100, null=True)
    product_remarks = StringField(null=True)  # Additional product notes
    invoice_id = StringField(null=True)
    completed_date = DateField(required=False, null=True)
    details = StringField()
    customer_type = StringField(
        choices=['our_customer', 'external_customer'],
        default='our_customer',
        required=True
    )

    # --- Warranty Information ---
    warranty_photo = DictField(null=True)  # Store file info for warranty photo
    warranty_date = DateField(null=True)  # Warranty expiry date
    next_service_date = DateField(null=True)  # Next scheduled service date

    # --- Assignment Details ---
    assigned = BooleanField(default=False)
    assigned_emp_id = StringField(null=True)
    assigned_emp_name = StringField(null=True)   # ✅ NEW FIELD
    assigned_at = DateTimeField(null=True)

    # --- Status / Payment ---
    status = StringField(max_length=50, default="pending")
    payment_method = StringField(max_length=20, null=True)
    payment_done = BooleanField(default=False)

    # --- Extras ---
    invoice_image = DictField(null=True)
    remarks = StringField(null=True)
    date_created = DateTimeField(default=datetime.utcnow)
    due_date = DateTimeField(null=True)
