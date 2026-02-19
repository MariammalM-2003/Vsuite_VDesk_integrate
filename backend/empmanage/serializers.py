# app/serializers.py
from rest_framework import serializers
from .models import Employee
from django.contrib.auth.hashers import make_password

import re

class EmployeeSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    emp_id = serializers.CharField(max_length=50)
    role = serializers.CharField(max_length=50)
    gmail = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)
    department = serializers.CharField(max_length=100)


    def validate(self, data):
        # Check password match
        if data["password"] != data["confirm_password"]:
            raise serializers.ValidationError({"password": "Passwords do not match"})

        # Password strength
        password_pattern = r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).{8,}$'
        if not re.match(password_pattern, data["password"]):
            raise serializers.ValidationError({
                "password": "Password must be at least 8 characters long and include uppercase, lowercase, and a digit."
            })

        # Check gmail uniqueness
        

        return data

    def create(self, validated_data):
        validated_data.pop("confirm_password")  # Not stored in DB
        hashed_password = make_password(validated_data['password'])
        emp = Employee(
            name=validated_data['name'],
            emp_id=validated_data['emp_id'],
            role=validated_data['role'],
            gmail=validated_data['gmail'],
            password=hashed_password,
            department=validated_data['department'] 
        )
        emp.save()
        return emp


from rest_framework import serializers
from .models import TeamLeader

class TeamLeaderSerializer(serializers.Serializer):
    emp_id = serializers.CharField()
    name = serializers.CharField()
    email = serializers.EmailField()
    image = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    password = serializers.CharField()
    team_members = serializers.ListField(child=serializers.CharField(), required=False)
    old_members = serializers.ListField(child=serializers.CharField(), required=False)
    role = serializers.CharField()
    department = serializers.CharField()

    def update(self, instance, validated_data):
        instance.team_members = validated_data.get("team_members", instance.team_members)
        instance.old_members = validated_data.get("old_members", instance.old_members)
        instance.image = validated_data.get("image", instance.image)
        instance.save()
        return instance
# serializers.py
from rest_framework import serializers
from .models import PermissionRequest

class PermissionRequestSerializer(serializers.ModelSerializer):
    date = serializers.DateField(format="%Y-%m-%d")  # Return clean date

    class Meta:
        model = PermissionRequest
        fields = '__all__'

    



    removed_by = serializers.CharField()
    removed_at = serializers.DateTimeField()


class AdminSerializer(serializers.Serializer):
    username = serializers.CharField()
    name = serializers.CharField()
    role = serializers.CharField()
    image = serializers.CharField(allow_null=True, required=False)
    email = serializers.EmailField()


#vapp
# from rest_framework import serializers
# from .models import User, Staff, BookServiceComplaint


# # -------------------------------
# # User Serializer
# # -------------------------------
# class UserSerializer(serializers.Serializer):
#     id = serializers.CharField(read_only=True)
#     full_name = serializers.CharField()
#     password = serializers.CharField(write_only=True)

#     def create(self, validated_data):
#         user = User(**validated_data)  # password stored as plain text
#         user.save()
#         return user


# # -------------------------------
# # Staff Serializer
# # -------------------------------
# class StaffSerializer(serializers.ModelSerializer):
#     photo_url = serializers.SerializerMethodField()

#     class Meta:
#         model = Staff
#         fields = ['id', 'name', 'phone', 'location', 'photo_url']

#     def get_photo_url(self, obj):
#         request = self.context.get('request')
#         if obj.photo:
#             return request.build_absolute_uri(obj.photo.url)
#         return None


# # -------------------------------
# # BookServiceComplaint Serializer (Merged Model)
# # -------------------------------
# from rest_framework import serializers
# from .models import BookServiceComplaint


# from rest_framework import serializers
# from .models import BookServiceComplaint


# class BookServiceComplaintSerializer(serializers.Serializer):
#     id = serializers.CharField(read_only=True)

#     # Booking fields
#     complaint_no = serializers.CharField(max_length=50, required=False)
#     company = serializers.CharField(max_length=50, required=False, allow_blank=True)
#     customer_name = serializers.CharField(max_length=100)
#     customer_email = serializers.CharField(required=False, allow_blank=True)
#     phone = serializers.CharField(max_length=15)
#     address = serializers.CharField()
#     product_id = serializers.CharField(max_length=50, required=False, allow_blank=True)
#     details = serializers.CharField()

#     # Assignment / Status
#     assigned = serializers.BooleanField(default=False)
#     staff_name = serializers.CharField(required=False, allow_blank=True)
#     status = serializers.CharField(default="pending")
#     assigned_at = serializers.DateTimeField(read_only=True)

#     # ✅ PAYMENT FIELDS (FIX)
#     payment_method = serializers.CharField(required=False, allow_blank=True)
#     payment_done = serializers.BooleanField(default=False)
#     invoice_image = serializers.DictField(required=False) 
#     remarks = serializers.CharField(required=False, allow_blank=True)
#     completed_date = serializers.DateField(required=False, allow_null=True)

#     # Dates
#     date_created = serializers.DateTimeField(read_only=True)
#     due_date = serializers.DateTimeField(required=False, allow_null=True)

#     def create(self, validated_data):
#         complaint = BookServiceComplaint(**validated_data)
#         complaint.save()
#         return complaint

#     def update(self, instance, validated_data):
#         for attr, value in validated_data.items():
#             setattr(instance, attr, value)
#         instance.save()
#         return instance
