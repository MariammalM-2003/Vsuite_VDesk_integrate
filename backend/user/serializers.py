from rest_framework import serializers
from .models import BookServiceComplaint, ClientDetails


# -------------------------------
# BookServiceComplaint Serializer (Merged Model)
# -------------------------------
from rest_framework import serializers
from .models import BookServiceComplaint


from rest_framework import serializers
from .models import BookServiceComplaint


class BookServiceComplaintSerializer(serializers.Serializer):
    id = serializers.CharField(read_only=True)

    # Booking fields
    complaint_no = serializers.CharField(max_length=50, required=False)
    company = serializers.CharField(max_length=50, required=False, allow_blank=True)
    customer_name = serializers.CharField(max_length=100, required=False)
    customer_email = serializers.CharField(required=False, allow_blank=True)
    customer_id = serializers.CharField(
        max_length=50, 
        required=False, 
        allow_null=True, 
        allow_blank=True
    )
    phone = serializers.CharField(max_length=15, required=False)
    address = serializers.CharField(required=False)
    alternate_number = serializers.CharField(max_length=15, required=False, allow_blank=True)
    product_id = serializers.CharField(required=False, allow_blank=True)
    product_name = serializers.CharField(required=False, allow_blank=True)

    product_remarks = serializers.CharField(required=False, allow_blank=True)
    details = serializers.CharField(required=False)
    customer_type = serializers.ChoiceField(
        choices=['our_customer', 'external_customer'],
        default='our_customer',
        required=False
    )

    # Warranty fields
    warranty_photo = serializers.DictField(required=False, allow_null=True)
    warranty_date = serializers.DateField(required=False, allow_null=True)
    next_service_date = serializers.DateField(required=False, allow_null=True)

    # Assignment / Status
    assigned = serializers.BooleanField(default=False, required=False)
    assigned_emp_id = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    assigned_emp_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    status = serializers.CharField(default="pending", required=False)
    assigned_at = serializers.DateTimeField(read_only=True)

    # ✅ PAYMENT FIELDS (FIX)
    payment_method = serializers.CharField(required=False, allow_blank=True)
    payment_done = serializers.BooleanField(default=False, required=False)
    invoice_image = serializers.DictField(required=False, allow_null=True)
    remarks = serializers.CharField(required=False, allow_blank=True)
    completed_date = serializers.DateField(required=False, allow_null=True)

    # Dates
    date_created = serializers.DateTimeField(read_only=True)
    due_date = serializers.DateTimeField(required=False, allow_null=True)

    def create(self, validated_data):
        complaint = BookServiceComplaint(**validated_data)
        complaint.save()
        return complaint

    def update(self, instance, validated_data):
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance


class ClientDetailsSerializer(serializers.Serializer):
    customer_id = serializers.CharField(max_length=50, required=False, allow_blank=True)
    customer_name = serializers.CharField(max_length=100)
    customer_email = serializers.CharField(required=False, allow_blank=True)
    phone = serializers.CharField(max_length=15)
    address = serializers.CharField()
    customer_type = serializers.ChoiceField(
        choices=['our_customer', 'external_customer'],
        default='our_customer'
    )

    def create(self, validated_data):
        client = ClientDetails(**validated_data)
        client.save()
        return client

    def update(self, instance, validated_data):
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance
