from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from bson import ObjectId
from django.core.mail import EmailMessage
from django.core.files.storage import default_storage
from django.conf import settings
from django.utils import timezone
from datetime import datetime
import os
import traceback
from .send_sms import send_sms
from .utils.bsnl_sms import send_assign_customer_sms as send_bsnl_sms
from rest_framework.views import APIView

from .models import (

    BookServiceComplaint,  # ✅ merged model
    SentEmail,
    ClientDetails,
    Product
)
from .serializers import (
    BookServiceComplaintSerializer,
    ClientDetailsSerializer
)

import pandas as pd
import uuid
from datetime import datetime
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from user.models import BookServiceComplaint   # update path if needed

from datetime import datetime

import pandas as pd
from django.http import HttpResponse
from rest_framework.views import APIView
from user.models import BookServiceComplaint

from django.http import HttpResponse
from openpyxl import Workbook
from .models import BookServiceComplaint

from rest_framework.views import APIView
from django.http import HttpResponse
from django.db.models import Q
from openpyxl import Workbook
from .models import BookServiceComplaint
from datetime import datetime


from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from .models import BookServiceComplaint
from .serializers import BookServiceComplaintSerializer
# from .models import Employee, BookServiceComplaint

@api_view(["DELETE"])
def delete_invoice_file(request, complaint_id):
    complaint = BookServiceComplaint.objects(id=ObjectId(complaint_id)).first()
    if not complaint:
        return Response({"error": "Complaint not found"}, status=404)

    delete_type = request.data.get("type", "all")  # image / pdf / all

    # Nothing to delete → still OK
    if not complaint.invoice_image:
        return Response({"success": True, "message": "Invoice already deleted"})

    for key in ["image", "pdf"]:
        if delete_type in ["all", key]:
            file_url = complaint.invoice_image.get(key)
            if file_url:
                try:
                    file_path = file_url.replace(settings.MEDIA_URL, "")
                    default_storage.delete(file_path)
                except:
                    pass
                complaint.invoice_image.pop(key, None)

    # Clean empty dict
    if not complaint.invoice_image:
        complaint.invoice_image = None

    complaint.save()

    return Response({
        "success": True,
        "message": "Invoice deleted successfully"
    })



from django.conf import settings
from django.core.files.storage import default_storage
from rest_framework.decorators import api_view
from rest_framework.response import Response
from bson import ObjectId
import os

@api_view(["POST"])
def upload_invoice_image(request, complaint_id):
    complaint = BookServiceComplaint.objects(id=ObjectId(complaint_id)).first()
    if not complaint:
        return Response({"error": "Complaint not found"}, status=404)

    file = request.FILES.get("file")
    file_type = request.data.get("type")  # "image" or "pdf"

    if not file or file_type not in ["image", "pdf"]:
        return Response({"error": "File and valid type required"}, status=400)

    # 🔍 Validate file type
    if file_type == "image" and file.content_type not in ["image/jpeg", "image/png"]:
        return Response({"error": "Only JPG / PNG images allowed"}, status=400)

    if file_type == "pdf" and file.content_type != "application/pdf":
        return Response({"error": "Only PDF files allowed"}, status=400)

    # ✅ Ensure invoice_image is a dict
    if not complaint.invoice_image:
        complaint.invoice_image = {}

    # 🧹 OPTIONAL: remove old file of same type (replace behavior)
    old_url = complaint.invoice_image.get(file_type)
    if old_url:
        try:
            old_path = old_url.replace(settings.MEDIA_URL, "")
            default_storage.delete(old_path)
        except:
            pass

    # 📁 Save file (safe filename)
    ext = os.path.splitext(file.name)[1]
    filename = f"invoices/{complaint.complaint_no}_{file_type}{ext}"
    path = default_storage.save(filename, file)

    # 🔥 SAVE ABSOLUTE URL (VERY IMPORTANT)
    complaint.invoice_image[file_type] = request.build_absolute_uri(
        settings.MEDIA_URL + path
    )

    complaint.save()

    return Response({
        "success": True,
        "invoice_image": complaint.invoice_image
    })

@api_view(["POST"])
def upload_warranty_photo(request, complaint_id):
    complaint = BookServiceComplaint.objects(id=ObjectId(complaint_id)).first()
    if not complaint:
        return Response({"error": "Complaint not found"}, status=404)

    file = request.FILES.get("file")

    if not file:
        return Response({"error": "File is required"}, status=400)

    # 🔍 Validate file type
    if file.content_type not in ["image/jpeg", "image/png", "image/jpg"]:
        return Response({"error": "Only JPG / PNG images allowed"}, status=400)

    # ✅ Ensure warranty_photo is a dict
    if not complaint.warranty_photo:
        complaint.warranty_photo = {}

    # 🧹 OPTIONAL: remove old warranty photo (replace behavior)
    old_url = complaint.warranty_photo.get("url")
    if old_url:
        try:
            old_path = old_url.replace(settings.MEDIA_URL, "")
            default_storage.delete(old_path)
        except:
            pass

    # 📁 Save file (safe filename)
    ext = os.path.splitext(file.name)[1]
    filename = f"warranty_photos/{complaint.complaint_no}_warranty{ext}"
    path = default_storage.save(filename, file)

    # 🔥 SAVE ABSOLUTE URL (VERY IMPORTANT)
    complaint.warranty_photo = {
        "url": request.build_absolute_uri(settings.MEDIA_URL + path),
        "filename": file.name,
        "uploaded_at": datetime.utcnow()
    }

    complaint.save()

    return Response({
        "success": True,
        "warranty_photo": complaint.warranty_photo
    })

@api_view(['PATCH'])
def complaint_update_by_complaint_no(request, complaint_no):
    try:
        complaint = BookServiceComplaint.objects.get(complaint_no=complaint_no)
    except BookServiceComplaint.DoesNotExist:
        return Response(
            {"error": "Complaint not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = BookServiceComplaintSerializer(
        complaint,
        data=request.data,
        partial=True
    )

    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

from django.http import HttpResponse
from openpyxl import Workbook
from rest_framework.views import APIView

class ExportBookServiceComplaintsExcel(APIView):
    def get(self, request):
        print("📥 Export API called with params:", dict(request.GET))

        # ---- FILTERS ----
        qs = BookServiceComplaint.objects.all()
        print(f"📊 Total complaints before filtering: {qs.count()}")

        if request.GET.get("complaint_no"):
            qs = qs.filter(complaint_no__icontains=request.GET["complaint_no"])
            print(f"🔍 Filtered by complaint_no: {request.GET['complaint_no']}")

        if request.GET.get("customer_name"):
            qs = qs.filter(customer_name__icontains=request.GET["customer_name"])
            print(f"🔍 Filtered by customer_name: {request.GET['customer_name']}")

        if request.GET.get("staff_name"):
            qs = qs.filter(assigned_emp_name__icontains=request.GET["staff_name"])
            print(f"🔍 Filtered by staff_name: {request.GET['staff_name']}")

        # Status filter (handle "all" properly)
        status_filter = request.GET.get("status")
        if status_filter and status_filter.lower() != "all":
            qs = qs.filter(status__iexact=status_filter)
            print(f"🔍 Filtered by status: {status_filter}")

        # Date filters with better error handling
        from_date = request.GET.get("from_date")
        if from_date:
            try:
                # Handle different date formats
                if len(from_date) == 10:  # YYYY-MM-DD format
                    start = datetime.strptime(from_date, "%Y-%m-%d")
                else:
                    start = datetime.strptime(from_date, "%Y-%m-%d %H:%M:%S")
                qs = qs.filter(date_created__gte=start)
                print(f"🔍 Filtered by from_date: {start}")
            except Exception as e:
                print(f"Date parsing error (from_date): {e}")
                pass

        to_date = request.GET.get("to_date")
        if to_date:
            try:
                # Handle different date formats
                if len(to_date) == 10:  # YYYY-MM-DD format
                    end = datetime.strptime(to_date, "%Y-%m-%d")
                    end = end.replace(hour=23, minute=59, second=59)
                else:
                    end = datetime.strptime(to_date, "%Y-%m-%d %H:%M:%S")
                qs = qs.filter(date_created__lte=end)
                print(f"🔍 Filtered by to_date: {end}")
            except Exception as e:
                print(f"Date parsing error (to_date): {e}")
                pass

        print(f"📊 Total complaints after filtering: {qs.count()}")

        # ---- EXCEL ----
        wb = Workbook()
        ws = wb.active
        ws.title = "Complaints"

        # ✅ EXACT EXCEL HEADERS (AS YOU ASKED)
        ws.append([
            "company",
            "complaint",
            "name",
            "phone",
            "staff_name",
            "address",
            "assigned_at",
            "status",
            "invoice_id",
            "Payment_method",
        ])

        for c in qs:
            ws.append([
                c.company,                         # company
                c.complaint_no,                    # complaint
                c.customer_name,                   # name
                c.phone,                           # phone
                c.assigned_emp_name or "",         # staff_name
                c.address,                         # address
                c.assigned_at.strftime("%Y-%m-%d %H:%M")
                    if getattr(c, "assigned_at", None) else "",  # assigned_at
                c.status,                          # status
                c.invoice_id or "",                # invoice_id
                c.payment_method,                  # Payment_method
            ])

        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = "attachment; filename=complaints.xlsx"
        wb.save(response)
        return response



@api_view(['GET'])
def preview_complaint_no(request):
    return Response({"complaint_no": generate_complaint_no()})

def generate_complaint_no():
    # Always use current year
    current_year = datetime.now().year
    prefix = f"{current_year}-COMPLAINT-"

    # Get last saved complaint for this year
    last_entry = (
        BookServiceComplaint.objects(complaint_no__startswith=prefix)
        .order_by('-complaint_no')
        .first()
    )

    # If no complaint exists yet → start with 001
    if not last_entry:
        return f"{prefix}001"

    # Extract last numeric part safely
    try:
        last_no_str = last_entry.complaint_no.replace(prefix, "").strip()
        last_no = int(last_no_str)
    except:
        last_no = 0

    # Increment for next complaint
    next_no = last_no + 1

    # Return formatted output
    return f"{prefix}{next_no:03d}"


class ImportComplaintExcel(APIView):
    def post(self, request):
        file = request.FILES.get("file")

        if not file:
            return Response(
                {"error": "No file uploaded"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # ================= READ EXCEL =================
            df = pd.read_excel(file)
            df.columns = df.columns.str.lower().str.strip()

            inserted = 0

            # ================= SAFE HELPERS =================
            def safe_str(val):
                if pd.isna(val) or val is None:
                    return ""
                return str(val).strip()

            def safe_bool(val):
                if pd.isna(val) or val is None:
                    return False
                if isinstance(val, bool):
                    return val
                return str(val).strip().lower() in ["1", "yes", "true", "y"]

            def safe_datetime(val):
                if pd.isna(val) or val in ["", None]:
                    return None
                try:
                    return pd.to_datetime(val)
                except:
                    return None

            def safe_date_only(val):
                if pd.isna(val) or val in ["", None]:
                    return None
                try:
                    return pd.to_datetime(val).date()
                except:
                    return None

            # ================= PROCESS ROWS =================
            for _, row in df.iterrows():

                staff_name = safe_str(row.get("staff_name"))
                assigned_value = True if staff_name else False

                new_complaint = BookServiceComplaint(
                    # 🔥 ALWAYS NEW
                    complaint_no=generate_complaint_no(),

                    company=safe_str(row.get("company")),
                    customer_name=safe_str(
                        row.get("customer_name") or row.get("name")
                    ),
                    customer_email=safe_str(row.get("customer_email")),
                    phone=safe_str(row.get("phone")),
                    address=safe_str(row.get("address")),
                    product_name=safe_str(row.get("product_name")),
                    invoice_id=safe_str(row.get("invoice_id")) or None,

                    details=safe_str(
                        row.get("details") or row.get("complaint")
                    ),

                    assigned=assigned_value,
                    assigned_emp_name=staff_name,
                    assigned_at=safe_datetime(row.get("assigned_at")),

                    status=safe_str(row.get("status")) or "pending",
                    payment_method=safe_str(row.get("payment_method")),
                    payment_done=safe_bool(row.get("payment_done")),

                    remarks=safe_str(row.get("remarks")),
                    due_date=safe_datetime(row.get("due_date")),
                    completed_date=safe_date_only(row.get("completed_date")),
                )

                new_complaint.save()
                inserted += 1

            return Response(
                {
                    "message": "Excel imported successfully",
                    "inserted": inserted,
                },
                status=status.HTTP_200_OK
            )

        except Exception as e:
            print("❌ IMPORT ERROR:", str(e))
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

# #------------------------------
# #✅ Add Staff (with photo upload)
# #------------------------------
# @api_view(['POST'])
# def add_staff(request):
#     try:
#         name = request.data.get('name')
#         phone = request.data.get('phone')
#         location = request.data.get('location')
#         email = request.data.get('email', None)

#         photo_url = None
#         if 'photo' in request.FILES:  # ✅ must match frontend key
#             photo = request.FILES['photo']
#             file_path = default_storage.save(f"staff_photos/{photo.name}", photo)
#             photo_url = f"/media/{file_path}"

#         staff = Staff(
#             name=name,
#             phone=phone,
#             location=location,
#             email=email,
#             photo_url=photo_url
#         )
#         staff.save()
#         return Response({"success": True, "message": "Staff added successfully"})
#     except Exception as e:
#         return Response({"success": False, "error": str(e)}, status=400)


# # ------------------------------
# # ✅ Edit Staff (update photo if new uploaded)
# # ------------------------------
# @api_view(['PUT'])
# def edit_staff(request, staff_id):
#     staff = Staff.objects(id=staff_id).first()
#     if not staff:
#         return Response({"error": "Staff not found"}, status=404)

#     staff.name = request.data.get('name', staff.name)
#     staff.phone = request.data.get('phone', staff.phone)
#     staff.location = request.data.get('location', staff.location)
#     staff.email = request.data.get('email', staff.email)

#     if 'photo' in request.FILES:
#         photo = request.FILES['photo']
#         folder = os.path.join(settings.MEDIA_ROOT, "staff_photos")
#         os.makedirs(folder, exist_ok=True)
#         file_path = default_storage.save(f"staff_photos/{photo.name}", photo)
#         staff.photo_url = f"{settings.MEDIA_URL}staff_photos/{photo.name}"

#     staff.save()
#     return Response({
#         "success": True,
#         "message": "Staff updated successfully",
#         "photo_url": staff.photo_url
#     })


# # ------------------------------
# # ✅ Get All Active Staff
# # ------------------------------
# @api_view(['GET'])
# def get_staff(request):
#     staffs = Staff.objects().order_by('-created_at')
#     data = [
#         {
#             "id": str(s.id),
#             "name": s.name,
#             "phone": s.phone,
#             "location": s.location,
#             "photo_url": s.photo_url,
#             "email": getattr(s, 'email', '')
#         }
#         for s in staffs
#     ]
#     return Response(data)



# # ------------------------------
# # ✅ Delete (move to DeletedStaff)
# # ------------------------------
# @api_view(['DELETE'])
# def delete_staff(request, staff_id):
#     staff = Staff.objects(id=staff_id).first()
#     if not staff:
#         return Response({"error": "Staff not found"}, status=404)

#     DeletedStaff(
#         name=staff.name,
#         email=staff.email,
#         phone=staff.phone,
#         location=staff.location,
#         photo_url=staff.photo_url
#     ).save()

#     staff.delete()
#     return Response({"success": True, "message": "Staff deleted and moved to DeletedStaff"})


# # ------------------------------
# # ✅ Get Deleted Staff
# # ------------------------------
# @api_view(['GET'])
# def deleted_staff_list(request):
#     deleted_staffs = DeletedStaff.objects().order_by('-deleted_at')
#     data = [
#         {
#             "id": str(s.id),
#             "name": s.name,
#             "phone": s.phone,
#             "location": s.location,
#             "photo_url": s.photo_url,
#             "email": s.email,
#             "deleted_at": s.deleted_at
#         }
#         for s in deleted_staffs
#     ]
#     return Response(data, status=status.HTTP_200_OK)



# # ------------------------------
# # ✅ Restore Deleted Staff
# # ------------------------------
# @api_view(['POST'])
# def restore_staff(request, staff_id):
#     deleted_staff = DeletedStaff.objects(id=staff_id).first()
#     if not deleted_staff:
#         return Response({"error": "Deleted staff not found"}, status=status.HTTP_404_NOT_FOUND)

#     Staff(
#         name=deleted_staff.name,
#         email=deleted_staff.email,
#         phone=deleted_staff.phone,
#         location=deleted_staff.location,
#         photo_url=deleted_staff.photo_url,
#         is_active=True,
#         created_at=datetime.utcnow()
#     ).save()

#     deleted_staff.delete()
#     return Response({"success": True, "message": "Staff restored successfully"})


# ------------------------------
# ✅ Dashboard Stats
# ------------------------------
# ------------------------------
#   Dashboard Stats
# ------------------------------
@api_view(['GET'])
def dashboard_stats(request):
    total = BookServiceComplaint.objects.count()
    completed = BookServiceComplaint.objects(status="completed").count()
    pending = BookServiceComplaint.objects(status="pending").count()
    return Response({
        "total_complaints": total,
        "completed": completed,
        "pending": pending
    })

# ------------------------------
# ✅ Complaint CRUD (using merged model)
# ------------------------------
from datetime import datetime
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

@api_view(['GET', 'POST'])
def complaint_list(request):
    if request.method == 'GET':
        print("🔍 Search API called with params:", dict(request.GET))
        complaints = BookServiceComplaint.objects.order_by('-date_created')
        print(f"📊 Total complaints before filtering: {complaints.count()}")

        # ⭐ GET FILTER PARAMETERS
        complaint_no = request.GET.get("complaint_no")
        customer_name = request.GET.get("customer_name")
        product_name = request.GET.get("product_name")
        staff_name = request.GET.get("staff_name")
        status_filter = request.GET.get("status")
        from_date = request.GET.get("from_date")
        to_date = request.GET.get("to_date")

        # ⭐ APPLY FILTERS
        if complaint_no:
            complaints = complaints.filter(complaint_no__icontains=complaint_no)
            print(f"🔍 Filtered by complaint_no: {complaint_no}")

        if customer_name:
            complaints = complaints.filter(customer_name__icontains=customer_name)
            print(f"🔍 Filtered by customer_name: {customer_name}")

        if product_name:
            complaints = complaints.filter(product_name__icontains=product_name)
            print(f"🔍 Filtered by product_name: {product_name}")

        if staff_name:
            complaints = complaints.filter(assigned_emp_name__icontains=staff_name)
            print(f"🔍 Filtered by staff_name: {staff_name}")

        if status_filter and status_filter.lower() != "all":
            complaints = complaints.filter(status__iexact=status_filter)
            print(f"🔍 Filtered by status: {status_filter}")

        # ⭐ FIXED DATE RANGE (MongoEngine compatible)
        if from_date:
            try:
                start = datetime.strptime(from_date, "%Y-%m-%d")
                complaints = complaints.filter(date_created__gte=start)
                print(f"🔍 Filtered by from_date: {start}")
            except Exception as e:
                print(f"Date parsing error (from_date): {e}")

        if to_date:
            try:
                end = datetime.strptime(to_date, "%Y-%m-%d")
                end = end.replace(hour=23, minute=59, second=59)
                complaints = complaints.filter(date_created__lte=end)
                print(f"🔍 Filtered by to_date: {end}")
            except Exception as e:
                print(f"Date parsing error (to_date): {e}")

        print(f"📊 Total complaints after filtering: {complaints.count()}")

        # ⭐ RETURN FILTERED RESULTS
        serializer = BookServiceComplaintSerializer(complaints, many=True)
        return Response(serializer.data)

    # ===================================================================
    # POST method (unchanged)
    # ===================================================================
    elif request.method == 'POST':
        serializer = BookServiceComplaintSerializer(data=request.data)
        if serializer.is_valid():
            complaint = serializer.save()

            if complaint.customer_email:
                subject = f"Complaint Received - {complaint.complaint_no}"
                message = (
                    f"Dear {complaint.customer_name},\n\n"
                    f"Your complaint ({complaint.complaint_no}) has been registered successfully.\n"
                    f"Issue: {complaint.details}\n"
                    f"Product: {complaint.product_name}\n"
                    f"Our team will contact you soon.\n\n"
                    f"Thank you,\nService Team"
                )
                try:
                    send_email_utf8(subject, message, [complaint.customer_email])
                except Exception as e:
                    print("❌ Failed to send registration email:", e)

            return Response(serializer.data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET', 'PUT'])
def complaint_detail(request, pk):
    try:
        complaint = BookServiceComplaint.objects.get(id=ObjectId(pk))
    except BookServiceComplaint.DoesNotExist:
        return Response({"error": "Complaint not found"}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        serializer = BookServiceComplaintSerializer(complaint)
        return Response(serializer.data)

    elif request.method == 'PUT':
        serializer = BookServiceComplaintSerializer(complaint, data=request.data, partial=True)
        if serializer.is_valid():
            complaint = serializer.save()

            # -----------------------------
            # 🔥 SEND EMAIL + SMS ON COMPLETED
            # -----------------------------
            if complaint.status and complaint.status.lower() == "completed":
                
                # --------------------
                # Get Staff record
                # --------------------
                staff = Employee.objects(name=complaint.assigned_emp_name).first()

                # =====================
                # 📩 EMAIL TO CUSTOMER
                # =====================
                if complaint.customer_email:
                    email_subject_cust = f"Service Completed - {complaint.complaint_no}"
                    email_body_cust = (
                        f"Dear {complaint.customer_name},\n\n"
                        f"Your complaint ({complaint.complaint_no}) has been completed.\n"
                        f"Completed By: {complaint.assigned_emp_name}\n"
                        f"Complaint Details: {complaint.details}\n"
                        f"Payment Method: {complaint.payment_method}\n"
                        f"Remarks: {complaint.remarks}\n\n"
                        f"Thank you for choosing our service.\n"
                        f"V-Desk Service Team"
                    )
                    try:
                        send_email_utf8(email_subject_cust, email_body_cust, [complaint.customer_email])
                        print("📧 CUSTOMER EMAIL SENT")
                    except Exception as e:
                        print("❌ CUSTOMER EMAIL ERROR:", e)


                # =====================
                # 📩 EMAIL TO STAFF
                # =====================
                if staff and staff.gmail:
                    email_subject_staff = f"Job Completed - {complaint.complaint_no}"
                    email_body_staff = (
                        f"Hi {staff.name},\n\n"
                        f"You have successfully completed the complaint.\n\n"
                        f"Complaint No: {complaint.complaint_no}\n"
                        f"Customer: {complaint.customer_name}\n"
                        f"Details: {complaint.details}\n"
                        f"Payment Method: {complaint.payment_method}\n"
                        f"Remarks: {complaint.remarks}\n\n"
                        f"Please report to admin with invoice.\n\n"
                        f"V-Desk Service Admin"
                    )
                    try:
                        send_email_utf8(email_subject_staff, email_body_staff, [staff.gmail])
                        print("📧 STAFF EMAIL SENT")
                    except Exception as e:
                        print("❌ STAFF EMAIL ERROR:", e)


                # ====================
                # 📱 SMS TO CUSTOMER
                # ====================
                # 🔥 FIXED HERE
                if complaint.phone:
                    customer_sms = (
                        f"V-Desk Service:\n"
                        f"Hi {complaint.customer_name}, your complaint {complaint.complaint_no} "
                        f"has been marked completed.\n"
                        f"Details: {complaint.details}\n"
                        f"Payment: {complaint.payment_method}\n"
                        f"Remarks: {complaint.remarks}"
                    )
                    try:
                        send_sms(complaint.phone, customer_sms)
                        print("📩 CUSTOMER SMS SENT")
                    except Exception as e:
                        print("❌ CUSTOMER SMS ERROR:", e)


                # ====================
                # 📱 SMS TO STAFF
                # ====================
                if staff and staff.phone:
                    staff_sms = (
                        f"Job Completed!\n"
                        f"Complaint No: {complaint.complaint_no}\n"
                        f"Customer: {complaint.customer_name}\n"
                        f"Details: {complaint.details}\n"
                        f"Payment: {complaint.payment_method}\n"
                        f"Remarks: {complaint.remarks}"
                    )
                    try:
                        send_sms(staff.phone, staff_sms)
                        print("📩 STAFF SMS SENT")
                    except Exception as e:
                        print("❌ STAFF SMS ERROR:", e)

            return Response(serializer.data)

        print("Serializer errors:", serializer.errors)  # Debug logging
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



# ------------------------------
# ✅ Helper to send UTF-8 Email
# ------------------------------
def send_email_utf8(subject, message, recipient_list):
    subject = subject.replace('\xa0', ' ').strip()
    message = message.replace('\xa0', ' ').strip()
    email = EmailMessage(subject=subject, body=message, from_email=settings.EMAIL_HOST_USER, to=recipient_list)
    email.encoding = 'utf-8'
    email.send(fail_silently=False)


# ------------------------------
# ✅ Update Complaint Status
# ------------------------------
# ------------------------------
# Update Complaint Status with SMS
# ------------------------------
from dateutil import parser as dateutil_parser   # <-- make sure this import is at top


@api_view(['PUT'])
def update_complaint(request, complaint_no):
    try:
        complaint = BookServiceComplaint.objects.get(complaint_no=complaint_no)
    except BookServiceComplaint.DoesNotExist:
        return Response({"error": "Complaint not found"}, status=404)

    complaint.status = request.data.get("status", complaint.status)
    if complaint.status:
        complaint.status = complaint.status.strip().lower()

    complaint.payment_method = request.data.get("payment_method", complaint.payment_method)
    complaint.remarks = request.data.get("remarks", complaint.remarks)
    complaint.details = request.data.get("details", complaint.details)
    complaint.assigned_emp_name = request.data.get("staff_name", complaint.assigned_emp_name)

    payment_done = request.data.get("payment_done")
    if payment_done is not None:
        complaint.payment_done = payment_done

    due_date_raw = request.data.get("due_date")
    if due_date_raw:
        try:
            due_dt = dateutil_parser.parse(due_date_raw)
            complaint.due_date = due_dt
        except Exception as e:
            print("❌ Failed to parse due_date:", e)

    complaint.save()
    return Response({"message": "Complaint updated successfully"})



# ------------------------------
# ✅ Send Email API
# ------------------------------
@api_view(['POST'])
def send_email(request):
    to = request.data.get('to')
    subject = request.data.get('subject')
    message = request.data.get('message')

    if not all([to, subject, message]):
        return Response({"error": "All fields are required"}, status=400)

    try:
        send_email_utf8(subject, message, [to])
        SentEmail(to=to, subject=subject, message=message).save()
        return Response({"success": True, "message": "Email sent successfully"})
    except Exception as e:
        return Response({"success": False, "error": str(e)}, status=500)


# ------------------------------
# ✅ Get All Complaints
# ------------------------------
@api_view(['GET'])
def get_complaints(request):
    complaints = BookServiceComplaint.objects.all()
    serializer = BookServiceComplaintSerializer(complaints, many=True)
    return Response(serializer.data)


# ------------------------------
# ✅ Book Service (Complaint Creation)
# ------------------------------
from rest_framework.views import APIView

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from datetime import datetime
from .models import BookServiceComplaint


# ------------------------------
# ✅ Create New Complaint
# ------------------------------
class BookServiceCreateView(APIView):
    def get(self, request):
        # ---- FILTERS ----
        qs = BookServiceComplaint.objects.all()

        if request.GET.get("complaint_no"):
            qs = qs.filter(complaint_no__icontains=request.GET["complaint_no"])

        if request.GET.get("customer_name"):
            qs = qs.filter(customer_name__icontains=request.GET["customer_name"])

        if request.GET.get("staff_name"):
            qs = qs.filter(assigned_emp_name__icontains=request.GET["staff_name"])

        # Status filter (handle "all" properly)
        status_filter = request.GET.get("status")
        if status_filter and status_filter.lower() != "all":
            qs = qs.filter(status__iexact=status_filter)

        # Date filters with better error handling
        from_date = request.GET.get("from_date")
        if from_date:
            try:
                # Handle different date formats
                if len(from_date) == 10:  # YYYY-MM-DD format
                    start = datetime.strptime(from_date, "%Y-%m-%d")
                else:
                    start = datetime.strptime(from_date, "%Y-%m-%d %H:%M:%S")
                qs = qs.filter(date_created__gte=start)
            except Exception as e:
                pass

        to_date = request.GET.get("to_date")
        if to_date:
            try:
                # Handle different date formats
                if len(to_date) == 10:  # YYYY-MM-DD format
                    end = datetime.strptime(to_date, "%Y-%m-%d")
                    end = end.replace(hour=23, minute=59, second=59)
                else:
                    end = datetime.strptime(to_date, "%Y-%m-%d %H:%M:%S")
                qs = qs.filter(date_created__lte=end)
            except Exception as e:
                pass

        # ---- RETURN FILTERED RESULTS ----
        serializer = BookServiceComplaintSerializer(qs, many=True)
        return Response(serializer.data)

    def post(self, request):
        data = request.data.copy()

        # 🔥 Auto-generate complaint number
        complaint_no = generate_complaint_no()
        data["complaint_no"] = complaint_no

        # ✅ customer_id is OPTIONAL & MANUAL
        customer_id = data.get("customer_id")

        if customer_id:
            # Validate customer_id exists
            customer = ClientDetails.objects(customer_id=customer_id).first()
            if not customer:
                return Response(
                    {
                        "success": False,
                        "error": "Invalid customer_id. Customer not found."
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )
        else:
            # Explicitly allow empty customer_id
            data["customer_id"] = None

        # 🔥 Fetch product_name using product_id
        product_id = data.get("product_id")
        if product_id:
            product = Product.objects(id=product_id).first()
            if not product:
                return Response(
                    {"success": False, "error": "Invalid product selected"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            data["product_name"] = product.product_name
        else:
            data["product_name"] = ""

        # 📸 Handle warranty photo upload
        if 'warranty_photo' in request.FILES:
            warranty_file = request.FILES['warranty_photo']

            if warranty_file.content_type not in ["image/jpeg", "image/png", "image/jpg"]:
                return Response(
                    {"success": False, "error": "Only JPG/PNG images allowed"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            ext = os.path.splitext(warranty_file.name)[1]
            filename = f"warranty_photos/{complaint_no}_warranty{ext}"
            path = default_storage.save(filename, warranty_file)

            data["warranty_photo"] = {
                "url": request.build_absolute_uri(settings.MEDIA_URL + path),
                "filename": warranty_file.name,
                "uploaded_at": datetime.utcnow()
            }

        serializer = BookServiceComplaintSerializer(data=data)

        if serializer.is_valid():
            serializer.save()
            return Response(
                {
                    "success": True,
                    "message": "Complaint created successfully",
                    "complaint_no": complaint_no
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            {"success": False, "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )


# from datetime import datetime
# from rest_framework.views import APIView
# from rest_framework.response import Response
# from rest_framework import status
# from empmanage.models import Employee
# from .models import BookServiceComplaint


# class AssignStaffToComplaintView(APIView):
#     def post(self, request):
#         complaint_no = request.data.get("complaint_no")
#         emp_id = request.data.get("emp_id")

#         if not complaint_no or not emp_id:
#             return Response(
#                 {"success": False, "error": "complaint_no and emp_id required"},
#                 status=400
#             )

#         complaint = BookServiceComplaint.objects(
#             complaint_no=complaint_no
#         ).first()

#         if not complaint:
#             return Response(
#                 {"success": False, "error": "Complaint not found"},
#                 status=404
#             )

#         # ✅ Fetch ONLY HARDWARE employee
#         employee = Employee.objects(
#             emp_id=emp_id,
#             department__iexact="HARDWARE",
#             is_removed=False,
#             is_verified=True
#         ).first()

#         if not employee:
#             return Response(
#                 {"success": False, "error": "Invalid hardware employee"},
#                 status=403
#             )

#         # ✅ Assign complaint
#         complaint.assigned = True
#         complaint.status = "pending"
#         complaint.assigned_at = datetime.utcnow()
#         complaint.assigned_emp_id = employee.emp_id
#         complaint.assigned_emp_name = employee.name
#         complaint.save()

#         return Response({
#             "success": True,
#             "message": f"Complaint assigned to {employee.name}",
#             "emp_id": employee.emp_id
#         }, status=200)


class AssignStaffToComplaintView(APIView):
    def post(self, request):
        try:
            complaint_no = request.data.get("complaint_no")
            staff_name = request.data.get("staff_name")

            if not complaint_no or not staff_name:
                return Response({"success": False, "error": "Missing complaint_no or staff_name"}, status=400)

            # Fetch complaint
            complaint = BookServiceComplaint.objects(complaint_no=complaint_no).first()
            if not complaint:
                return Response({"success": False, "error": "Complaint not found"}, status=404)

            # Fetch staff
            employee = Employee.objects(name=emp_name).first()
            if not employee:
                return Response({"success": False, "error": "Staff not found"}, status=404)

            # Update complaint assignment
            complaint.staff_name = staff_name
            complaint.status = "pending"
            complaint.assigned = True
            complaint.assigned_at = datetime.utcnow()
            complaint.save()

            # EMAILS
            customer_email = complaint.customer_email
            staff_email = staff.email
            emails_sent = []
            sms_sent = []

            """
            -----------------------------
            📩 EMAIL TO STAFF
            -----------------------------
            """
            if staff_email:
                subject_staff = f"New Complaint Assigned - {complaint.complaint_no}"
                message_staff = (
                    f"Hi {staff.name},\n\n"
                    f"You have been assigned a new complaint.\n\n"
                    f"Complaint No: {complaint.complaint_no}\n"
                    f"Customer: {complaint.customer_name}\n"
                    f"Phone: {complaint.phone}\n"
                    f"Address: {complaint.address}\n"
                    f"Issue: {complaint.details}\n\n"
                    f"Please attend to this service as soon as possible.\n\n"
                    f"Best regards,\nService Admin"
                )
                try:
                    send_email_utf8(subject_staff, message_staff, [staff_email])
                    emails_sent.append(staff_email)
                except Exception as e:
                    print("❌ Staff email failed:", e)

            """
            -----------------------------
            📩 EMAIL TO CUSTOMER
            -----------------------------
            """
            if customer_email:
                subject_customer = f"Service Staff Assigned - {complaint.complaint_no}"
                message_customer = (
                    f"Dear {complaint.customer_name},\n\n"
                    f"A service staff has been assigned to your complaint ({complaint.complaint_no}).\n\n"
                    f"Staff Details:\n"
                    f"Name: {staff.name}\n"
                    f"Phone: {staff.phone}\n"
                    f"Location: {staff.location}\n"
                    f"Email: {staff.email}\n\n"
                    f"Our team will contact you shortly.\n\n"
                    f"Thank you,\nService Team"
                )
                try:
                    send_email_utf8(subject_customer, message_customer, [customer_email])
                    emails_sent.append(customer_email)
                except Exception as e:
                    print("❌ Customer email failed:", e)

            """
            -----------------------------
            📱 SMS TO STAFF (existing send_sms)
            -----------------------------
            """
            staff_sms = (
                f"New Complaint Assigned!\n"
                f"Complaint No: {complaint.complaint_no}\n"
                f"Customer: {complaint.customer_name}\n"
                f"Complaint Details: {complaint.details}\n"
                f"Phone: {complaint.phone}\n"
                f"Address: {complaint.address}"
            )

            try:
                send_sms(staff.phone, staff_sms)
                sms_sent.append(staff.phone)
            except Exception as e:
                print("❌ Staff SMS failed:", e)

            """
            -----------------------------
            📱 SMS TO CUSTOMER (existing send_sms)
            -----------------------------
            """
            customer_sms = (
                f"V-Desk Water Purifier Service:\n"
                f"Hi {complaint.customer_name}, your service request ({complaint.complaint_no}) "
                f"is assigned to {staff.name}. Contact: {staff.phone}"
            )

            try:
                send_sms(complaint.phone, customer_sms)
                sms_sent.append(complaint.phone)
            except Exception as e:
                print("❌ Customer SMS failed:", e)

            # Final Response
            return Response({
                "success": True,
                "message": f"Complaint {complaint_no} assigned to {staff_name}",
                "emails_sent": emails_sent,
                "sms_sent": sms_sent
            }, status=200)

        except Exception as e:
            traceback.print_exc()
            return Response({"success": False, "error": str(e)}, status=500)

def sanitize(value: str):
    if not value:
        return ""
    allowed = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 -_"
    clean = "".join(ch for ch in value if ch in allowed)
    clean = " ".join(clean.split())
    return clean.upper()


class AssignStaffToComplaintView(APIView):
    def post(self, request):
        try:
            complaint_no = request.data.get("complaint_no")
            staff_name = request.data.get("staff_name")

            if not complaint_no or not staff_name:
                return Response({"success": False, "error": "Missing complaint_no or staff_name"}, status=400)

            # Fetch complaint
            complaint = BookServiceComplaint.objects(complaint_no=complaint_no).first()
            if not complaint:
                return Response({"success": False, "error": "Complaint not found"}, status=404)

            # Fetch staff
            staff = Staff.objects(name=staff_name).first()
            if not staff:
                return Response({"success": False, "error": "Staff not found"}, status=404)

            # Update complaint assignment
            complaint.staff_name = staff_name
            complaint.status = "pending"
            complaint.assigned = True
            complaint.assigned_at = datetime.utcnow()
            complaint.save()

            # EMAILS
            customer_email = complaint.customer_email
            staff_email = staff.email
            emails_sent = []
            sms_sent = []


            # ----------------------------------
            # 📩 EMAIL TO STAFF (NO CHANGE)
            # ----------------------------------
            if staff_email:
                subject_staff = f"New Complaint Assigned - {complaint.complaint_no}"
                message_staff = (
                    f"Hi {staff.name},\n\n"
                    f"You have been assigned a new complaint.\n\n"
                    f"Complaint No: {complaint.complaint_no}\n"
                    f"Customer: {complaint.customer_name}\n"
                    f"Phone: {complaint.phone}\n"
                    f"Address: {complaint.address}\n"
                    f"Issue: {complaint.details}\n\n"
                    f"Please attend to this service as soon as possible.\n\n"
                    f"Best regards,\nService Admin"
                )
                try:
                    send_email_utf8(subject_staff, message_staff, [staff_email])
                    emails_sent.append(staff_email)
                except Exception as e:
                    print("❌ Staff email failed:", e)


            # ----------------------------------
            # 📩 EMAIL TO CUSTOMER (NO CHANGE)
            # ----------------------------------
            if customer_email:
                subject_customer = f"Service Staff Assigned - {complaint.complaint_no}"
                message_customer = (
                    f"Dear {complaint.customer_name},\n\n"
                    f"A service staff has been assigned to your complaint ({complaint.complaint_no}).\n\n"
                    f"Staff Details:\n"
                    f"Name: {staff.name}\n"
                    f"Phone: {staff.phone}\n"
                    f"Location: {staff.location}\n"
                    f"Email: {staff.email}\n\n"
                    f"Our team will contact you shortly.\n\n"
                    f"Thank you,\nService Team"
                )
                try:
                    send_email_utf8(subject_customer, message_customer, [customer_email])
                    emails_sent.append(customer_email)
                except Exception as e:
                    print("❌ Customer email failed:", e)


            # ----------------------------------
            # 📱 DLT SMS TO CUSTOMER (BSNL API TEMPLATE ONLY)
            # ----------------------------------
            try:
                customername = sanitize(complaint.customer_name)
                complaintno  = sanitize(complaint.complaint_no)

                # DEBUG
                print("DEBUG ORIGINAL CUSTOMER:", repr(complaint.customer_name))
                print("DEBUG SANITIZED CUSTOMER:", repr(customername))

                # NO CUSTOM MESSAGE TEXT — LET BSNL TEMPLATE WORK
                sms_resp = send_bsnl_sms(
                    mobile=complaint.phone,
                    customername=customername,
                    complaintno=complaintno
                )

                sms_sent.append(complaint.phone)
                print("📩 CUSTOMER BSNL SMS:", sms_resp)

            except Exception as e:
                print("❌ CUSTOMER BSNL SMS ERROR:", e)


            # ----------------------------------
            # 📱 DLT SMS TO STAFF (USING SAME TEMPLATE)
            # ----------------------------------
            try:
                staffname   = sanitize(staff.name)
                complaintno = sanitize(complaint.complaint_no)

                # NO CUSTOM MESSAGE TEXT — SAME TEMPLATE
                sms_resp2 = send_bsnl_sms(
                    mobile=staff.phone,
                    customername=staffname,
                    complaintno=complaintno
                )

                sms_sent.append(staff.phone)
                print("📩 STAFF BSNL SMS:", sms_resp2)

            except Exception as e:
                print("❌ STAFF BSNL SMS ERROR:", e)


            # ----------------------------------
            # ✔ FINAL RESPONSE
            # ----------------------------------
            return Response({
                "success": True,
                "message": f"Complaint {complaint_no} assigned to {staff_name}",
                "emails_sent": emails_sent,
                "sms_sent": sms_sent
            }, status=200)

        except Exception as e:
            traceback.print_exc()
            return Response({"success": False, "error": str(e)}, status=500)


from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from empmanage.models import Employee
from .models import BookServiceComplaint


class SelectStaffListView(APIView):
    def get(self, request):
        mode = request.GET.get("mode", "available")

        # -------------------
        # ✅ AVAILABLE STAFF
        # -------------------
        if mode == "available":

            # Employees who already have pending complaints
            busy_emp_ids = BookServiceComplaint.objects(
                status="pending",
                assigned=True,
                assigned_emp_id__ne=None
            ).distinct("assigned_emp_id")

            # Free hardware employees (include both verified and unverified)
            available_staffs = Employee.objects(
                department__iexact="HARDWARE",
                is_removed=False,
                emp_id__nin=busy_emp_ids
            )

            data = []
            for emp in available_staffs:
                data.append({
                    "emp_id": emp.emp_id,
                    "name": emp.name,
                    "phone": emp.phone,
                    "location": emp.department,
                    "photo_url": ""  # keep empty like old logic
                })

            return Response(data, status=status.HTTP_200_OK)

        # -------------------
        # ⏳ PENDING STAFF
        # -------------------
        elif mode == "pending":

            assignments = BookServiceComplaint.objects(
                status="pending",
                assigned=True,
                assigned_emp_id__ne=None
            )

            grouped_data = {}

            for a in assignments:
                emp = Employee.objects(
                    emp_id=a.assigned_emp_id,
                    department__iexact="HARDWARE",
                    is_removed=False
                ).first()

                if not emp:
                    continue

                if emp.emp_id not in grouped_data:
                    grouped_data[emp.emp_id] = {
                        "emp_id": emp.emp_id,
                        "name": emp.name,
                        "phone": emp.phone,
                        "location": emp.department,
                        "photo_url": "",
                        "complaints": []
                    }

                grouped_data[emp.emp_id]["complaints"].append({
                    "complaint_no": a.complaint_no,
                    "customer_address": a.address,
                    "customer_phone": a.phone,
                    "assigned_at": a.assigned_at
                })

            return Response(list(grouped_data.values()), status=status.HTTP_200_OK)

        # -------------------
        # ❌ INVALID MODE
        # -------------------
        return Response(
            {"error": "Invalid mode. Use 'available' or 'pending'"},
            status=status.HTTP_400_BAD_REQUEST
        )


from rest_framework.decorators import api_view
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from empmanage.models import Employee, RemovedUser, OldEmployee


# ===============================
# ACTIVE HARDWARE EMPLOYEES
# ===============================
@api_view(["GET"])
def hardware_employee_list(request):
    try:
        employees = Employee.objects(
            department__iexact="Hardware",
            is_removed=False,
            is_verified__in=[True, False]
        )

        data = []
        for e in employees:
            data.append({
                "id": str(e.id),
                "emp_id": e.emp_id,
                "name": e.name,
                "email": e.gmail,
                "phone": e.phone,
                "department": e.department
            })

        return Response(data, status=status.HTTP_200_OK)

    except Exception as e:
        return Response(
            {"error": "Failed to fetch hardware employees", "details": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# ===============================
# REMOVED HARDWARE EMPLOYEES
# ===============================
class RemovedHardwareUsersView(APIView):
    def get(self, request):
        try:
            removed_users = RemovedUser.objects(department__iexact="Hardware")

            data = []
            for r in removed_users:
                data.append({
                    "id": str(r.id),
                    "emp_id": r.emp_id,
                    "name": r.name,
                    "email": r.email,
                    "role": r.role,
                    "department": r.department,
                    "removed_by": r.removed_by,
                    "removed_at": r.removed_at or r.removed_date
                })

            return Response(data, status=status.HTTP_200_OK)

        except Exception as e:
            return Response(
                {"error": "Failed to fetch removed hardware users", "details": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


# ===============================
# RESTORE HARDWARE EMPLOYEE
# ===============================
@api_view(["POST"])
def restore_hardware_employee(request, removed_user_id):
    try:
        removed_user = RemovedUser.objects.get(emp_id=removed_user_id)

        # Ensure only hardware department employees are restored
        if removed_user.department.lower() != "hardware":
            return Response(
                {"error": "Only hardware department employees can be restored through this endpoint"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Optional: store history
        OldEmployee.objects.create(
            emp_id=removed_user.emp_id,
            name=removed_user.name,
            email=removed_user.email,
            department=removed_user.department,
            role=removed_user.role,
            removed_by=removed_user.removed_by,
            removed_at=removed_user.removed_at or removed_user.removed_date
        )

        # Restore to Employee table - update existing employee
        employee = Employee.objects(emp_id=removed_user.emp_id).first()
        if employee:
            employee.is_removed = False
            employee.is_verified = True
            employee.save()
        else:
            # If not found, create new (fallback)
            Employee.objects.create(
                emp_id=removed_user.emp_id,
                name=removed_user.name,
                gmail=removed_user.email,
                department=removed_user.department,
                role=removed_user.role,
                is_removed=False,
                is_verified=True
            )

        # Remove from RemovedUser
        removed_user.delete()

        return Response(
            {"message": "Hardware employee restored successfully"},
            status=status.HTTP_200_OK
        )

    except RemovedUser.DoesNotExist:
        return Response(
            {"error": "Removed hardware employee not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    except Exception as e:
        return Response(
            {"error": "Failed to restore hardware employee", "details": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['GET'])
def get_employee(request, emp_id):
    employee = Employee.objects(emp_id=emp_id).first()
    if not employee:
        return Response({"error": "Employee not found"}, status=404)

    data = {
        "emp_id": employee.emp_id,
        "name": employee.name,
        "email": employee.gmail,
        "department": employee.department,
        "phone": getattr(employee, 'phone', employee.gmail),  # fallback to gmail if no phone field
        "location": getattr(employee, 'location', employee.department),  # fallback to department if no location
    }
    return Response(data)

# @api_view(['POST'])
# def restore_employee(request, emp_id):
#     removed_user = RemovedUser.objects(emp_id=emp_id).first()
#     if not removed_user:
#         return Response({"error": "Removed employee not found"}, status=404)

#     # Create new employee
#     Employee(
#         emp_id=removed_user.emp_id,
#         name=removed_user.name,
#         gmail=removed_user.email,
#         role=removed_user.role,
#         department=removed_user.department,
#         password="restored",  # default password, should be changed
#         is_verified=True,
#         is_removed=False
#     ).save()

#     # Delete from removed users
#     removed_user.delete()

#     return Response({"message": "Employee restored successfully"}, status=200)

# @api_view(["POST"])
# def remove_employee(request, emp_id):
#     removed_by = request.data.get("removed_by", "Admin")

#     employee = Employee.objects(emp_id=emp_id).first()
#     if not employee:
#         return Response({"error": "Employee not found"}, status=404)

#     # Store removed user
#     RemovedUser(
#         emp_id=employee.emp_id,
#         name=employee.name,
#         email=employee.gmail,
#         role=employee.role,
#         department=employee.department,
#         removed_by=removed_by,
#         removed_at=timezone.now()
#     ).save()

#     # HARD delete from Employee table
#     employee.delete()

#     return Response({"message": "Employee removed successfully"}, status=200)

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from datetime import datetime
from empmanage.models import Employee
from .models import BookServiceComplaint


class AssignStaffToComplaintView(APIView):
    def post(self, request):
        complaint_no = request.data.get("complaint_no")
        emp_id = request.data.get("emp_id")

        # -----------------------------
        # Validate Input
        # -----------------------------
        if not complaint_no or not emp_id:
            return Response(
                {"success": False, "error": "complaint_no and emp_id are required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # -----------------------------
        # Fetch Complaint (by complaint_no)
        # -----------------------------
        complaint = BookServiceComplaint.objects(
            complaint_no=complaint_no
        ).first()

        if not complaint:
            return Response(
                {"success": False, "error": "Complaint not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        # -----------------------------
        # Block Re-assignment (STRICT)
        # -----------------------------
        if complaint.assigned:
            return Response(
                {
                    "success": False,
                    "error": "Complaint already assigned",
                    "assigned_emp_id": complaint.assigned_emp_id,
                    "assigned_at": complaint.assigned_at
                },
                status=status.HTTP_409_CONFLICT
            )

        # -----------------------------
        # Fetch HARDWARE Employee (include both verified and unverified)
        # -----------------------------
        employee = Employee.objects(
            emp_id=emp_id,
            department__iexact="HARDWARE",
            is_removed=False
        ).first()

        if not employee:
            return Response(
                {"success": False, "error": "Invalid or inactive hardware employee"},
                status=status.HTTP_403_FORBIDDEN
            )

        # -----------------------------
        # Assign Complaint (SINGLE SOURCE)
        # -----------------------------
        complaint.assigned = True
        complaint.status = "pending"
        complaint.assigned_at = datetime.utcnow()
        complaint.assigned_emp_id = employee.emp_id
        complaint.assigned_emp_name = employee.name
        complaint.save()

        return Response(
            {
                "success": True,
                "message": f"Complaint assigned to {employee.name}",
                "assigned_emp_id": employee.emp_id,
                "assigned_emp_name": employee.name
            },
            status=status.HTTP_200_OK
        )


# ------------------------------------
#   Get Customer By Phone (for auto-fill)
# ------------------------------------
@api_view(['GET'])
def get_customer_by_phone(request):
    phone = request.GET.get('phone')
    print("Received phone:", phone)

    if not phone:
        return Response({"error": "Phone number is required"}, status=400)

    # Step 1: Find Client by phone
    client = ClientDetails.objects(phone=phone).first()

    if not client:
        return Response(
            {"found": False, "message": "Customer not found"},
            status=200
        )

    # Step 2: Get all complaints for this client
    complaints = BookServiceComplaint.objects(phone=phone)

    # Step 3: Format response
    complaint_list = []
    for c in complaints:
        complaint_list.append({
            "complaint_no": c.complaint_no,
            "product_name": c.product_name,
            "details": c.details,
            "status": c.status,
            "assigned": c.assigned,
            "staff_name": c.assigned_emp_name,
            "assigned_at": c.assigned_at,
            "payment_method": c.payment_method,
            "remarks": c.remarks,
            "date_created": c.date_created
        })
        print("Complaint Added:",complaint_list[-1])

    return Response({
        "found": True,
        "customer_id": client.customer_id,
        "customer_name": client.customer_name,
        "customer_email": client.customer_email,
        "address": client.address,
        "customer_type": client.customer_type,
        "complaints": complaint_list
    })


# ------------------------------------
#   Get Customer By ID (for auto-fill)
# ------------------------------------
@api_view(['GET'])
def get_customer_by_id(request):
    customer_id = request.GET.get('customer_id')
    print("Received customer_id:", customer_id)

    if not customer_id:
        return Response({"error": "Customer ID is required"}, status=400)

    # Step 1: Find Client by customer_id
    client = ClientDetails.objects(customer_id=customer_id).first()

    if not client:
        return Response(
            {"found": False, "message": "Customer not found"},
            status=200
        )

    # Step 2: Get all complaints for this client
    complaints = BookServiceComplaint.objects(phone=client.phone)

    # Step 3: Format response
    complaint_list = []
    for c in complaints:
        complaint_list.append({
            "complaint_no": c.complaint_no,
            "product_name": c.product_name,
            "details": c.details,
            "status": c.status,
            "assigned": c.assigned,
            "staff_name": c.assigned_emp_name,
            "assigned_at": c.assigned_at,
            "payment_method": c.payment_method,
            "remarks": c.remarks,
            "date_created": c.date_created
        })
        print("Complaint Added:",complaint_list[-1])

    return Response({
        "found": True,
        "customer_id": client.customer_id,
        "customer_name": client.customer_name,
        "customer_email": client.customer_email,
        "address": client.address,
        "customer_type": client.customer_type,
        "complaints": complaint_list
    })

# ------------------------------------
#   Customer List (GET /customers/)
# ------------------------------------
@api_view(['GET'])
def customer_list(request):
    customer_type = request.GET.get('type')

    # Get customers from ClientDetails
    if customer_type and customer_type != 'all':
        client_customers = ClientDetails.objects(customer_type=customer_type)
    else:
        client_customers = ClientDetails.objects.all()

    # Get unique customers from BookServiceComplaint (who might not be in ClientDetails)
    if customer_type and customer_type != 'all':
        complaint_customers = BookServiceComplaint.objects(customer_type=customer_type)
    else:
        complaint_customers = BookServiceComplaint.objects.all()
    unique_complaint_customers = {}

    for complaint in complaint_customers:
        phone = complaint.phone
        if phone not in unique_complaint_customers:
            # Check if this phone already exists in ClientDetails
            existing_client = ClientDetails.objects(phone=phone).first()
            if not existing_client:
                # Create a temporary customer entry from complaint data
                unique_complaint_customers[phone] = {
                    "customer_id": complaint.customer_id if complaint.customer_id else None,
                    "customer_name": complaint.customer_name,
                    "customer_email": complaint.customer_email or "",
                    "phone": phone,
                    "address": complaint.address,
                    "customer_type": complaint.customer_type,  # Use the actual customer_type from the complaint
                }

    # Combine both lists
    result = []
    for client in client_customers:
        result.append(ClientDetailsSerializer(client).data)

    # Add complaint-only customers
    result.extend(unique_complaint_customers.values())

    return Response(result)


# ------------------------------------
#   Create Customer (Django API)
# ------------------------------------
@api_view(['POST'])
def create_customer(request):
    customer_id = request.data.get("customer_id", "").strip()
    customer_name = request.data.get("customer_name")
    customer_email = request.data.get("customer_email", "")
    phone = request.data.get("phone")
    address = request.data.get("address")
    customer_type = request.data.get("customer_type", "our_customer")

    if not customer_name or not phone or not address:
        return Response({"error": "Customer name, phone, and address are required"}, status=400)

    # Check if customer already exists by phone
    existing = ClientDetails.objects(phone=phone).first()
    if existing:
        return Response({"error": "Customer with this phone number already exists"}, status=400)

    # Check if customer_id already exists (if provided)
    if customer_id:
        existing_id = ClientDetails.objects(customer_id=customer_id).first()
        if existing_id:
            return Response({"error": "Customer ID already exists"}, status=400)

    try:
        client = ClientDetails(
            customer_id=customer_id if customer_id else None,
            customer_name=customer_name,
            customer_email=customer_email,
            phone=phone,
            address=address,
            customer_type=customer_type
        )
        client.save()
        return Response({"success": True, "message": "Customer created successfully"}, status=201)
    except Exception as e:
        print("Customer save error:", e)
        return Response({"error": str(e)}, status=400)

# ------------------------------------
#   Product Management
# ------------------------------------
@api_view(['GET'])
def product_list(request):
    products = Product.objects.all().order_by('-created_at')
    data = []
    for p in products:
        data.append({
            "id": str(p.id),
            "product_name": p.product_name,
            "description": p.description,
            "created_at": p.created_at,
            "updated_at": p.updated_at
        })
    return Response(data)

@api_view(['POST'])
def create_product(request):
    product_name = request.data.get("product_name")
    description = request.data.get("description", "")

    if not product_name:
        return Response({"error": "Product name is required"}, status=400)

    # Check if product already exists
    existing = Product.objects(product_name=product_name).first()
    if existing:
        return Response({"error": "Product with this name already exists"}, status=400)

    try:
        product = Product(
            product_name=product_name,
            description=description
        )
        product.save()
        return Response({
            "success": True,
            "message": "Product created successfully",
            "product": {
                "id": str(product.id),
                "product_name": product.product_name,
                "description": product.description,
                "created_at": product.created_at,
                "updated_at": product.updated_at
            }
        }, status=201)
    except Exception as e:
        print("Product save error:", e)
        return Response({"error": str(e)}, status=400)

@api_view(['PUT'])
def update_product(request, product_id):
    product = Product.objects(id=product_id).first()
    if not product:
        return Response({"error": "Product not found"}, status=404)

    product_name = request.data.get("product_name", product.product_name)
    description = request.data.get("description", product.description)

    if not product_name:
        return Response({"error": "Product name is required"}, status=400)

    # Check if another product with same name exists
    existing = Product.objects(product_name=product_name).first()
    if existing and str(existing.id) != product_id:
        return Response({"error": "Product with this name already exists"}, status=400)

    try:
        product.product_name = product_name
        product.description = description
        product.updated_at = datetime.utcnow()
        product.save()
        return Response({
            "success": True,
            "message": "Product updated successfully",
            "product": {
                "id": str(product.id),
                "product_name": product.product_name,
                "description": product.description,
                "created_at": product.created_at,
                "updated_at": product.updated_at
            }
        })
    except Exception as e:
        print("Product update error:", e)
        return Response({"error": str(e)}, status=400)

@api_view(['DELETE'])
def delete_product(request, product_id):
    product = Product.objects(id=product_id).first()
    if not product:
        return Response({"error": "Product not found"}, status=404)

    try:
        product.delete()
        return Response({"success": True, "message": "Product deleted successfully"})
    except Exception as e:
        print("Product delete error:", e)
        return Response({"error": str(e)}, status=400)
