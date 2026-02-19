# views.py

# -----------------------------
# Standard Library
# -----------------------------
import json
import math
import random
import hashlib
import traceback
import pytz
from datetime import datetime,timezone, timedelta, time as dtime

# -----------------------------
# Django
# -----------------------------
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.utils.decorators import method_decorator
from django.utils import timezone
from django.views import View
from django.conf import settings
from django.core.mail import send_mail, BadHeaderError
from django.contrib.auth.hashers import check_password, make_password

# -----------------------------
# Django REST Framework
# -----------------------------
from rest_framework.decorators import api_view
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

# -----------------------------
# Third-Party
# -----------------------------
from pymongo import MongoClient, DESCENDING
from bson.objectid import ObjectId
import mongoengine as me


# -----------------------------
# Local (your app)
# -----------------------------
from .models import *
from .serializers import *



from geopy.geocoders import Nominatim

geolocator = Nominatim(user_agent="site_app")

def reverse_geocode(lat, lng):
    try:
        location = geolocator.reverse(f"{lat}, {lng}", language="en")
        return location.address if location else None
    except:
        return None

otp_storage = {}
# Signup with OTP send
# Signup with OTP send & verify
class SignupView(APIView):
    def post(self, request):
        step = request.data.get("step", "send_otp")

        # ✅ Step 1: Send Email OTP
        if step == "send_otp":
            gmail = request.data.get("gmail")
            if not gmail:
                return Response({"error": "Email is required"}, status=status.HTTP_400_BAD_REQUEST)

            # Check if email already exists
            if Employee.objects.filter(gmail=gmail).count() > 0:
                return Response({"error": "Email already registered"}, status=status.HTTP_400_BAD_REQUEST)

            # Generate OTP
            otp = random.randint(100000, 999999)
            otp_storage[gmail] = {
                "otp": otp, 
                "data": request.data, 
                "verified": False,
                "phone_verified": False
            }

            print(f"[DEBUG] Sending OTP {otp} to {gmail}")
            print(f"[DEBUG] From email: {settings.EMAIL_HOST_USER}")

            try:
                send_mail(
                    subject="Your Signup OTP",
                    message=f"Your OTP is: {otp}",
                    from_email=settings.EMAIL_HOST_USER,
                    recipient_list=[gmail],
                    fail_silently=False
                )
                print("[DEBUG] OTP email sent successfully")
                return Response({"message": "OTP sent to your email"}, status=status.HTTP_200_OK)
            except BadHeaderError:
                return Response({"error": "Invalid email header"}, status=status.HTTP_400_BAD_REQUEST)
            except Exception as e:
                print(f"[ERROR] Email send failed: {e}")
                return Response({"error": f"Failed to send OTP: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # ✅ Step 2: Verify Email OTP
        elif step == "verify_otp":
            gmail = request.data.get("gmail")
            if not gmail:
                return Response({"error": "Email is required"}, status=status.HTTP_400_BAD_REQUEST)

            try:
                otp = int(request.data.get("otp"))
            except:
                return Response({"error": "Invalid OTP format"}, status=status.HTTP_400_BAD_REQUEST)

            if gmail not in otp_storage or otp_storage[gmail]["otp"] != otp:
                return Response({"error": "Invalid OTP"}, status=status.HTTP_400_BAD_REQUEST)

            otp_storage[gmail]["verified"] = True
            return Response({"message": "OTP verified successfully"}, status=status.HTTP_200_OK)

        # ✅ Step 3: Set Password & Create User
        elif step == "set_password":
            gmail = request.data.get("gmail")
            if not gmail:
                return Response({"error": "Email is required"}, status=status.HTTP_400_BAD_REQUEST)

            if gmail not in otp_storage or not otp_storage[gmail].get("verified"):
                return Response({"error": "OTP not verified"}, status=status.HTTP_400_BAD_REQUEST)

            user_data = otp_storage[gmail]["data"]

            # Add required fields from request
            user_data["password"] = request.data.get("password")
            user_data["confirm_password"] = request.data.get("confirm_password")  
            user_data["name"] = request.data.get("name")
            user_data["emp_id"] = request.data.get("emp_id")
            user_data["role"] = request.data.get("role")   
            user_data["department"] = request.data.get("department")
            user_data["gmail"] = gmail  # Use gmail instead of email

            serializer = EmployeeSerializer(data=user_data)
            if serializer.is_valid():
                try:
                    emp = serializer.save()
                    emp.is_verified = True
                    emp.save()
                    del otp_storage[gmail]
                    return Response({"message": "Signup successful"}, status=status.HTTP_201_CREATED)
                except me.errors.NotUniqueError as e:
                    if 'emp_id' in str(e):
                        return Response({"error": "Employee ID already exists"}, status=status.HTTP_400_BAD_REQUEST)
                    if 'gmail' in str(e):
                        return Response({"error": "Email already registered"}, status=status.HTTP_400_BAD_REQUEST)
                    return Response({"error": "A user with these details already exists."}, status=status.HTTP_400_BAD_REQUEST)

            print("[DEBUG] Serializer errors:", serializer.errors)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        # ✅ Step 1c: Send Phone OTP
        elif step == "send_phone_otp":
            phone = request.data.get("phone")
            if not phone:
                return Response({"error": "Phone number is required"}, status=status.HTTP_400_BAD_REQUEST)

            # Generate OTP
            otp = random.randint(100000, 999999)
            
            # Use MongoEngine approach - delete existing and create new
            PhoneOTP.objects(phone=phone).delete()
            PhoneOTP(phone=phone, otp=otp).save()
            from json import JSONDecodeError
            # Send BSNL SMS OTP
            try:
                from user.utils.bsnl_sms import send_otp_sms
                send_otp_sms(phone, otp)
                return Response({
                    "message": "OTP sent to phone"
                }, status=status.HTTP_200_OK)
            except JSONDecodeError:
    # ✅ SMS sent but BSNL returned empty / non-JSON
                return Response(
        {"message": "OTP sent to phone"},
        status=status.HTTP_200_OK
    )
            except Exception as e:
                print("SMS ERROR:", str(e))
                return Response({
        "error": "Failed to send SMS OTP"
    }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # ✅ Step 2c: Verify Phone OTP
        elif step == "verify_phone_otp":
            phone = request.data.get("phone")
            if not phone:
                return Response({"error": "Phone number is required"}, status=status.HTTP_400_BAD_REQUEST)

            # Get gmail from request to find the correct otp_storage entry
            gmail = request.data.get("gmail")
            if not gmail:
                return Response({"error": "Email is required for phone OTP verification"}, status=status.HTTP_400_BAD_REQUEST)

            try:
                otp = int(request.data.get("otp"))
            except:
                return Response({"error": "Invalid OTP format"}, status=status.HTTP_400_BAD_REQUEST)

            try:
                record = PhoneOTP.objects.get(phone=phone)
            except PhoneOTP.DoesNotExist:
                return Response({"error": "OTP not found"}, status=400)

            if record.is_expired():
                return Response({"error": "OTP expired"}, status=400)

            if record.otp != otp:
                return Response({"error": "Invalid OTP"}, status=400)

            # ✅ Mark phone as verified in otp_storage
            if gmail in otp_storage:
                otp_storage[gmail]["phone_verified"] = True
                return Response({"message": "Phone OTP verified"}, status=200)
            else:
                return Response({"error": "Email session not found"}, status=400)

        else:
            return Response({"error": "Invalid step"}, status=status.HTTP_400_BAD_REQUEST)

# Login (only if verified)
class LoginView(APIView):
    def post(self, request):
        identifier = request.data.get("identifier")  # emp_id or gmail
        password = request.data.get("password")

        # Find user by emp_id or email
        user = User.objects(
            __raw__={
                "$or": [
                    {"emp_id": identifier},
                    {"email": identifier}
                ]
            }
        ).first()

        if not user or not check_password(password, user.password):
            return Response({"error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)

        if not user.is_active:
            return Response({"error": "Account is deactivated"}, status=status.HTTP_403_FORBIDDEN)

        if user.role != "employee":
            return Response({"error": "Access denied"}, status=status.HTTP_403_FORBIDDEN)

        return Response({
            "message": "Login successful",
            "user": {
                "id": str(user.id),
                "emp_id": user.emp_id,
                "name": user.full_name,
                "email": user.email,
                "department": user.department,
                "role": user.role
            }
        }, status=status.HTTP_200_OK)


class ForgotPasswordView(APIView):
    def post(self, request):
        gmail = request.data.get("gmail")
        if not gmail:
            return Response({"error": "Email is required"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            emp = Employee.objects.get(gmail=gmail)
        except Employee.DoesNotExist:
            return Response({"error": "Email not found"}, status=status.HTTP_400_BAD_REQUEST)

        otp = random.randint(100000, 999999)
        otp_storage[gmail] = otp

        send_mail(
            "Your Password Reset OTP",
            f"Your OTP is {otp}",
            "otpverifyotpverify@gmail.com",   # replace with your sender email
            [gmail],
        )

        return Response({"message": "OTP sent successfully"}, status=status.HTTP_200_OK)


class ResetPasswordView(APIView):
    def post(self, request):
        gmail = request.data.get("gmail")
        otp = request.data.get("otp")
        new_password = request.data.get("new_password")

        if not gmail or not otp or not new_password:
            return Response({"error": "All fields are required"}, status=status.HTTP_400_BAD_REQUEST)

        if gmail not in otp_storage or str(otp_storage[gmail]) != str(otp):
            return Response({"error": "Invalid OTP"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            emp = Employee.objects.get(gmail=gmail)
            emp.password = make_password(new_password)  # ✅ securely hash
            emp.save()
            del otp_storage[gmail]
        except Employee.DoesNotExist:
            return Response({"error": "User not found"}, status=status.HTTP_400_BAD_REQUEST)

        return Response({"message": "Password reset successful"}, status=status.HTTP_200_OK)
     
OFFICE_COORDS = (8.7901247, 78.1150205)  # (lat, lon)
DISTANCE_LIMIT_M = 25  # meters (strict)

def haversine_m(lat1, lon1, lat2, lon2):
    R = 6371000  # meters
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
    return 2 * R * math.asin(math.sqrt(a))


def get_punch_collection():
    client = MongoClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]
    return db['punches']


# ---------- PUNCH IN ----------
@csrf_exempt
def punchin(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Use POST.'}, status=400)

    try:
        body = json.loads(request.body.decode('utf-8'))
    except Exception as e:
        return JsonResponse({'error': f'Invalid JSON: {str(e)}'}, status=400)

    user_id = body.get('user_id')
    punch_type = body.get('punch_type') or body.get('punchType')
    coords = body.get('coords', {})
    lat = coords.get('latitude')
    lon = coords.get('longitude')
    device_iso = body.get('timestamp')

    if not user_id or punch_type != 'in' or lat is None or lon is None or not device_iso:
        return JsonResponse({'error': 'Missing required fields (user_id, punch_type=in, coords, timestamp).'}, status=400)

    # timezone
    ist = pytz.timezone('Asia/Kolkata')
    now_ist = datetime.now(ist)

    # parse device timestamp
    try:
        device_time = datetime.fromisoformat(device_iso.replace("Z", "+00:00")).astimezone(ist)
    except Exception as e:
        return JsonResponse({'error': f'Invalid timestamp format: {str(e)}'}, status=400)

    # Time check: allow only until 10:00 AM IST (inclusive)
    try:
        cutoff_naive = datetime.combine(device_time.date(), dtime(13, 0, 0))
        cutoff = ist.localize(cutoff_naive)
    except Exception as e:
        return JsonResponse({'error': f'Error computing cutoff: {str(e)}'}, status=500)

    if device_time > cutoff:
        return JsonResponse({'error': 'Late punch-in not allowed (after 10:00 AM).'}, status=400)

    # Distance check
    office_lat, office_lon = OFFICE_COORDS
    try:
        server_distance = haversine_m(lat, lon, office_lat, office_lon)
    except Exception as e:
        return JsonResponse({'error': f'Invalid coords: {str(e)}'}, status=400)

    if server_distance > DISTANCE_LIMIT_M:
        return JsonResponse({'error': f'Out of range: {server_distance:.2f}m > {DISTANCE_LIMIT_M}m'}, status=400)

    # Insert into MongoDB
    try:
        punches = get_punch_collection()
        doc = {
            'user_id': user_id,
            'punch_type': 'in',
            'server_timestamp_ist': now_ist.isoformat(),
            'device_timestamp': device_iso,
            'coords': {'lat': lat, 'lon': lon},
            'distance_m_server': round(server_distance, 2),
            'created_at': now_ist.isoformat(),
        }
        for k in ('user_name', 'user_email'):
            if k in body:
                doc[k] = body[k]
        punches.insert_one(doc)
    except Exception as e:
        return JsonResponse({'error': f'DB error: {str(e)}'}, status=500)

    return JsonResponse({'ok': True, 'message': 'In Time recorded', 'distance_m': round(server_distance, 2)})


# ---------- PUNCH OUT ----------
@csrf_exempt
def punchout(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Use POST.'}, status=400)

    try:
        body = json.loads(request.body.decode('utf-8'))
    except Exception as e:
        return JsonResponse({'error': f'Invalid JSON: {str(e)}'}, status=400)

    user_id = body.get('user_id')
    # accept both keys just in case frontend uses camelCase
    punch_type = body.get('punch_type') or body.get('punchType')
    coords = body.get('coords', {})
    lat = coords.get('latitude')
    lon = coords.get('longitude')
    device_iso = body.get('timestamp')

    if not user_id or punch_type != 'out' or lat is None or lon is None or not device_iso:
        return JsonResponse({'error': 'Missing required fields (user_id, punch_type=out, coords, timestamp).'}, status=400)

    # timezone
    ist = pytz.timezone('Asia/Kolkata')
    now_ist = datetime.now(ist)

    # parse device timestamp
    try:
        device_time = datetime.fromisoformat(device_iso.replace("Z", "+00:00")).astimezone(ist)
    except Exception as e:
        return JsonResponse({'error': f'Invalid timestamp format: {str(e)}'}, status=400)

    # Time check: allow punch-out only after or at 6:00 PM IST
    try:
        cutoff_naive = datetime.combine(device_time.date(), dtime(11, 0, 0))
        cutoff = ist.localize(cutoff_naive)
    except Exception as e:
        return JsonResponse({'error': f'Error computing cutoff: {str(e)}'}, status=500)

    if device_time < cutoff:
        # include device/server times for debugging
        return JsonResponse({
            'error': 'Too early to punch-out (before 6:00 PM).',
            'device_time_ist': device_time.isoformat(),
            'cutoff_ist': cutoff.isoformat()
        }, status=400)

    # Distance check
    office_lat, office_lon = OFFICE_COORDS
    try:
        server_distance = haversine_m(lat, lon, office_lat, office_lon)
    except Exception as e:
        return JsonResponse({'error': f'Invalid coords: {str(e)}'}, status=400)

    if server_distance > DISTANCE_LIMIT_M:
        return JsonResponse({'error': f'Out of range: {server_distance:.2f}m > {DISTANCE_LIMIT_M}m'}, status=400)

    # Insert into MongoDB
    try:
        punches = get_punch_collection()
        doc = {
            'user_id': user_id,
            'punch_type': 'out',
            'server_timestamp_ist': now_ist.isoformat(),
            'device_timestamp': device_iso,
            'coords': {'lat': lat, 'lon': lon},
            'distance_m_server': round(server_distance, 2),
            'created_at':now_ist.isoformat(),
        }
        for k in ('user_name', 'user_email'):
            if k in body:
                doc[k] = body[k]
        punches.insert_one(doc)
    except Exception as e:
        return JsonResponse({'error': f'DB error: {str(e)}'}, status=500)

    return JsonResponse({'ok': True, 'message': 'Out Time recorded', 'distance_m': round(server_distance, 2)})

@api_view(['POST'])
def create_permission(request):
    try:
        data = request.data.copy()

        # -----------------------------------
        # ⭐ DATE REQUIRED FOR ALL PERMISSIONS
        # -----------------------------------
        date_str = data.get("date")

        if not date_str:
            return Response({"error": "date field is required"}, status=400)

        try:
            from datetime import datetime
            parsed_date = datetime.strptime(date_str, "%d-%m-%Y")
        except:
            return Response({"error": "Invalid date format. Use DD-MM-YYYY"}, status=400)

        # -----------------------------------
        # ⭐ CREATE PERMISSION ENTRY
        # -----------------------------------
        permission = PermissionRequest(
            user_id=data['user_id'],
            user_name=data['user_name'],
            user_email=data['user_email'],
            department=data.get('department', ''),
            time=data['time'],
            permission_type=data['permission_type'],
            reason=data['reason'],
            duration_minutes=data['duration_minutes'],
            duration_text=data['duration_text'],
            status="Pending",
            date=parsed_date,              # ⭐ STORED AS REAL DATE FIELD
            created_at=datetime.now()
        )

        permission.save()

        return Response(
            {"message": "Permission request created", "id": str(permission.id)},
            status=201
        )

    except Exception as e:
        return Response({"error": str(e)}, status=400)


    
@csrf_exempt
def lunch_event(request, action):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    try:
        data = json.loads(request.body.decode("utf-8"))
        rec = LunchRecord(
            user_id=data["user_id"],
            user_name=data["user_name"],
            user_email=data["user_email"],
            event=action,
            timestamp=parse_iso_datetime(data["timestamp"]),
            coords=data.get("coords", {}),
            office_coords=data.get("office_coords", {}),
            distance_m=data.get("distance_m", 0),
            device_tz_offset_min=data.get("device_tz_offset_min", 0),
        )
        rec.save()
        return JsonResponse({"message": f"Lunch {action} recorded"}, status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)


@csrf_exempt
def tea_event(request, action):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    try:
        data = json.loads(request.body.decode("utf-8"))
        rec = TeaRecord(
            user_id=data["user_id"],
            user_name=data["user_name"],
            user_email=data["user_email"],
            event=action,
            timestamp=parse_iso_datetime(data["timestamp"]),
            coords=data.get("coords", {}),
            office_coords=data.get("office_coords", {}),
            distance_m=data.get("distance_m", 0),
            device_tz_offset_min=data.get("device_tz_offset_min", 0),
        )
        rec.save()
        return JsonResponse({"message": f"Tea {action} recorded"}, status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)


@csrf_exempt
def freshup_event(request, action):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    try:
        data = json.loads(request.body.decode("utf-8"))
        rec = FreshUpRecord(
            user_id=data["user_id"],
            user_name=data["user_name"],
            user_email=data["user_email"],
            event=action,
            timestamp=parse_iso_datetime(data["timestamp"]),
            coords=data.get("coords", {}),
            office_coords=data.get("office_coords", {}),
            distance_m=data.get("distance_m", 0),
            device_tz_offset_min=data.get("device_tz_offset_min", 0),
        )
        rec.save()
        return JsonResponse({"message": f"FreshUp {action} recorded"}, status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)
    

def parse_iso_datetime(dt_str):
    """Convert ISO string with Z into Python datetime"""
    try:
        # Example: "2025-09-03T05:01:54.185Z"
        if dt_str.endswith("Z"):
            dt_str = dt_str.replace("Z", "+00:00")  # UTC timezone
        return datetime.fromisoformat(dt_str)
    except Exception:
        return None
    
def parse_iso_ts(ts):
    try:
        return datetime.fromisoformat(ts.replace('Z', '+00:00')) if ts else None
    except Exception:
        try:
            return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%S.%fZ")
        except Exception:
            return None


@csrf_exempt
def site_session_event(request):
    if request.method != 'POST':
        return HttpResponseBadRequest(json.dumps({'error': 'POST required'}), content_type='application/json')

    try:
        body = json.loads(request.body.decode('utf-8'))
    except Exception as e:
        return HttpResponseBadRequest(json.dumps({'error': 'Invalid JSON', 'detail': str(e)}), content_type='application/json')

    required = ['event', 'user_id', 'user_name', 'user_email', 'timestamp', 'coords']
    for r in required:
        if r not in body:
            return JsonResponse({'error': f'Missing required field: {r}'}, status=400)

    event = body.get('event')
    user_id = body.get('user_id')
    user_name = body.get('user_name')
    user_email = body.get('user_email')
    timestamp = parse_iso_ts(body.get('timestamp'))
    coords = body.get('coords')
    distance_m = int(body.get('distance_m', 0))
    session_id = body.get('session_id')

    if event not in ['office_logout', 'client_login', 'client_logout', 'office_login']:
        return JsonResponse({'error': 'Invalid event'}, status=400)

    if event == 'office_logout':
        reason = body.get('reason', '')
        session = SiteSession(
            user_id=user_id,
            user_name=user_name,
            user_email=user_email,
            office_logout_time=timestamp,
            office_logout_coords=coords,
            office_logout_distance_m=distance_m,
            office_logout_reason=reason,
        )

        session.save()
        return JsonResponse({'success': True, 'session_id': str(session.id)}, status=201)

    if not session_id:
        return JsonResponse({'error': 'session_id required for this event'}, status=400)

    try:
        session = SiteSession.objects.get(id=session_id)
    except me.DoesNotExist:
        return JsonResponse({'error': 'Session not found'}, status=404)

    if event == 'client_login':
        session.client_login_time = timestamp
        session.client_login_coords = coords
        session.client_login_distance_m = distance_m
        lat = coords.get('latitude')
        lng = coords.get('longitude')
        session.client_address = reverse_geocode(lat, lng)


    elif event == 'client_logout':
        session.client_logout_time = timestamp
        session.client_logout_coords = coords
        session.client_logout_distance_m = distance_m
        session.client_duration_minutes = session.compute_client_duration()

    elif event == 'office_login':
        session.office_login_time = timestamp
        session.office_login_coords = coords
        session.office_login_distance_m = distance_m
        session.total_duration_minutes = session.compute_total_duration()

    else:
        return JsonResponse({'error': 'Unhandled event'}, status=400)

    session.save()

    resp = {
        'success': True,
        'session_id': str(session.id),
        'session': {
            'user_id': session.user_id,
            'office_logout_time': session.office_logout_time.isoformat() if session.office_logout_time else None,
            'office_logout_reason': session.office_logout_reason,  # <-- include reason in response
            'client_login_time': session.client_login_time.isoformat() if session.client_login_time else None,
            'client_logout_time': session.client_logout_time.isoformat() if session.client_logout_time else None,
            'office_login_time': session.office_login_time.isoformat() if session.office_login_time else None,
            'client_duration_minutes': session.client_duration_minutes,
            'total_duration_minutes': session.total_duration_minutes,
            'client_address': session.client_address
        }
    }
    return JsonResponse(resp, status=200)

# views.py
@csrf_exempt
def get_site_session(request, session_id):
    try:
        session = SiteSession.objects.get(id=session_id)
        print(f"[DEBUG] Fetched session: {session_id} for user_id: {session.user_id}")
    except SiteSession.DoesNotExist:
        return JsonResponse({'error': 'Session not found'}, status=404)

    resp = {
        'session_id': str(session.id),
        'user_id': session.user_id,
        'office_logout_time': session.office_logout_time.isoformat() if session.office_logout_time else None,
        'office_logout_reason': session.office_logout_reason,
        'client_login_time': session.client_login_time.isoformat() if session.client_login_time else None,
        'client_logout_time': session.client_logout_time.isoformat() if session.client_logout_time else None,
        'office_login_time': session.office_login_time.isoformat() if session.office_login_time else None,
        'client_duration_minutes': session.client_duration_minutes,
        'total_duration_minutes': session.total_duration_minutes,
        'client_address': session.client_address,
    }
    return JsonResponse({'success': True, 'session': resp}, status=200)
@csrf_exempt
def create_leave(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid request method"}, status=405)

    try:
        data = json.loads(request.body.decode("utf-8"))

        user_id = data.get("user_id")
        user_name = data.get("user_name")
        from_date_str = data.get("fromDate")
        to_date_str = data.get("toDate")
        reason = data.get("reason")
        department = data.get("department")

        if not all([user_id, user_name, from_date_str, to_date_str, reason, department]):
            return JsonResponse({"error": "Missing fields"}, status=400)

        from_date = datetime.strptime(from_date_str, "%Y-%m-%d")
        to_date = datetime.strptime(to_date_str, "%Y-%m-%d")

        # ✅ Rule: leave must be at least 2 days after today
        if from_date < (datetime.today() + timedelta(days=3)):
            return JsonResponse({"error": "Leave date must be at least 2 days from today"}, status=400)

        if to_date < from_date:
            return JsonResponse({"error": "To date cannot be before From date"}, status=400)

        leave = LeaveRequest(
            user_id=user_id,
            user_name=user_name,
            from_date=from_date,
            to_date=to_date,
            reason=reason,
            department=department,
            status="Pending"
        )
        leave.save()        

        return JsonResponse({"message": "Leave request created successfully", "id": str(leave.id)}, status=201)

    except Exception as e:
        print("Error:", e)  # will show in console
        return JsonResponse({"error": str(e)}, status=500)
    
    console.log("NORMAL LEAVE BODY:", body)
    print("Received body =>", data)

@csrf_exempt
def teamleader_login(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body.decode("utf-8"))
            emp_id = data.get("emp_id")
            password = data.get("password")

            # Find user by emp_id and check role
            user = User.objects(emp_id=emp_id).first()

            if user and check_password(password, user.password):
                if user.role == "tl" and user.is_active:
                    # Get employees in same department
                    employees = User.objects(department=user.department, role="employee")

                    emp_list = [
                        {"emp_id": emp.emp_id, "name": emp.full_name, "department": emp.department}
                        for emp in employees
                    ]

                    return JsonResponse({
                        "status": "success",
                        "teamleader": {
                            "id": str(user.id),
                            "emp_id": user.emp_id,
                            "name": user.full_name,
                            "department": user.department,
                        },
                        "employees": emp_list
                    })
                else:
                    return JsonResponse({"status": "error", "error": "Access denied"}, status=403)
            else:
                return JsonResponse({"status": "error", "error": "Invalid credentials"}, status=400)

        except Exception as e:
            traceback.print_exc()
            return JsonResponse({"status": "error", "error": str(e)}, status=500)

    return JsonResponse({"status": "error", "error": "Invalid request method"}, status=405)

 
DEFAULT_ADMIN ={
    "username": "admin",
    "password": "admin123",  # Change this default password as needed
}

@csrf_exempt
def admin_login(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            username = data.get("username")
            password = data.get("password")

            if not username or not password:
                return JsonResponse({"status": "error", "message": "Username and password are required"})

            # Find admin by username
            admin = Admin.objects(username=username).first()

            if admin:
                # Check if password matches (handle both plain text and hashed)
                password_matches = False
                if admin.password == password:  # Plain text check
                    password_matches = True
                elif admin.password == hashlib.sha256(password.encode()).hexdigest():  # Hashed check
                    password_matches = True
                elif check_password(password, admin.password):  # Django hash check (future proof)
                    password_matches = True

                if password_matches:
                    # Determine permissions based on role or username
                    permissions = []
                    if admin.role == "BigAdministrator" or admin.username in ["bigadmin", "superadmin"]:
                        permissions = ["vdesk_access", "user_management", "system_admin"]
                    else:
                        permissions = ["basic_admin"]

                    return JsonResponse({
                        "status": "success",
                        "message": "Login successful",
                        "data": {
                            "id": str(admin.id),
                            "username": admin.email,
                            "name": admin.name,
                            "role": admin.role,
                            "image": admin.image,
                            "permissions": permissions
                        }
                    })
                else:
                    return JsonResponse({"status": "error", "message": "Invalid credentials"})
            else:
                return JsonResponse({"status": "error", "message": "Invalid credentials"})

        except Exception as e:
            return JsonResponse({"status": "error", "message": str(e)})

    return JsonResponse({"status": "error", "message": "Invalid request method"})



@api_view(["GET"])
def get_admin_profile(request):
    admin = Admin.objects(username="admin").first()
    print("Admin : ",admin)
    if not admin:
        return Response({"status": "error", "message": "Admin not found"}, status=404)
    serializer = AdminSerializer(admin)
    return Response({"status": "success", "data": serializer.data})

@api_view(["PUT"])
def update_admin_profile(request):
    from .models import Admin
    admin = Admin.objects(username="admin").first()
    if not admin:
        return Response({"status": "error", "message": "Admin not found"}, status=404)

    if "name" in request.data:
        admin.name = request.data["name"]

    if "role" in request.data:
        admin.role = request.data["role"]

    if "image" in request.data:
        admin.image = request.data["image"]

    if "password" in request.data:
        import hashlib
        admin.password = hashlib.sha256(request.data["password"].encode()).hexdigest()

    admin.save()
    return Response({"status": "success", "message": "Profile updated"})

class UserListView(APIView):
    def get(self, request):
        try:
            employees = Employee.objects.all()
            tls = TeamLeader.objects.all()

            users = []

            # Employees
            for e in employees:
                users.append({
                    "id": str(e.id),
                    "emp_id": e.emp_id,
                    "name": e.name,
                    "email": e.gmail,  # Employee uses gmail
                    "role": "Employee",
                    "department": e.department,
                    "phone": e.phone,
                })

            # Team Leaders
            for tl in tls:
                users.append({
                    "id": str(tl.id),
                    "emp_id": tl.emp_id,
                    "name": tl.name,
                    "email": tl.email,  # TeamLeader uses email
                    "role": "TeamLeader",
                    "department": tl.department,
                })

            return Response({"users": users}, status=status.HTTP_200_OK)

        except Exception as e:
            print("❌ Error in /api/users/:", str(e))
            traceback.print_exc()
            return Response(
                {"error": "Failed to fetch users", "details": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


# 2. Removed Users (RemovedUser + OldEmployee)
class RemovedUserListView(APIView):
    def get(self, request):
        try:
            removed_users = RemovedUser.objects.all()
            old_employees = OldEmployee.objects.all()

            removed_data = []

            # RemovedUser collection
            for r in removed_users:
                removed_data.append({
                    "id": str(r.id),
                    "emp_id": r.emp_id,
                    "name": r.name,
                    "email": r.email,
                    "role": r.role,
                    "department": r.department,
                    "phone": r.phone,
                    "removed_by": r.removed_by,
                    "removed_at": r.removed_at.strftime("%Y-%m-%d %H:%M:%S") if r.removed_at else None
                })

            # OldEmployee collection
            for o in old_employees:
                removed_data.append({
                    "id": str(o.id),
                    "emp_id": o.emp_id,
                    "name": o.name,
                    "email": o.gmail,
                    "role": o.role,
                    "department": o.department,
                    "removed_by": o.removed_by,
                    "removed_at": o.removed_date.strftime("%Y-%m-%d %H:%M:%S") if o.removed_date else None
                })

            return Response({"removed_users": removed_data}, status=status.HTTP_200_OK)

        except Exception as e:
            print("❌ Error in /api/removed_users/:", str(e))
            traceback.print_exc()
            return Response(
                {"error": "Failed to fetch removed users", "details": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

@api_view(["POST"])
def remove_user(request):
    try:
        emp_id = request.data.get("emp_id")
        removed_by = request.data.get("removed_by", "Admin")

        if not emp_id:
            return Response({"error": "emp_id is required"}, status=status.HTTP_400_BAD_REQUEST)

        # Check in Employee
        employee = Employee.objects(emp_id=emp_id).first()
        if employee:
            RemovedUser(
                emp_id=employee.emp_id,
                name=employee.name,
                email=employee.gmail,
                role="Employee",
                department=employee.department,
                removed_by=removed_by,
                removed_at=timezone.now()
            ).save()
            employee.delete()
            return Response({"message": "Employee removed successfully"}, status=status.HTTP_200_OK)

        # Check in TeamLeader
        tl = TeamLeader.objects(emp_id=emp_id).first()
        if tl:
            RemovedUser(
                emp_id=tl.emp_id,
                name=tl.name,
                email=tl.email,
                role="TeamLeader",
                department=tl.department,
                removed_by=removed_by,
                removed_at=timezone.now()
            ).save()
            tl.delete()
            return Response({"message": "TeamLeader removed successfully"}, status=status.HTTP_200_OK)

        return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)

    except Exception as e:
        print("❌ Error in remove_user:", str(e))
        traceback.print_exc()
        return Response(
            {"error": "Failed to remove user", "details": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
@api_view(["POST"])
def restore_user(request):
    try:
        emp_id = request.data.get("emp_id")

        if not emp_id:
            return Response({"error": "emp_id is required"}, status=400)

        # ---------------------------
        # 1️⃣ Restore from RemovedUser
        # ---------------------------
        removed = RemovedUser.objects(emp_id=emp_id).first()
        if removed:
            # Check if phone is available, if not use a default or skip
            phone = getattr(removed, 'phone', None) or f"000000{emp_id[-4:]}"  # fallback phone
            
            Employee(
                emp_id=removed.emp_id,
                name=removed.name,
                gmail=removed.email,
                phone=phone,  # ✅ Add phone field
                role=removed.role,
                department=removed.department,
                password="123456"
            ).save()

            removed.delete()
            return Response({"message": "User restored successfully"}, status=200)

        # ---------------------------
        # 2️⃣ Restore from OldEmployee
        # ---------------------------
        old = OldEmployee.objects(emp_id=emp_id).first()
        if old:
            # Check if phone is available, if not use a default or skip
            phone = getattr(old, 'phone', None) or f"000000{emp_id[-4:]}"  # fallback phone
            
            Employee(
                emp_id=old.emp_id,
                name=old.name,
                gmail=old.gmail,
                phone=phone,  # ✅ Add phone field
                role=old.role,
                department=old.department,
                password="123456"
            ).save()

            old.delete()
            return Response({"message": "User restored from OldEmployee"}, status=200)

        return Response({"error": "User not found in removed list"}, status=404)

    except Exception as e:
        print("❌ Error in restore_user:", e)
        traceback.print_exc()
        return Response(
            {"error": "Failed to restore user", "details": str(e)},
            status=500
        )
    
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import PermissionRequest

@api_view(['GET'])
def get_active_permissions(request, emp_id):
    """Fetch pending permissions for a given employee"""
    permissions = PermissionRequest.objects(user_id=emp_id, status="Pending")
    result = [
        {
            "id": str(p.id),
            "user_name": p.user_name,
            # "user_email": p.user_email,
            "department": p.department,
            "time": p.time,
            "permission_type": p.permission_type,
            "reason": p.reason,
            "duration_minutes": p.duration_minutes,
            "duration_text": p.duration_text,
            "status": p.status,
            "created_at": p.created_at
        }
        for p in permissions
    ]
    return Response(result)

@api_view(['GET'])
def get_history_permissions(request, emp_id):
    """Fetch approved/rejected permissions for a given employee"""
    permissions = RequestHistory.objects(user_id=emp_id).filter(status__ne="Pending", request_type="permission")
    result = [
        {
            "id": str(p.id),
            "user_name": p.user_name,
            # "user_email": p.user_email,
            "department": p.department,
            "time": p.time,
            "permission_type": p.permission_type,
            "reason": p.reason,
            "duration_minutes": p.duration_minutes,
            "duration_text": p.duration_text,
            "status": p.status,
            "created_at": p.created_at
        }
        for p in permissions
    ]
    return Response(result)

from django.http import JsonResponse
from .models import LeaveRequest

def active_leaves(request, emp_id):
    leaves = LeaveRequest.objects(user_id=emp_id, status="Pending")  # or "Approved"
    data = [
        {
            "user_id": leave.user_id,
            "user_name": leave.user_name,
            "department": leave.department,
            "from_date": leave.from_date.isoformat(),
            "to_date": leave.to_date.isoformat(),
            "reason": leave.reason,
            "status": leave.status,
            "created_at": leave.created_at.isoformat(),
        }
        for leave in leaves
    ]
    return JsonResponse(data, safe=False)

def history_leaves(request, emp_id):
    # Fetch leaves where status is NOT "Pending"
    leaves = RequestHistory.objects(user_id=emp_id).filter(status__ne="Pending", request_type="leave")
    
    data = [
        {
            "user_id": leave.user_id,
            "user_name": leave.user_name,
            "department": leave.department,
            "from_date": leave.from_date.isoformat(),
            "to_date": leave.to_date.isoformat(),
            "reason": leave.reason,
            "status": leave.status,
            "created_at": leave.created_at.isoformat(),
        }
        for leave in leaves
    ]
    return JsonResponse(data, safe=False)

@api_view(['GET'])
def user_requests(request):
    """All requests from employees and TLs (pending/approved/rejected)"""
    leaves = LeaveRequest.objects()
    permissions = PermissionRequest.objects()

    leave_data = [
        {
            "id": str(l.id),
            "type": "Leave",
            "user_id": l.user_id,
            "user_name": l.user_name,
            "department": l.department,
            "from_date": l.from_date.isoformat(),
            "to_date": l.to_date.isoformat(),
            "reason": l.reason,
            "status": l.status,
            "updated_by": getattr(l, "updated_by", None),
            "created_at": l.created_at.isoformat(),
        } for l in leaves
    ]

    permission_data = [
        {
            "id": str(p.id),
            "type": "Permission",
            "user_id": p.user_id,
            "user_name": p.user_name,
            "user_email": p.user_email,
            "department": p.department,
            "time": p.time,
            "permission_type": p.permission_type,
            "reason": p.reason,
            "duration_minutes": p.duration_minutes,
            "duration_text": p.duration_text,
            "status": p.status,
            "updated_by": getattr(p, "updated_by", None),
            "created_at": p.created_at.isoformat()
        } for p in permissions
    ]

    all_requests = leave_data + permission_data
    all_requests.sort(key=lambda x: x['created_at'], reverse=True)
    return JsonResponse(all_requests, safe=False)

# ========================== HELPER FUNCTION ===============================
def log_request_history(req, req_type, status, leader_id):
    """Save action details to history collection"""
    RequestHistory.objects.create(
        request_id=str(req.id),
        request_type=req_type.lower(),
        user_id=req.user_id,
        user_name=req.user_name,
        department=getattr(req, "department", None),
        status=status,
        action_by=leader_id,
        action_at=timezone.now(),
        reason=getattr(req, "reason", None),
        permission_type=getattr(req, "permission_type", None),
        from_date=getattr(req, "from_date", None),
        to_date=getattr(req, "to_date", None),
        time=getattr(req, "time", None),
        duration_minutes=getattr(req, "duration_minutes", None),
        duration_text=getattr(req, "duration_text", None),
        created_at=req.created_at,
    )

    # ========================== RESTORE REQUEST ==========================
    if status.lower() == "restore":
        try:
            if req_type.lower() == "leave":
                req = LeaveRequest.objects.get(id=req.id)
                req.status = "Pending"
                req.updated_by = leader_id
                req.updated_at = timezone.now()
                req.save()

            elif req_type.lower() == "permission":
                req = PermissionRequest.objects.get(id=req.id)
                req.status = "Pending"
                req.updated_by = leader_id
                req.updated_at = timezone.now()
                req.save()

            # Remove from history instead of logging restore action
            RequestHistory.objects(request_id=str(req.id), request_type=req_type.lower()).delete()

            return JsonResponse({"message": f"{req_type.capitalize()} restored successfully"})

        except Exception as e:
            return JsonResponse({"message": str(e)}, status=400)


# ========================== UPDATE REQUEST STATUS =========================
@api_view(['POST'])
def update_request_status(request):
    """Approve/Reject any leave or permission"""
    data = request.data
    req_id = data.get("request_id")
    req_type = data.get("request_type")
    status = data.get("status")
    leader_id = data.get("leader_id")

    if not all([req_id, req_type, status]):
        return JsonResponse({"message": "Missing fields"}, status=400)
    

    # ========================== RESTORE REQUEST ==========================
    if status.lower() == "restore":
        try:
            if req_type.lower() == "leave":
                req = LeaveRequest.objects.get(id=req_id)
                req.status = "Pending"
                req.updated_by = leader_id
                req.updated_at = timezone.now()
                req.save()

            elif req_type.lower() == "permission":
                req = PermissionRequest.objects.get(id=req_id)
                req.status = "Pending"
                req.updated_by = leader_id
                req.updated_at = timezone.now()
                req.save()

            # Remove from history instead of logging restore action
            RequestHistory.objects(request_id=str(req.id), request_type=req_type.lower()).delete()

            return JsonResponse({"message": f"{req_type.capitalize()} restored successfully"})

        except Exception as e:
            return JsonResponse({"message": str(e)}, status=400)


    # ========================== LEAVE REQUEST ==========================
    if req_type.lower() == "leave":
        try:
            req = LeaveRequest.objects.get(id=req_id)
            req.status = status
            req.updated_by = leader_id
            req.updated_at = timezone.now()
            req.save()

            log_request_history(req, req_type, status, leader_id)

            return JsonResponse({"message": f"Leave {status} successfully"})
        except LeaveRequest.DoesNotExist:
            return JsonResponse({"message": "Leave request not found"}, status=404)

    # ========================== PERMISSION REQUEST ==========================
    elif req_type.lower() == "permission":
        try:
            req = PermissionRequest.objects.get(id=req_id)
            req.status = status
            req.updated_by = leader_id
            req.updated_at = timezone.now()
            req.save()

            punches = get_punch_collection()
            ist = pytz.timezone('Asia/Kolkata')

            # Extract permission date (IMPORTANT)
            try:
                permission_date = req.date.date()
            except:
                return JsonResponse({"message": "Invalid date value"}, status=400)

            # ============================================================
            # ======================== AUTO PUNCH-IN =======================
            # ============================================================
            if req.permission_type == "punch-in" and status.lower() == "approved":
                try:
                    punch_time = datetime.strptime(req.time, "%I:%M %p").time()
                except Exception:
                    return JsonResponse({"message": f"Invalid time format: {req.time}"}, status=400)

                # Combine permission date + time
                punch_datetime_ist = datetime.combine(permission_date, punch_time)
                punch_datetime_ist = ist.localize(punch_datetime_ist)
                punch_datetime_utc = punch_datetime_ist.astimezone(pytz.utc)

                office_lat, office_lon = OFFICE_COORDS

                # Duplicate check
                existing_punch = punches.find_one({
                    "user_id": req.user_id,
                    "punch_type": "in",
                    "server_timestamp_ist": {"$regex": punch_datetime_ist.strftime("%Y-%m-%d")}
                })

                if not existing_punch:
                    punches.insert_one({
                        "user_id": req.user_id,
                        "user_name": req.user_name,
                        "user_email": req.user_email,
                        "punch_type": "in",
                        "server_timestamp_ist": punch_datetime_ist.isoformat(),
                        "device_timestamp": punch_datetime_utc.isoformat(),
                        "coords": {"lat": office_lat, "lon": office_lon},
                        "distance_m_server": 0.0,
                        "created_at": punch_datetime_ist.isoformat(),
                        "auto_from_permission": True,
                        "source": "permission_auto",
                    })
                    print(f"[AUTO-PUNCH] Punch-IN created for {req.user_name} at {req.time}")
                else:
                    print(f"[AUTO-PUNCH] Duplicate punch-IN skipped for {req.user_name}")

            # ============================================================
            # ======================= AUTO PUNCH-OUT =======================
            # ============================================================
            elif req.permission_type == "punch-out" and status.lower() == "approved":
                try:
                    punch_time = datetime.strptime(req.time, "%I:%M %p").time()
                except Exception:
                    return JsonResponse({"message": f"Invalid time format: {req.time}"}, status=400)

                # Combine permission date + time
                punch_datetime_ist = datetime.combine(permission_date, punch_time)
                punch_datetime_ist = ist.localize(punch_datetime_ist)
                punch_datetime_utc = punch_datetime_ist.astimezone(pytz.utc)

                office_lat, office_lon = OFFICE_COORDS

                # Duplicate check
                existing_punch = punches.find_one({
                    "user_id": req.user_id,
                    "punch_type": "out",
                    "server_timestamp_ist": {"$regex": punch_datetime_ist.strftime("%Y-%m-%d")}
                })

                if not existing_punch:
                    punches.insert_one({
                        "user_id": req.user_id,
                        "user_name": req.user_name,
                        "user_email": req.user_email,
                        "punch_type": "out",
                        "server_timestamp_ist": punch_datetime_ist.isoformat(),
                        "device_timestamp": punch_datetime_utc.isoformat(),
                        "coords": {"lat": office_lat, "lon": office_lon},
                        "distance_m_server": 0.0,
                        "created_at": punch_datetime_ist.isoformat(),
                        "auto_from_permission": True,
                        "source": "permission_auto",
                    })
                    print(f"[AUTO-PUNCH] Punch-OUT created for {req.user_name} at {req.time}")
                else:
                    print(f"[AUTO-PUNCH] Duplicate punch-OUT skipped for {req.user_name}")

            # === Save action in history ===
            log_request_history(req, req_type, status, leader_id)

            return JsonResponse({"message": f"Permission {status} successfully"})

        except PermissionRequest.DoesNotExist:
            return JsonResponse({"message": "Permission request not found"}, status=404)

    return JsonResponse({"message": "Invalid request type"}, status=400)

# ========================== REQUEST HISTORY ==============================
@api_view(['GET'])
def request_history(request):
    """All approved/rejected requests (for admin view)"""
    try:
        history = RequestHistory.objects(status__ne="pending").order_by("-action_at")

        history_list = []
        for h in history:
            record = {
                "id": str(h.id),
                "request_id": h.request_id,
                "request_type": h.request_type,
                "user_id": h.user_id,
                "user_name": h.user_name,
                "department": h.department,
                "status": h.status,
                "action_at": h.action_at.strftime("%Y-%m-%d %H:%M") if h.action_at else None,
                "action_by": h.action_by,
                "reason": h.reason,
                "permission_type": h.permission_type,
                "applied_date": h.created_at.strftime("%Y-%m-%d") if h.created_at else None,
            }

            if h.request_type == "leave":
                record["from_date"] = getattr(h, "from_date", None)
                record["to_date"] = getattr(h, "to_date", None)

            elif h.request_type == "permission":
                record["time"] = getattr(h, "time", None)
                record["duration_minutes"] = getattr(h, "duration_minutes", None)
                record["duration_text"] = getattr(h, "duration_text", None)

            history_list.append(record)

        return JsonResponse(history_list, safe=False, status=200)

    except Exception as e:
        print(f"[ERROR] {e}")
        return JsonResponse({"error": str(e)}, status=500)

@csrf_exempt
def teamleader_detail(request, emp_id):
    # Fetch the TeamLeader safely
    teamleader = TeamLeader.objects.get(emp_id=emp_id)
    print(teamleader)
    if not teamleader:
        return JsonResponse({"status": "error", "message": "TeamLeader not found"}, status=404)

    # GET request - return details
    if request.method == "GET":
        return JsonResponse({
            "emp_id": teamleader.emp_id,
            "name": teamleader.name,
            "email": teamleader.email,
            "role": teamleader.role,
            "department": teamleader.department,
            "team_members": teamleader.team_members,
            "image": teamleader.image,
        })

    # For PUT/PATCH, parse JSON safely
    try:
        body = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"status": "error", "message": "Invalid JSON"}, status=400)

    # Full update
    if request.method == "PUT":
        for field in ["name", "email", "role", "department", "team_members", "image"]:
            if field in body:
                setattr(teamleader, field, body[field])
        teamleader.save()
        return JsonResponse({"status": "success", "message": "Profile updated successfully"})

    # Partial update
    elif request.method == "PATCH":
        for field in ["name", "email", "role", "department", "team_members", "image"]:
            if field in body:
                setattr(teamleader, field, body[field])
        teamleader.save()
        return JsonResponse({"status": "success", "message": "Profile updated successfully"})

    return JsonResponse({"status": "error", "message": "Invalid request"}, status=400)

# -----------------------------
# Team Management (current & old members)
# -----------------------------
@api_view(["GET", "PUT"])
def teamleader_team_management(request, emp_id):
    # Fetch team leader safely
    tl = TeamLeader.objects(emp_id=emp_id).first()
    if not tl:
        return Response({"error": "TeamLeader not found"}, status=status.HTTP_404_NOT_FOUND)

    # Initialize old_members if None
    if tl.old_members is None:
        tl.old_members = []

    if request.method == "GET":
        return Response({
            "emp_id": tl.emp_id,
            "team_members": tl.team_members,
            "old_members": tl.old_members
        }, status=status.HTTP_200_OK)

    elif request.method == "PUT":
        data = request.data
        try:
            # Update current members
            if "team_members" in data:
                removed_members = list(set(tl.team_members) - set(data["team_members"]))
                tl.old_members = list(set(tl.old_members + removed_members))
                tl.team_members = data["team_members"]

            # Update old members directly
            if "old_members" in data:
                tl.old_members = data["old_members"]

            tl.save()
            return Response({
                "message": "Team members updated successfully",
                "team_members": tl.team_members,
                "old_members": tl.old_members
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

# -----------------------------
# Employee Lists
# -----------------------------
def get_employees(request):
    try:
        employees = Employee.objects.all()
        serializer = EmployeeSerializer(employees, many=True)
        return JsonResponse(serializer.data, safe=False)
    except Exception as e:
        return JsonResponse({"status": "error", "message": str(e)}, status=500)

@csrf_exempt
def get_old_employees(request, leader_emp_id=None):
    try:
        # If a leader ID is passed, filter by their department
        if leader_emp_id:
            leader = TeamLeader.objects(emp_id=leader_emp_id).first()
            if not leader:
                return JsonResponse({"status": "error", "message": "TeamLeader not found"}, status=404)

            old_employees = OldEmployee.objects(department=leader.department)
        else:
            # Fallback: return all old employees if no leader id provided
            old_employees = OldEmployee.objects.all()

        data = []
        for emp in old_employees:
            try:
                removed_date = emp.removed_date.strftime("%Y-%m-%d %H:%M:%S") if emp.removed_date else None
            except Exception:
                removed_date = str(emp.removed_date)

            data.append({
                "emp_id": emp.emp_id,
                "name": emp.name,
                "gmail": emp.gmail,
                "role": emp.role,
                "department": emp.department,
                "removed_date": removed_date,
                "removed_by": emp.removed_by,
            })

        return JsonResponse(data, safe=False)

    except Exception as e:
        return JsonResponse({"status": "error", "message": str(e)}, status=500)

# -----------------------------
# Remove employee (move to OldEmployee)
# -----------------------------
@csrf_exempt
def remove_employee(request, emp_id):
    if request.method not in ["DELETE", "POST"]:
        return JsonResponse({"status": "error", "message": "Invalid request method"}, status=405)

    try:
        data = json.loads(request.body.decode("utf-8")) if request.body else {}
        remover_emp_id = data.get("remover_emp_id")

        emp = Employee.objects.get(emp_id=emp_id)

        # Default removed_by
        remover_name = "System (No Login Info)"
        if remover_emp_id:
            try:
                remover = TeamLeader.objects.get(emp_id=remover_emp_id)
                remover_name = f"{remover.emp_id} ({remover.name})"
            except TeamLeader.DoesNotExist:
                remover_name = f"{remover_emp_id} (Not Found)"

        # Save to OldEmployee
        OldEmployee.objects.create(
            emp_id=emp.emp_id,
            name=emp.name,
            gmail=emp.gmail,
            role="OldEmployee",
            department=emp.department,
            removed_date=datetime.utcnow(),
            removed_by=remover_name
        )

        emp.delete()
        return JsonResponse({"status": "success", "message": f"Employee {emp_id} moved to Old Members"})

    except Employee.DoesNotExist:
        return JsonResponse({"status": "error", "message": f"Employee {emp_id} not found"}, status=404)
    except Exception as e:
        return JsonResponse({"status": "error", "message": str(e)}, status=500)

# -----------------------------
# Get Team Members by Department
# -----------------------------
class TeamMembersView(APIView):
    def get(self, request, leader_emp_id):
        try:
            leader = TeamLeader.objects(emp_id=leader_emp_id).first()
            if not leader:
                return Response({"error": "TeamLeader not found"}, status=status.HTTP_404_NOT_FOUND)

            employees = Employee.objects(department=leader.department)
            serializer = EmployeeSerializer(employees, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

def log_request_history(req, req_type, status, leader_id):
    RequestHistory.objects.create(
        request_id=str(req.id),
        request_type=req_type.lower(),
        user_id=req.user_id,
        user_name=req.user_name,
        department=req.department,
        status=status,
        action_by=leader_id,
        action_at=timezone.now(),
        reason=getattr(req, "reason", None),
        permission_type=getattr(req, "permission_type", None),
        from_date=getattr(req, "from_date", None),
        to_date=getattr(req, "to_date", None),
        time=getattr(req, "time", None),
        duration_minutes=getattr(req, "duration_minutes", None),
        duration_text=getattr(req, "duration_text", None),
        created_at=req.created_at,
    )

# ========================== TL: FETCH ALL REQUESTS ==========================
@api_view(["GET"])
def teamleader_requests(request, leader_emp_id=None):
    try:
        # 1️⃣ Find TL by emp_id
        tl = TeamLeader.objects(emp_id=leader_emp_id).first()
        if not tl:
            return JsonResponse({"error": "Team Leader not found"}, status=404)

        # 2️⃣ Fetch all requests in the same department
        leaves = LeaveRequest.objects(department=tl.department)
        permissions = PermissionRequest.objects(department=tl.department)

        leave_list = [
            {
                "id": str(l.id),
                "type": "leave",
                "user_id": l.user_id,
                "user_name": l.user_name,
                "from_date": l.from_date.strftime("%Y-%m-%d") if l.from_date else None,
                "to_date": l.to_date.strftime("%Y-%m-%d") if l.to_date else None,
                "reason": l.reason,
                "status": l.status,
                "status_color": "green"
                if l.status in ["accepted", "approved"]
                else "red"
                if l.status == "rejected"
                else "orange",
                "department": l.department,
                "applied_date": l.created_at.strftime("%Y-%m-%d") if l.created_at else None,
            }
            for l in leaves
        ]

        permission_list = [
            {
                "id": str(p.id),
                "type": "permission",
                "user_id": p.user_id,
                "user_name": p.user_name,
                "time": p.time,
                "reason": p.reason,
                "permission_type": p.permission_type,
                "duration_minutes": p.duration_minutes,
                "duration_text": p.duration_text,
                "status": p.status,
                "status_color": "green"
                if p.status in ["accepted", "approved"]
                else "red"
                if p.status == "rejected"
                else "orange",
                "department": p.department,
                "applied_date": p.created_at.strftime("%Y-%m-%d") if p.created_at else None,
                "permission_date": p.created_at.strftime("%Y-%m-%d") if p.created_at else None,
            }
            for p in permissions
        ]

        return JsonResponse(
            {"leaves": leave_list, "permissions": permission_list}, status=200
        )

    except Exception as e:
        print(f"[ERROR] {e}")
        return JsonResponse({"error": str(e)}, status=500)


# ========================== TL: UPDATE REQUEST STATUS ==========================

@api_view(["POST"])
def tlupdate_request_status(request):
    """
    Team Leader: Approve/Reject Leave or Permission Requests.
    - If permission_type = 'punch-in' and approved → auto punch-in entry.
    - If permission_type = 'punch-out' and approved → auto punch-out entry.
    """

    import pytz
    from datetime import datetime
    from django.utils import timezone

    try:
        # ---------------------- Read incoming data ----------------------
        req_type = request.data.get("type") or request.data.get("request_type")
        req_id = request.data.get("id") or request.data.get("request_id")
        status = request.data.get("status")
        leader_id = request.data.get("leader_id")


        print("Incoming Data =>", request.data)

        # Validate inputs
        missing = [k for k, v in {
            "type": req_type,
            "id": req_id,
            "status": status,
            "leader_id": leader_id
        }.items() if not v]
        if missing:
            return JsonResponse(
                {"error": f"Missing fields: {', '.join(missing)}"},
                status=400
            )

        # ---------------------- LEAVE REQUEST ----------------------
        if req_type.lower() == "leave":
            req = LeaveRequest.objects.get(id=req_id)
            req.status = status
            req.updated_by = leader_id
            req.updated_at = timezone.now()
            req.save()

            log_request_history(req, req_type, status, leader_id)
            return JsonResponse({"message": f"Leave {status} successfully"}, status=200)

        # ---------------------- PERMISSION REQUEST ----------------------
        elif req_type.lower() == "permission":
            req = PermissionRequest.objects.get(id=req_id)
            req.status = status
            req.updated_by = leader_id
            req.updated_at = timezone.now()
            req.save()

            # Only perform auto punch if approved
            if req.permission_type and status.lower() in ["accepted", "approved"]:
                punches = get_punch_collection()

                # Default office coordinates
                OFFICE_COORDS = (12.9716, 77.5946)  # Example: Bangalore
                office_lat, office_lon = OFFICE_COORDS

                # Convert time string to datetime in IST
                ist = pytz.timezone("Asia/Kolkata")
                try:
                    punch_time = datetime.strptime(req.time, "%I:%M %p").time()
                except Exception:
                    return JsonResponse({"error": f"Invalid time format: {req.time}"}, status=400)

                punch_datetime_ist = datetime.combine(req.created_at.date(), punch_time)
                punch_datetime_ist = ist.localize(punch_datetime_ist)
                punch_datetime_utc = punch_datetime_ist.astimezone(pytz.utc)

                # Determine punch type
                punch_type = "in" if req.permission_type.lower() == "punch-in" else \
                             "out" if req.permission_type.lower() == "punch-out" else None

                if punch_type:
                    # Check for duplicate same-day punch
                    existing_punch = punches.find_one({
                        "user_id": req.user_id,
                        "punch_type": punch_type,
                        "server_timestamp_ist": {"$regex": punch_datetime_ist.strftime("%Y-%m-%d")}
                    })

                    if not existing_punch:
                        punches.insert_one({
                            "user_id": req.user_id,
                            "user_name": req.user_name,
                            "user_email": getattr(req, "user_email", None),
                            "punch_type": punch_type,
                            "server_timestamp_ist": punch_datetime_ist.isoformat(),
                            "device_timestamp": punch_datetime_utc.isoformat(),
                            "coords": {"lat": office_lat, "lon": office_lon},
                            "distance_m_server": 0.0,
                            "created_at": punch_datetime_ist.isoformat(),
                            "auto_from_permission": True,
                            "source": "permission_auto",
                        })
                        print(f"[AUTO-PUNCH] {punch_type.upper()} created for {req.user_name}")
                    else:
                        print(f"[AUTO-PUNCH] Duplicate {punch_type.upper()} skipped for {req.user_name}")

            # Always log to history
            log_request_history(req, req_type, status, leader_id)
            return JsonResponse({"message": f"Permission {status} successfully"}, status=200)

        else:
            return JsonResponse({"error": "Invalid request type"}, status=400)

    except LeaveRequest.DoesNotExist:
        return JsonResponse({"error": "Leave request not found"}, status=404)
    except PermissionRequest.DoesNotExist:
        return JsonResponse({"error": "Permission request not found"}, status=404)
    except Exception as e:
        print(f"[ERROR] {e}")
        return JsonResponse({"error": str(e)}, status=500)

# ========================== TL: HISTORY ==========================
@api_view(["GET"])
def teamleader_history(request, leader_emp_id=None):
    try:
        history = RequestHistory.objects(action_by=leader_emp_id).order_by("-action_at")
        history_list = []

        for h in history:
            record = {
                "id": str(h.id),
                "request_id": h.request_id,
                "request_type": h.request_type,
                "user_id": h.user_id,
                "user_name": h.user_name,
                "department": h.department,
                "status": h.status,
                "status_color": "green"
                if h.status in ["accepted", "approved"]
                else "red"
                if h.status == "rejected"
                else "orange",
                "action_at": h.action_at.strftime("%Y-%m-%d %H:%M") if h.action_at else None,
                "action_by": h.action_by,
                "reason": h.reason,
                "permission_type": h.permission_type,
                "applied_date": h.created_at.strftime("%Y-%m-%d") if h.created_at else None,
            }

            if h.request_type == "leave":
                record["from_date"] = getattr(h, "from_date", None)
                record["to_date"] = getattr(h, "to_date", None)

            elif h.request_type == "permission":
                record["time"] = getattr(h, "time", None)
                record["duration_minutes"] = getattr(h, "duration_minutes", None)
                record["duration_text"] = getattr(h, "duration_text", None)
                record["permission_date"] = getattr(h, "created_at", None)

            history_list.append(record)

        return JsonResponse({"history": history_list}, status=200)

    except Exception as e:
        print(f"[ERROR] {e}")
        return JsonResponse({"error": str(e)}, status=500)
    
@csrf_exempt
def punchin_dashboard(request):
    if request.method != 'GET':
        return JsonResponse({'error': 'Use GET method only.'}, status=400)

    punches = get_punch_collection()
    ist = pytz.timezone('Asia/Kolkata')
    today = datetime.now(ist).date()

    try:
        # Get all in/out punch records for today
        punch_records = list(
            punches.find(
                {'punch_type': {'$in': ['in', 'out']}},
                {'_id': 0}
            ).sort('created_at', DESCENDING)
        )

        # Collect punches by user
        users_dict = {}
        for doc in punch_records:
            try:
                created_at = datetime.fromisoformat(doc['created_at'].replace('Z', '+00:00')).astimezone(ist)
                if created_at.date() != today:
                    continue

                user_id = doc.get('user_id')
                if user_id not in users_dict:
                    users_dict[user_id] = {
                        'user_id': user_id,
                        'user_name': doc.get('user_name'),
                        'user_email': doc.get('user_email'),
                        'in_time': None,
                        'out_time': None,
                        'distance_m_server_in': None,
                        'distance_m_server_out': None,
                    }

                if doc['punch_type'] == 'in':
                    users_dict[user_id]['in_time'] = created_at.strftime('%Y-%m-%d %H:%M:%S')
                    users_dict[user_id]['distance_m_server_in'] = doc.get('distance_m_server')
                elif doc['punch_type'] == 'out':
                    users_dict[user_id]['out_time'] = created_at.strftime('%Y-%m-%d %H:%M:%S')
                    users_dict[user_id]['distance_m_server_out'] = doc.get('distance_m_server')

            except Exception:
                continue

        return JsonResponse({
            'ok': True,
            'count': len(users_dict),
            'present_employees': list(users_dict.values())
        }, safe=False)

    except Exception as e:
        return JsonResponse({'error': f'Database error: {str(e)}'}, status=500)

# @csrf_exempt
# def punchin_dashboard(request):
#     if request.method != 'GET':
#         return JsonResponse({'error': 'Use GET method only.'}, status=400)

#     punches = get_punch_collection()
#     ist = pytz.timezone('Asia/Kolkata')
#     today = datetime.now(ist).date()

#     try:
#         # Get all in/out punch records for today
#         punch_records = list(
#             punches.find(
#                 {'punch_type': {'$in': ['in', 'out']}},
#                 {'_id': 0}
#             ).sort('created_at', DESCENDING)
#         )

#         # Collect punches by user
#         users_dict = {}
#         for doc in punch_records:
#             try:
#                 created_at = datetime.fromisoformat(doc['created_at'].replace('Z', '+00:00')).astimezone(ist)
#                 if created_at.date() != today:
#                     continue

#                 user_id = doc.get('user_id')
#                 if user_id not in users_dict:
#                     users_dict[user_id] = {
#                         'user_id': user_id,
#                         'user_name': doc.get('user_name'),
#                         'user_email': doc.get('user_email'),
#                         'in_time': None,
#                         'out_time': None,
#                         'distance_m_server_in': None,
#                         'distance_m_server_out': None,
#                     }

#                 if doc['punch_type'] == 'in':
#                     users_dict[user_id]['in_time'] = created_at.strftime('%Y-%m-%d %H:%M:%S')
#                     users_dict[user_id]['distance_m_server_in'] = doc.get('distance_m_server')
#                 elif doc['punch_type'] == 'out':
#                     users_dict[user_id]['out_time'] = created_at.strftime('%Y-%m-%d %H:%M:%S')
#                     users_dict[user_id]['distance_m_server_out'] = doc.get('distance_m_server')

#             except Exception:
#                 continue

#         return JsonResponse({
#             'ok': True,
#             'count': len(users_dict),
#             'present_employees': list(users_dict.values())
#         }, safe=False)

#     except Exception as e:
#         return JsonResponse({'error': f'Database error: {str(e)}'}, status=500)

def site_sessions_today(request):
    client = MongoClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]
    collection = db["site_sessions"]

    start_of_day = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    end_of_day = start_of_day + timedelta(days=1)

    sessions = list(collection.find({
        "created_at": {"$gte": start_of_day, "$lt": end_of_day}
    }, {
        "_id": 0,
        "user_id": 1,
        "client_distance_km": 1,
        "created_at": 1
    }))

    return JsonResponse({"sessions": sessions})

def get_punch_collection():
    client = MongoClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]
    return db['punches']

@csrf_exempt
def punch_records(request):
    """
    Returns all punches grouped by employee.
    Optional query params:
      - from_date (YYYY-MM-DD)
      - to_date (YYYY-MM-DD)
    """
    if request.method != "GET":
        return JsonResponse({"error": "Use GET"}, status=400)

    from_date = request.GET.get("from_date")
    to_date = request.GET.get("to_date")

    punches = get_punch_collection()

    # Build filter
    filter_query = {}
    if from_date or to_date:
        ist = pytz.timezone("Asia/Kolkata")
        date_filter = {}
        if from_date:
            start_dt = ist.localize(datetime.strptime(from_date, "%Y-%m-%d"))
            date_filter["$gte"] = start_dt.isoformat()
        if to_date:
            end_dt = ist.localize(datetime.strptime(to_date, "%Y-%m-%d"))
            date_filter["$lte"] = end_dt.isoformat()
        filter_query["server_timestamp_ist"] = date_filter

    punch_list = list(punches.find(filter_query, {"_id": 0}))

    # Group by employee_id
    grouped = {}
    for p in punch_list:
        user_id = p["user_id"]
        if user_id not in grouped:
            grouped[user_id] = {
                "id": user_id,
                "name": p.get("user_name", "Unknown"),
                "email": p.get("user_email", ""),
                "punches": [],
            }
        grouped[user_id]["punches"].append({
            "type": p.get("punch_type"),
            "time": p.get("server_timestamp_ist"),
            "distance_m": p.get("distance_m_server"),
        })

    return JsonResponse({"employees": list(grouped.values())})

from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from .models import SiteSession
import json

@csrf_exempt
def site_sessions_list(request):
    if request.method != 'GET':
        return JsonResponse({'error': 'GET required'}, status=400)

    # Optional: filter by user_id if provided
    user_id = request.GET.get('user_id')

    if user_id:
        sessions = SiteSession.objects.filter(user_id=user_id).order_by('-created_at')
    else:
        sessions = SiteSession.objects.all().order_by('-created_at')

    data = []
    for s in sessions:
        data.append({
            'session_id': str(s.id),
            'user_id': s.user_id,
            'user_name': s.user_name,
            'user_email': s.user_email,
            'client_distance_km': s.client_distance_km,
            'client_distance_m': s.client_distance_m,
            'office_logout_time': s.office_logout_time.isoformat() if s.office_logout_time else None,
            'client_login_time': s.client_login_time.isoformat() if s.client_login_time else None,
            'client_logout_time': s.client_logout_time.isoformat() if s.client_logout_time else None,
            'office_login_time': s.office_login_time.isoformat() if s.office_login_time else None,
            'total_duration_minutes': s.total_duration_minutes,
            'client_duration_minutes': s.client_duration_minutes,
            'office_logout_reason': s.office_logout_reason,
            'client_address': s.client_address,
            'reason': s.office_logout_reason,
            'office_logout_reason': s.office_logout_reason,
            'created_at': s.created_at.isoformat() if s.created_at else None,
            'updated_at': s.updated_at.isoformat() if s.updated_at else None,
        })
    return JsonResponse({'success': True, 'sessions': data}, status=200)

# empmanage/views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.core.mail import send_mail
from django.conf import settings
from .models import TeamLeader, TeamLeaderOTP

# -------------------------------
# 1️⃣ Send OTP to Email
# -------------------------------
class TeamLeaderForgotPasswordView(APIView):
    def post(self, request):
        email = request.data.get("email")

        if not email:
            return Response({"success": False, "message": "Email is required"}, status=400)

        # Check if TeamLeader exists
        leader = TeamLeader.objects(email=email).first()
        if not leader:
            return Response({"success": False, "message": "Email not found"})

        # Delete old OTPs if any
        TeamLeaderOTP.objects(email=email).delete()

        # Create new OTP
        otp = TeamLeaderOTP.generate_otp()
        TeamLeaderOTP(email=email, otp=otp).save()

        # Send OTP Email
        send_mail(
            subject="Team Leader Password Reset OTP",
            message=f"Hello {leader.name},\n\nYour OTP for password reset is: {otp}\n\nIf you did not request this, please ignore this email.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )

        return Response({"success": True, "message": "OTP sent successfully to your email."}, status=200)

# -------------------------------
# 2️⃣ Verify OTP
# -------------------------------
class TeamLeaderVerifyOTPView(APIView):
    def post(self, request):
        email = request.data.get("email")
        otp = request.data.get("otp")

        if not email or not otp:
            return Response({"success": False, "message": "Email and OTP are required"}, status=400)

        record = TeamLeaderOTP.objects(email=email, otp=otp).first()
        if not record:
            return Response({"success": False, "message": "Invalid OTP"}, status=400)

        # OTP verified → delete it
        record.delete()
        return Response({"success": True, "message": "OTP verified successfully"}, status=200)


# -------------------------------
# 3️⃣ Reset Password
# -------------------------------
class TeamLeaderResetPasswordView(APIView):
    def post(self, request):
        email = request.data.get("email")
        new_password = request.data.get("new_password")

        if not email or not new_password:
            return Response({"success": False, "message": "Email and new password are required"}, status=400)

        leader = TeamLeader.objects(email=email).first()
        if not leader:
            return Response({"success": False, "message": "Email not found"}, status=404)

        leader.password = new_password
        leader.save()

        return Response({"success": True, "message": "Password reset successfully"}, status=200)

# -------------------------------
# ADMIN FORGOT PASSWORD MODULE
# -------------------------------
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.core.mail import send_mail
from django.conf import settings
from .models import Admin, AdminOTP  # ✅ Import your Admin and AdminOTP models


# -------------------------------
# 1️⃣ Send OTP to Email
# -------------------------------
class AdminForgotPasswordView(APIView):
    def post(self, request):
        email = request.data.get("email")

        if not email:
            return Response({"success": False, "message": "Email is required"}, status=400)

        # ✅ Check if Admin exists
        admin = Admin.objects(email=email).first()
        if not admin:
            return Response({"success": False, "message": "Admin not found"}, status=404)

        # ✅ Delete old OTPs
        AdminOTP.objects(email=email).delete()

        # ✅ Create new OTP
        otp = AdminOTP.generate_otp()
        AdminOTP(email=email, otp=otp).save()

        # ✅ Send OTP Email
        send_mail(
            subject="Admin Password Reset OTP",
            message=f"Hello {admin.name},\n\nYour OTP for password reset is: {otp}\n\nIf you did not request this, please ignore this email.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )

        return Response({"success": True, "message": "OTP sent successfully to your email."}, status=200)


# -------------------------------
# 2️⃣ Verify OTP
# -------------------------------
class AdminVerifyOTPView(APIView):
    def post(self, request):
        email = request.data.get("email")
        otp = request.data.get("otp")

        if not email or not otp:
            return Response({"success": False, "message": "Email and OTP are required"}, status=400)

        record = AdminOTP.objects(email=email, otp=otp).first()
        if not record:
            return Response({"success": False, "message": "Invalid OTP"}, status=400)

        # ✅ OTP verified → delete record
        record.delete()
        return Response({"success": True, "message": "OTP verified successfully"}, status=200)


# -------------------------------
# 3️⃣ Reset Password
# -------------------------------
import hashlib

class AdminResetPasswordView(APIView):
    def post(self, request):
        email = request.data.get("email")
        new_password = request.data.get("new_password")

        if not email or not new_password:
            return Response({"success": False, "message": "Email and new password are required"}, status=400)

        admin = Admin.objects(email=email).first()
        if not admin:
            return Response({"success": False, "message": "Admin not found"}, status=404)

        # ✅ Hash the new password before saving
        hashed_password = hashlib.sha256(new_password.encode()).hexdigest()
        admin.password = hashed_password
        admin.save()

        return Response({"success": True, "message": "Password reset successfully"}, status=200)


from rest_framework.views import APIView
from rest_framework.response import Response
from datetime import datetime, date, timedelta
from .models import LeaveRequest
# -----------------------------------------------------------
# 1. CHECK TODAY + MONTHLY COUNT (Frontend uses this)
# -----------------------------------------------------------
class CheckSickLeaveToday(APIView):
    def get(self, request, emp_id):
        today = date.today()

        # ----- Today Range -----
        today_start = datetime.combine(today, datetime.min.time())
        today_end = datetime.combine(today, datetime.max.time())

        exists_today = LeaveRequest.objects(
            user_id=emp_id,
            is_sick_leave=True,
            from_date__gte=today_start,
            from_date__lte=today_end
        ).first()

        taken_today = exists_today is not None

        # ----- Month Range -----
        first_day = date(today.year, today.month, 1)
        if today.month == 12:
            next_month = date(today.year + 1, 1, 1)
        else:
            next_month = date(today.year, today.month + 1, 1)

        last_day = next_month - timedelta(days=1)

        month_start = datetime.combine(first_day, datetime.min.time())
        month_end = datetime.combine(last_day, datetime.max.time())

        monthly_count = LeaveRequest.objects(
            user_id=emp_id,
            is_sick_leave=True,
            from_date__gte=month_start,
            from_date__lte=month_end
        ).count()

        return Response({
            "taken": taken_today,
            "monthly_count": monthly_count
        })


# -----------------------------------------------------------
# 2. CREATE SICK LEAVE (Enforces 3 per month)
# -----------------------------------------------------------
class CreateSickLeave(APIView):
    def post(self, request):
        data = request.data
        emp_id = data.get("user_id")

        today = date.today()

        # ----- Today -----
        today_start = datetime.combine(today, datetime.min.time())
        today_end = datetime.combine(today, datetime.max.time())

        exists_today = LeaveRequest.objects(
            user_id=emp_id,
            is_sick_leave=True,
            from_date__gte=today_start,
            from_date__lte=today_end
        ).first()

        if exists_today:
            return Response({"status": "exists"})   # already applied today

        # ----- Month Range -----
        first_day = date(today.year, today.month, 1)

        if today.month == 12:
            next_month = date(today.year + 1, 1, 1)
        else:
            next_month = date(today.year, today.month + 1, 1)

        last_day = next_month - timedelta(days=1)

        month_start = datetime.combine(first_day, datetime.min.time())
        month_end = datetime.combine(last_day, datetime.max.time())

        monthly_count = LeaveRequest.objects(
            user_id=emp_id,
            is_sick_leave=True,
            from_date__gte=month_start,
            from_date__lte=month_end
        ).count()

        # ----- LIMIT: Only 3 sick leaves per month -----
        MONTH_LIMIT = 3
        if monthly_count >= MONTH_LIMIT:
            return Response({"status": "limit"})  # BLOCK

        # ----- CREATE LEAVE -----
        LeaveRequest(
            user_id=data.get("user_id"),
            user_name=data.get("user_name"),
            department=data.get("department"),
            from_date=today_start,
            to_date=today_start,
            reason=data.get("reason", "Sick Leave"),
            is_sick_leave=True
        ).save()

        return Response({"status": "success"})

# -----------------------------------------------------------
# 3. Old (optional) endpoint – Not required anymore
# -----------------------------------------------------------
# You can remove this if not needed
class SickCountThisMonth(APIView):
    def get(self, request, emp_id):
        today = date.today()
        first_day = date(today.year, today.month, 1)

        if today.month == 12:
            next_month = date(today.year + 1, 1, 1)
        else:
            next_month = date(today.year, today.month + 1, 1)

        last_day = next_month - timedelta(days=1)

        start_dt = datetime.combine(first_day, datetime.min.time())
        end_dt = datetime.combine(last_day, datetime.max.time())

        count = LeaveRequest.objects(
            user_id=emp_id,
            is_sick_leave=True,
            from_date__gte=start_dt,
            from_date__lte=end_dt
        ).count()

        return Response({"count": count})
    


    #VDesk views
# from rest_framework.decorators import api_view
# from rest_framework.response import Response
# from rest_framework import status
# from bson import ObjectId
# from django.core.mail import EmailMessage
# from django.core.files.storage import default_storage
# from django.conf import settings
# from datetime import datetime
# import os
# import traceback
# from .send_sms import send_sms
# from .utils.bsnl_sms import send_bsnl_sms
# from rest_framework.views import APIView
# from .models import (
#     User,
#     Staff,
#     DeletedStaff,
#     BookServiceComplaint,  # ✅ merged model
#     SentEmail
# )
# from .serializers import (
#     UserSerializer,
#     StaffSerializer,
#     BookServiceComplaintSerializer
# )

# import pandas as pd
# import uuid
# from datetime import datetime
# from rest_framework.views import APIView
# from rest_framework.response import Response
# from rest_framework import status
# from user.models import BookServiceComplaint   # update path if needed

# from datetime import datetime

# import pandas as pd
# from django.http import HttpResponse
# from rest_framework.views import APIView
# from user.models import BookServiceComplaint

# from django.http import HttpResponse
# from openpyxl import Workbook
# from .models import BookServiceComplaint

# from rest_framework.views import APIView
# from django.http import HttpResponse
# from django.db.models import Q
# from openpyxl import Workbook
# from .models import BookServiceComplaint
# from datetime import datetime


# from rest_framework.decorators import api_view
# from rest_framework.response import Response
# from rest_framework import status
# from .models import BookServiceComplaint
# from .serializers import BookServiceComplaintSerializer

# @api_view(["DELETE"])
# def delete_invoice_file(request, complaint_id):
#     complaint = BookServiceComplaint.objects(id=ObjectId(complaint_id)).first()
#     if not complaint:
#         return Response({"error": "Complaint not found"}, status=404)

#     delete_type = request.data.get("type", "all")  # image / pdf / all

#     # Nothing to delete → still OK
#     if not complaint.invoice_image:
#         return Response({"success": True, "message": "Invoice already deleted"})

#     for key in ["image", "pdf"]:
#         if delete_type in ["all", key]:
#             file_url = complaint.invoice_image.get(key)
#             if file_url:
#                 try:
#                     file_path = file_url.replace(settings.MEDIA_URL, "")
#                     default_storage.delete(file_path)
#                 except:
#                     pass
#                 complaint.invoice_image.pop(key, None)

#     # Clean empty dict
#     if not complaint.invoice_image:
#         complaint.invoice_image = None

#     complaint.save()

#     return Response({
#         "success": True,
#         "message": "Invoice deleted successfully"
#     })



# from django.conf import settings
# from django.core.files.storage import default_storage
# from rest_framework.decorators import api_view
# from rest_framework.response import Response
# from bson import ObjectId
# import os

# @api_view(["POST"])
# def upload_invoice_image(request, complaint_id):
#     complaint = BookServiceComplaint.objects(id=ObjectId(complaint_id)).first()
#     if not complaint:
#         return Response({"error": "Complaint not found"}, status=404)

#     file = request.FILES.get("file")
#     file_type = request.data.get("type")  # "image" or "pdf"

#     if not file or file_type not in ["image", "pdf"]:
#         return Response({"error": "File and valid type required"}, status=400)

#     # 🔍 Validate file type
#     if file_type == "image" and file.content_type not in ["image/jpeg", "image/png"]:
#         return Response({"error": "Only JPG / PNG images allowed"}, status=400)

#     if file_type == "pdf" and file.content_type != "application/pdf":
#         return Response({"error": "Only PDF files allowed"}, status=400)

#     # ✅ Ensure invoice_image is a dict
#     if not complaint.invoice_image:
#         complaint.invoice_image = {}

#     # 🧹 OPTIONAL: remove old file of same type (replace behavior)
#     old_url = complaint.invoice_image.get(file_type)
#     if old_url:
#         try:
#             old_path = old_url.replace(settings.MEDIA_URL, "")
#             default_storage.delete(old_path)
#         except:
#             pass

#     # 📁 Save file (safe filename)
#     ext = os.path.splitext(file.name)[1]
#     filename = f"invoices/{complaint.complaint_no}_{file_type}{ext}"
#     path = default_storage.save(filename, file)

#     # 🔥 SAVE ABSOLUTE URL (VERY IMPORTANT)
#     complaint.invoice_image[file_type] = request.build_absolute_uri(
#         settings.MEDIA_URL + path
#     )

#     complaint.save()

#     return Response({
#         "success": True,
#         "invoice_image": complaint.invoice_image
#     })

# @api_view(['PATCH'])
# def complaint_update_by_complaint_no(request, complaint_no):
#     try:
#         complaint = BookServiceComplaint.objects.get(complaint_no=complaint_no)
#     except BookServiceComplaint.DoesNotExist:
#         return Response(
#         "error": "Complaint not found"},
#             status=status.HTTP_404_NOT_FOUND
#         )

#     serializer = BookServiceComplaintSerializer(
#         complaint,
#         data=request.data,
#         partial=True
#     )

#     if serializer.is_valid():
#         serializer.save()
#         return Response(serializer.data, status=status.HTTP_200_OK)

#     return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# class ExportBookServiceComplaintsExcel(APIView):
#     def get(self, request):

#         # ⭐ GET all filter params (matching frontend)
#         complaint_no = request.GET.get("complaint_no")
#         customer_name = request.GET.get("customer_name")
#         product_id = request.GET.get("product_id")
#         staff_name = request.GET.get("staff_name")
#         status_filter = request.GET.get("status")

#         company = request.GET.get("company")
#         customer_email = request.GET.get("customer_email")
#         phone = request.GET.get("phone")
#         address = request.GET.get("address")
#         details = request.GET.get("details")
#         payment_method = request.GET.get("payment_method")
#         remarks = request.GET.get("remarks")

#         date_from = request.GET.get("from_date")
#         date_to = request.GET.get("to_date")

#         complaints = BookServiceComplaint.objects.all()

#         # ⭐ APPLY FILTERS
#         if complaint_no:
#             complaints = complaints.filter(complaint_no__icontains=complaint_no)

#         if customer_name:
#             complaints = complaints.filter(customer_name__icontains=customer_name)

#         if product_id:
#             complaints = complaints.filter(product_id__icontains=product_id)

#         if staff_name:
#             complaints = complaints.filter(staff_name__icontains=staff_name)

#         if status_filter and status_filter.lower() != "all":
#             complaints = complaints.filter(status__iexact=status_filter)

#         if company:
#             complaints = complaints.filter(company__icontains=company)

#         if customer_email:
#             complaints = complaints.filter(customer_email__icontains=customer_email)

#         if phone:
#             complaints = complaints.filter(phone__icontains=phone)

#         if address:
#             complaints = complaints.filter(address__icontains=address)

#         if details:
#             complaints = complaints.filter(details__icontains=details)

#         if payment_method:
#             complaints = complaints.filter(payment_method__icontains=payment_method)

#         if remarks:
#             complaints = complaints.filter(remarks__icontains=remarks)

#         # ⭐ FIXED DATE RANGE FILTER (MongoEngine compatible)
#         from datetime import datetime

#         if date_from:
#             try:
#                 start = datetime.strptime(date_from, "%Y-%m-%d")
#                 complaints = complaints.filter(date_created__gte=start)
#             except:
#                 pass

#         if date_to:
#             try:
#                 end = datetime.strptime(date_to, "%Y-%m-%d")
#                 end = end.replace(hour=23, minute=59, second=59)
#                 complaints = complaints.filter(date_created__lte=end)
#             except:
#                 pass

#         # ⭐ EXCEL EXPORT
#         wb = Workbook()
#         ws = wb.active
#         ws.title = "Complaints Export"

#         ws.append([
#             "Complaint No",
#             "Company",
#             "Customer Name",
#             "Customer Email",
#             "Phone",
#             "Address",
#             "Product ID",
#             "Details",
#             "Assigned",
#             "Staff Name",
#             "Status",
#             "Payment Method",
#             "Payment Done",
#             "Remarks",
#             "Date Created",
#             "Due Date",
#         ])

#         for c in complaints:
#             ws.append([
#                 c.complaint_no,
#                 c.company,
#                 c.customer_name,
#                 c.customer_email,
#                 c.phone,
#                 c.address,
#                 c.product_id,
#                 c.details,
#                 "Yes" if c.assigned else "No",
#                 c.staff_name or "",
#                 c.status,
#                 c.payment_method,
#                 "Yes" if getattr(c, "payment_done", False) else "No",   # ✅ ADDED
#                 c.remarks,
#                 c.date_created.strftime("%Y-%m-%d %H:%M") if c.date_created else "",
#                 c.due_date.strftime("%Y-%m-%d") if getattr(c, "due_date", None) else "",
#             ])

#         response = HttpResponse(
#             content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
#         )
#         response["Content-Disposition"] = "attachment; filename=complaints.xlsx"
#         wb.save(response)
#         return response


# @api_view(['GET'])
# def preview_complaint_no(request):
#     return Response({"complaint_no": generate_complaint_no()})

# def generate_complaint_no():
#     # Always use current year
#     current_year = datetime.now().year
#     prefix = f"{current_year}-COMPLAINT-"

#     # Get last saved complaint for this year
#     last_entry = (
#         BookServiceComplaint.objects(complaint_no__startswith=prefix)
#         .order_by('-complaint_no')
#         .first()
#     )

#     # If no complaint exists yet → start with 001
#     if not last_entry:
#         return f"{prefix}001"

#     # Extract last numeric part safely
#     try:
#         last_no_str = last_entry.complaint_no.replace(prefix, "").strip()
#         last_no = int(last_no_str)
#     except:
#         last_no = 0

#     # Increment for next complaint
#     next_no = last_no + 1

#     # Return formatted output
#     return f"{prefix}{next_no:03d}"


# class ImportComplaintExcel(APIView):
#     def post(self, request):
#         file = request.FILES.get("file")

#         if not file:
#             return Response(
#                 {"error": "No file uploaded"},
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         try:
#             # ================= READ EXCEL =================
#             df = pd.read_excel(file)
#             df.columns = df.columns.str.lower().str.strip()

#             inserted = 0

#             # ================= SAFE HELPERS =================
#             def safe_str(val):
#                 if pd.isna(val) or val is None:
#                     return ""
#                 return str(val).strip()

#             def safe_bool(val):
#                 if pd.isna(val) or val is None:
#                     return False
#                 if isinstance(val, bool):
#                     return val
#                 return str(val).strip().lower() in ["1", "yes", "true", "y"]

#             def safe_datetime(val):
#                 if pd.isna(val) or val in ["", None]:
#                     return None
#                 try:
#                     return pd.to_datetime(val)
#                 except:
#                     return None

#             def safe_date_only(val):
#                 if pd.isna(val) or val in ["", None]:
#                     return None
#                 try:
#                     return pd.to_datetime(val).date()
#                 except:
#                     return None

#             # ================= PROCESS ROWS =================
#             for _, row in df.iterrows():

#                 staff_name = safe_str(row.get("staff_name"))
#                 assigned_value = True if staff_name else False

#                 new_complaint = BookServiceComplaint(
#                     # 🔥 ALWAYS NEW
#                     complaint_no=generate_complaint_no(),

#                     company=safe_str(row.get("company")),
#                     customer_name=safe_str(
#                         row.get("customer_name") or row.get("name")
#                     ),
#                     customer_email=safe_str(row.get("customer_email")),
#                     phone=safe_str(row.get("phone")),
#                     address=safe_str(row.get("address")),
#                     product_id=safe_str(row.get("product_id")),
#                     invoice_id=safe_str(row.get("invoice_id")) or None,

#                     details=safe_str(
#                         row.get("details") or row.get("complaint")
#                     ),

#                     assigned=assigned_value,
#                     staff_name=staff_name,
#                     assigned_at=safe_datetime(row.get("assigned_at")),

#                     status=safe_str(row.get("status")) or "pending",
#                     payment_method=safe_str(row.get("payment_method")),
#                     payment_done=safe_bool(row.get("payment_done")),

#                     remarks=safe_str(row.get("remarks")),
#                     due_date=safe_datetime(row.get("due_date")),
#                     completed_date=safe_date_only(row.get("completed_date")),
#                 )

#                 new_complaint.save()
#                 inserted += 1

#             return Response(
#                 {
#                     "message": "Excel imported successfully",
#                     "inserted": inserted,
#                 },
#                 status=status.HTTP_200_OK
#             )

#         except Exception as e:
#             print("❌ IMPORT ERROR:", str(e))
#             return Response(
#                 {"error": str(e)},
#                 status=status.HTTP_500_INTERNAL_SERVER_ERROR
#             )


# # ------------------------------
# # ✅ User Login
# # ------------------------------
# @api_view(['POST'])
# def login(request):
#     full_name = request.data.get('full_name')
#     password = request.data.get('password')

#     user = User.objects(full_name=full_name).first()
#     if not user:
#         return Response({"success": False, "error": "Invalid username"}, status=400)

#     if user.password != password:
#         return Response({"success": False, "error": "password incorrect"}, status=400)

#     return Response({"success": True, "message": "Login successful"})


# # ------------------------------
# # ✅ Add Staff (with photo upload)
# # ------------------------------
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


# # ------------------------------
# # ✅ Dashboard Stats
# # ------------------------------
# @api_view(['GET'])
# def dashboard_stats(request):
#     total = BookServiceComplaint.objects.count()
#     completed = BookServiceComplaint.objects(status="completed").count()
#     pending = BookServiceComplaint.objects(status="pending").count()
#     return Response({
#         "total_complaints": total,
#         "completed": completed,
#         "pending": pending
#     })


# # ------------------------------
# # ✅ Complaint CRUD (using merged model)
# # ------------------------------
# from datetime import datetime
# from rest_framework.decorators import api_view
# from rest_framework.response import Response
# from rest_framework import status

# @api_view(['GET', 'POST'])
# def complaint_list(request):
#     if request.method == 'GET':
#         complaints = BookServiceComplaint.objects.order_by('-date_created')

#         # ⭐ GET FILTER PARAMETERS
#         complaint_no = request.GET.get("complaint_no")
#         customer_name = request.GET.get("customer_name")
#         product_id = request.GET.get("product_id")
#         staff_name = request.GET.get("staff_name")
#         status_filter = request.GET.get("status")
#         from_date = request.GET.get("from_date")
#         to_date = request.GET.get("to_date")

#         # ⭐ APPLY FILTERS
#         if complaint_no:
#             complaints = complaints.filter(complaint_no__icontains=complaint_no)

#         if customer_name:
#             complaints = complaints.filter(customer_name__icontains=customer_name)

#         if product_id:
#             complaints = complaints.filter(product_id__icontains=product_id)

#         if staff_name:
#             complaints = complaints.filter(staff_name__icontains=staff_name)

#         if status_filter and status_filter.lower() != "all":
#             complaints = complaints.filter(status__iexact=status_filter)

#         # ⭐ FIXED DATE RANGE (MongoEngine compatible)
#         if from_date:
#             try:
#                 start = datetime.strptime(from_date, "%Y-%m-%d")
#                 complaints = complaints.filter(date_created__gte=start)
#             except:
#                 pass

#         if to_date:
#             try:
#                 end = datetime.strptime(to_date, "%Y-%m-%d")
#                 end = end.replace(hour=23, minute=59, second=59)
#                 complaints = complaints.filter(date_created__lte=end)
#             except:
#                 pass

#         # ⭐ RETURN FILTERED RESULTS
#         serializer = BookServiceComplaintSerializer(complaints, many=True)
#         return Response(serializer.data)

#     # ===================================================================
#     # POST method (unchanged)
#     # ===================================================================
#     elif request.method == 'POST':
#         serializer = BookServiceComplaintSerializer(data=request.data)
#         if serializer.is_valid():
#             complaint = serializer.save()

#             if complaint.customer_email:
#                 subject = f"Complaint Received - {complaint.complaint_no}"
#                 message = (
#                     f"Dear {complaint.customer_name},\n\n"
#                     f"Your complaint ({complaint.complaint_no}) has been registered successfully.\n"
#                     f"Issue: {complaint.details}\n"
#                     f"Product ID: {complaint.product_id}\n"
#                     f"Our team will contact you soon.\n\n"
#                     f"Thank you,\nService Team"
#                 )
#                 try:
#                     send_email_utf8(subject, message, [complaint.customer_email])
#                 except Exception as e:
#                     print("❌ Failed to send registration email:", e)

#             return Response(serializer.data, status=status.HTTP_201_CREATED)

#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# @api_view(['GET', 'PUT'])
# def complaint_detail(request, pk):
#     try:
#         complaint = BookServiceComplaint.objects.get(id=ObjectId(pk))
#     except BookServiceComplaint.DoesNotExist:
#         return Response({"error": "Complaint not found"}, status=status.HTTP_404_NOT_FOUND)

#     if request.method == 'GET':
#         serializer = BookServiceComplaintSerializer(complaint)
#         return Response(serializer.data)

#     elif request.method == 'PUT':
#         serializer = BookServiceComplaintSerializer(complaint, data=request.data, partial=True)
#         if serializer.is_valid():
#             complaint = serializer.save()

#             # -----------------------------
#             # 🔥 SEND EMAIL + SMS ON COMPLETED
#             # -----------------------------
#             if complaint.status and complaint.status.lower() == "completed":
                
#                 # --------------------
#                 # Get Staff record
#                 # --------------------
#                 staff = Staff.objects(name=complaint.staff_name).first()

#                 # =====================
#                 # 📩 EMAIL TO CUSTOMER
#                 # =====================
#                 if complaint.customer_email:
#                     email_subject_cust = f"Service Completed - {complaint.complaint_no}"
#                     email_body_cust = (
#                         f"Dear {complaint.customer_name},\n\n"
#                         f"Your complaint ({complaint.complaint_no}) has been completed.\n"
#                         f"Completed By: {complaint.staff_name}\n"
#                         f"Complaint Details: {complaint.details}\n"
#                         f"Payment Method: {complaint.payment_method}\n"
#                         f"Remarks: {complaint.remarks}\n\n"
#                         f"Thank you for choosing our service.\n"
#                         f"V-Desk Service Team"
#                     )
#                     try:
#                         send_email_utf8(email_subject_cust, email_body_cust, [complaint.customer_email])
#                         print("📧 CUSTOMER EMAIL SENT")
#                     except Exception as e:
#                         print("❌ CUSTOMER EMAIL ERROR:", e)


#                 # =====================
#                 # 📩 EMAIL TO STAFF
#                 # =====================
#                 if staff and staff.email:
#                     email_subject_staff = f"Job Completed - {complaint.complaint_no}"
#                     email_body_staff = (
#                         f"Hi {staff.name},\n\n"
#                         f"You have successfully completed the complaint.\n\n"
#                         f"Complaint No: {complaint.complaint_no}\n"
#                         f"Customer: {complaint.customer_name}\n"
#                         f"Details: {complaint.details}\n"
#                         f"Payment Method: {complaint.payment_method}\n"
#                         f"Remarks: {complaint.remarks}\n\n"
#                         f"Please report to admin with invoice.\n\n"
#                         f"V-Desk Service Admin"
#                     )
#                     try:
#                         send_email_utf8(email_subject_staff, email_body_staff, [staff.email])
#                         print("📧 STAFF EMAIL SENT")
#                     except Exception as e:
#                         print("❌ STAFF EMAIL ERROR:", e)


#                 # ====================
#                 # 📱 SMS TO CUSTOMER
#                 # ====================
#                 # 🔥 FIXED HERE
#                 if complaint.phone:
#                     customer_sms = (
#                         f"V-Desk Service:\n"
#                         f"Hi {complaint.customer_name}, your complaint {complaint.complaint_no} "
#                         f"has been marked completed.\n"
#                         f"Details: {complaint.details}\n"
#                         f"Payment: {complaint.payment_method}\n"
#                         f"Remarks: {complaint.remarks}"
#                     )
#                     try:
#                         send_sms(complaint.phone, customer_sms)
#                         print("📩 CUSTOMER SMS SENT")
#                     except Exception as e:
#                         print("❌ CUSTOMER SMS ERROR:", e)


#                 # ====================
#                 # 📱 SMS TO STAFF
#                 # ====================
#                 if staff and staff.phone:
#                     staff_sms = (
#                         f"Job Completed!\n"
#                         f"Complaint No: {complaint.complaint_no}\n"
#                         f"Customer: {complaint.customer_name}\n"
#                         f"Details: {complaint.details}\n"
#                         f"Payment: {complaint.payment_method}\n"
#                         f"Remarks: {complaint.remarks}"
#                     )
#                     try:
#                         send_sms(staff.phone, staff_sms)
#                         print("📩 STAFF SMS SENT")
#                     except Exception as e:
#                         print("❌ STAFF SMS ERROR:", e)

#             return Response(serializer.data)

#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



# # ------------------------------
# # ✅ Helper to send UTF-8 Email
# # ------------------------------
# def send_email_utf8(subject, message, recipient_list):
#     subject = subject.replace('\xa0', ' ').strip()
#     message = message.replace('\xa0', ' ').strip()
#     email = EmailMessage(subject=subject, body=message, from_email=settings.EMAIL_HOST_USER, to=recipient_list)
#     email.encoding = 'utf-8'
#     email.send(fail_silently=False)


# # ------------------------------
# # ✅ Update Complaint Status
# # ------------------------------
# # ------------------------------
# # Update Complaint Status with SMS
# # ------------------------------
# from dateutil import parser as dateutil_parser   # <-- make sure this import is at top


# @api_view(['PUT'])
# def update_complaint(request, complaint_id):
#     try:
#         complaint = BookServiceComplaint.objects.get(id=ObjectId(complaint_id))
#     except BookServiceComplaint.DoesNotExist:
#         print("❌ Complaint not found.")
#         return Response({"error": "Complaint not found"}, status=404)

#     # ----------------------------
#     # Update complaint fields
#     # ----------------------------
#     complaint.status = request.data.get("status", complaint.status)
#     if complaint.status:
#         complaint.status = complaint.status.strip().lower()  # normalize

#     complaint.payment_method = request.data.get("payment_method", complaint.payment_method)
#     complaint.remarks = request.data.get("remarks", complaint.remarks)
#     complaint.details = request.data.get("details", complaint.details)
#     complaint.staff_name = request.data.get("staff_name", complaint.staff_name)

#     # ----------------------------
#     # ✅ NEW → Save payment_done (ADDED)
#     # ----------------------------
#     payment_done = request.data.get("payment_done")
#     if payment_done is not None:
#         complaint.payment_done = payment_done

#     # ----------------------------
#     # ⭐ NEW → Save Due Date
#     # ----------------------------
#     due_date_raw = request.data.get("due_date")
#     if due_date_raw:
#         try:
#             due_dt = dateutil_parser.parse(due_date_raw)
#             complaint.due_date = due_dt
#             print("📌 Saved Due Date:", due_dt)
#         except Exception as e:
#             print("❌ Failed to parse due_date:", e)

#     # ----------------------------
#     # Save complaint
#     # ----------------------------
#     complaint.save()

#     print(f"🔥 Updated complaint {complaint.complaint_no} - Status: {complaint.status}")

#     return Response({"message": "Complaint updated and SMS sent successfully"})




# # ------------------------------
# # ✅ Send Email API
# # ------------------------------
# @api_view(['POST'])
# def send_email(request):
#     to = request.data.get('to')
#     subject = request.data.get('subject')
#     message = request.data.get('message')

#     if not all([to, subject, message]):
#         return Response({"error": "All fields are required"}, status=400)

#     try:
#         send_email_utf8(subject, message, [to])
#         SentEmail(to=to, subject=subject, message=message).save()
#         return Response({"success": True, "message": "Email sent successfully"})
#     except Exception as e:
#         return Response({"success": False, "error": str(e)}, status=500)


# # ------------------------------
# # ✅ Get All Complaints
# # ------------------------------
# @api_view(['GET'])
# def get_complaints(request):
#     complaints = BookServiceComplaint.objects.all()
#     serializer = BookServiceComplaintSerializer(complaints, many=True)
#     return Response(serializer.data)


# # ------------------------------
# # ✅ Book Service (Complaint Creation)
# # ------------------------------
# from rest_framework.views import APIView

# from rest_framework.views import APIView
# from rest_framework.response import Response
# from rest_framework import status
# from datetime import datetime
# from .models import Staff, BookServiceComplaint


# # ------------------------------
# # ✅ Create New Complaint
# # ------------------------------
# class BookServiceCreateView(APIView):
#     def post(self, request):

#         # Convert request data to a mutable dict
#         data = request.data.copy()

#         # 🔥 Auto-generate complaint number here
#         data["complaint_no"] = generate_complaint_no()

#         serializer = BookServiceComplaintSerializer(data=data)

#         if serializer.is_valid():
#             serializer.save()
#             return Response(
#                 {
#                     "success": True,
#                     "message": "Complaint created successfully",
#                     "complaint_no": data["complaint_no"]
#                 },
#                 status=status.HTTP_201_CREATED
#             )

#         return Response(
#             {"success": False, "errors": serializer.errors},
#             status=status.HTTP_400_BAD_REQUEST
#         )


# # ------------------------------
# # ✅ Select Staff (Available / Pending)
# # ------------------------------
# from mongoengine.queryset.visitor import Q
# class SelectStaffListView(APIView):
#     def get(self, request):
#         mode = request.GET.get("mode", "available")

#         # -------------------
#         # AVAILABLE STAFF MODE
#         # -------------------
#         if mode == "available":
#             available_staffs = Staff.objects(is_active=True)

#             data = []
#             for s in available_staffs:
#                 if s.photo_url:
#                     photo_url = s.photo_url if s.photo_url.startswith("http") else request.build_absolute_uri(s.photo_url)
#                 else:
#                     photo_url = ""

#                 data.append({
#                     "name": s.name,
#                     "phone": s.phone,
#                     "location": s.location,
#                     "photo_url": photo_url,
#                 })

#             return Response(data, status=status.HTTP_200_OK)

#         # -------------------
#         # PENDING STAFF MODE
#         # -------------------
#         elif mode == "pending":
#             assignments = BookServiceComplaint.objects(status="pending")
#             grouped_data = {}

#             for a in assignments:
#                 staff = Staff.objects(name=a.staff_name).first()
#                 if not staff:
#                     continue

#                 photo_url = staff.photo_url if staff.photo_url and staff.photo_url.startswith("http") \
#                     else request.build_absolute_uri(staff.photo_url) if staff.photo_url else ""

#                 if staff.name not in grouped_data:
#                     grouped_data[staff.name] = {
#                         "name": staff.name,
#                         "phone": staff.phone,
#                         "location": staff.location,
#                         "photo_url": photo_url,
#                         "complaints": []
#                     }

#                 grouped_data[staff.name]["complaints"].append({
#                     "complaint_no": a.complaint_no,
#                     "customer_address": a.address,
#                     "customer_phone": a.phone,
#                 })

#             data = list(grouped_data.values())
#             return Response(data, status=status.HTTP_200_OK)


# # ------------------------------
# # ✅ Assign Staff to Complaint + Send Emails
# # ------------------------------
# class AssignStaffToComplaintView(APIView):
#     def post(self, request):
#         try:
#             complaint_no = request.data.get("complaint_no")
#             staff_name = request.data.get("staff_name")

#             if not complaint_no or not staff_name:
#                 return Response({"success": False, "error": "Missing complaint_no or staff_name"}, status=400)

#             # Fetch complaint
#             complaint = BookServiceComplaint.objects(complaint_no=complaint_no).first()
#             if not complaint:
#                 return Response({"success": False, "error": "Complaint not found"}, status=404)

#             # Fetch staff
#             staff = Staff.objects(name=staff_name).first()
#             if not staff:
#                 return Response({"success": False, "error": "Staff not found"}, status=404)

#             # Update complaint assignment
#             complaint.staff_name = staff_name
#             complaint.status = "pending"
#             complaint.assigned = True
#             complaint.assigned_at = datetime.utcnow()
#             complaint.save()

#             # EMAILS
#             customer_email = complaint.customer_email
#             staff_email = staff.email
#             emails_sent = []
#             sms_sent = []

#             """
#             -----------------------------
#             📩 EMAIL TO STAFF
#             -----------------------------
#             """
#             if staff_email:
#                 subject_staff = f"New Complaint Assigned - {complaint.complaint_no}"
#                 message_staff = (
#                     f"Hi {staff.name},\n\n"
#                     f"You have been assigned a new complaint.\n\n"
#                     f"Complaint No: {complaint.complaint_no}\n"
#                     f"Customer: {complaint.customer_name}\n"
#                     f"Phone: {complaint.phone}\n"
#                     f"Address: {complaint.address}\n"
#                     f"Issue: {complaint.details}\n\n"
#                     f"Please attend to this service as soon as possible.\n\n"
#                     f"Best regards,\nService Admin"
#                 )
#                 try:
#                     send_email_utf8(subject_staff, message_staff, [staff_email])
#                     emails_sent.append(staff_email)
#                 except Exception as e:
#                     print("❌ Staff email failed:", e)

#             """
#             -----------------------------
#             📩 EMAIL TO CUSTOMER
#             -----------------------------
#             """
#             if customer_email:
#                 subject_customer = f"Service Staff Assigned - {complaint.complaint_no}"
#                 message_customer = (
#                     f"Dear {complaint.customer_name},\n\n"
#                     f"A service staff has been assigned to your complaint ({complaint.complaint_no}).\n\n"
#                     f"Staff Details:\n"
#                     f"Name: {staff.name}\n"
#                     f"Phone: {staff.phone}\n"
#                     f"Location: {staff.location}\n"
#                     f"Email: {staff.email}\n\n"
#                     f"Our team will contact you shortly.\n\n"
#                     f"Thank you,\nService Team"
#                 )
#                 try:
#                     send_email_utf8(subject_customer, message_customer, [customer_email])
#                     emails_sent.append(customer_email)
#                 except Exception as e:
#                     print("❌ Customer email failed:", e)

#             """
#             -----------------------------
#             📱 SMS TO STAFF (existing send_sms)
#             -----------------------------
#             """
#             staff_sms = (
#                 f"New Complaint Assigned!\n"
#                 f"Complaint No: {complaint.complaint_no}\n"
#                 f"Customer: {complaint.customer_name}\n"
#                 f"Complaint Details: {complaint.details}\n"
#                 f"Phone: {complaint.phone}\n"
#                 f"Address: {complaint.address}"
#             )

#             try:
#                 send_sms(staff.phone, staff_sms)
#                 sms_sent.append(staff.phone)
#             except Exception as e:
#                 print("❌ Staff SMS failed:", e)

#             """
#             -----------------------------
#             📱 SMS TO CUSTOMER (existing send_sms)
#             -----------------------------
#             """
#             customer_sms = (
#                 f"V-Desk Water Purifier Service:\n"
#                 f"Hi {complaint.customer_name}, your service request ({complaint.complaint_no}) "
#                 f"is assigned to {staff.name}. Contact: {staff.phone}"
#             )

#             try:
#                 send_sms(complaint.phone, customer_sms)
#                 sms_sent.append(complaint.phone)
#             except Exception as e:
#                 print("❌ Customer SMS failed:", e)

#             # Final Response
#             return Response({
#                 "success": True,
#                 "message": f"Complaint {complaint_no} assigned to {staff_name}",
#                 "emails_sent": emails_sent,
#                 "sms_sent": sms_sent
#             }, status=200)

#         except Exception as e:
#             traceback.print_exc()
#             return Response({"success": False, "error": str(e)}, status=500)

# def sanitize(value: str):
#     if not value:
#         return ""
#     allowed = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 -_"
#     clean = "".join(ch for ch in value if ch in allowed)
#     clean = " ".join(clean.split())
#     return clean.upper()


# class AssignStaffToComplaintView(APIView):
#     def post(self, request):
#         try:
#             complaint_no = request.data.get("complaint_no")
#             staff_name = request.data.get("staff_name")

#             if not complaint_no or not staff_name:
#                 return Response({"success": False, "error": "Missing complaint_no or staff_name"}, status=400)

#             # Fetch complaint
#             complaint = BookServiceComplaint.objects(complaint_no=complaint_no).first()
#             if not complaint:
#                 return Response({"success": False, "error": "Complaint not found"}, status=404)

#             # Fetch staff
#             staff = Staff.objects(name=staff_name).first()
#             if not staff:
#                 return Response({"success": False, "error": "Staff not found"}, status=404)

#             # Update complaint assignment
#             complaint.staff_name = staff_name
#             complaint.status = "pending"
#             complaint.assigned = True
#             complaint.assigned_at = datetime.utcnow()
#             complaint.save()

#             # EMAILS
#             customer_email = complaint.customer_email
#             staff_email = staff.email
#             emails_sent = []
#             sms_sent = []


#             # ----------------------------------
#             # 📩 EMAIL TO STAFF (NO CHANGE)
#             # ----------------------------------
#             if staff_email:
#                 subject_staff = f"New Complaint Assigned - {complaint.complaint_no}"
#                 message_staff = (
#                     f"Hi {staff.name},\n\n"
#                     f"You have been assigned a new complaint.\n\n"
#                     f"Complaint No: {complaint.complaint_no}\n"
#                     f"Customer: {complaint.customer_name}\n"
#                     f"Phone: {complaint.phone}\n"
#                     f"Address: {complaint.address}\n"
#                     f"Issue: {complaint.details}\n\n"
#                     f"Please attend to this service as soon as possible.\n\n"
#                     f"Best regards,\nService Admin"
#                 )
#                 try:
#                     send_email_utf8(subject_staff, message_staff, [staff_email])
#                     emails_sent.append(staff_email)
#                 except Exception as e:
#                     print("❌ Staff email failed:", e)


#             # ----------------------------------
#             # 📩 EMAIL TO CUSTOMER (NO CHANGE)
#             # ----------------------------------
#             if customer_email:
#                 subject_customer = f"Service Staff Assigned - {complaint.complaint_no}"
#                 message_customer = (
#                     f"Dear {complaint.customer_name},\n\n"
#                     f"A service staff has been assigned to your complaint ({complaint.complaint_no}).\n\n"
#                     f"Staff Details:\n"
#                     f"Name: {staff.name}\n"
#                     f"Phone: {staff.phone}\n"
#                     f"Location: {staff.location}\n"
#                     f"Email: {staff.email}\n\n"
#                     f"Our team will contact you shortly.\n\n"
#                     f"Thank you,\nService Team"
#                 )
#                 try:
#                     send_email_utf8(subject_customer, message_customer, [customer_email])
#                     emails_sent.append(customer_email)
#                 except Exception as e:
#                     print("❌ Customer email failed:", e)


#             # ----------------------------------
#             # 📱 DLT SMS TO CUSTOMER (BSNL API TEMPLATE ONLY)
#             # ----------------------------------
#             try:
#                 customername = sanitize(complaint.customer_name)
#                 complaintno  = sanitize(complaint.complaint_no)

#                 # DEBUG
#                 print("DEBUG ORIGINAL CUSTOMER:", repr(complaint.customer_name))
#                 print("DEBUG SANITIZED CUSTOMER:", repr(customername))

#                 # NO CUSTOM MESSAGE TEXT — LET BSNL TEMPLATE WORK
#                 sms_resp = send_bsnl_sms(
#                     mobile=complaint.phone,
#                     customername=customername,
#                     complaintno=complaintno
#                 )

#                 sms_sent.append(complaint.phone)
#                 print("📩 CUSTOMER BSNL SMS:", sms_resp)

#             except Exception as e:
#                 print("❌ CUSTOMER BSNL SMS ERROR:", e)


#             # ----------------------------------
#             # 📱 DLT SMS TO STAFF (USING SAME TEMPLATE)
#             # ----------------------------------
#             try:
#                 staffname   = sanitize(staff.name)
#                 complaintno = sanitize(complaint.complaint_no)

#                 # NO CUSTOM MESSAGE TEXT — SAME TEMPLATE
#                 sms_resp2 = send_bsnl_sms(
#                     mobile=staff.phone,
#                     customername=staffname,
#                     complaintno=complaintno
#                 )

#                 sms_sent.append(staff.phone)
#                 print("📩 STAFF BSNL SMS:", sms_resp2)

#             except Exception as e:
#                 print("❌ STAFF BSNL SMS ERROR:", e)


#             # ----------------------------------
#             # ✔ FINAL RESPONSE
#             # ----------------------------------
#             return Response({
#                 "success": True,
#                 "message": f"Complaint {complaint_no} assigned to {staff_name}",
#                 "emails_sent": emails_sent,
#                 "sms_sent": sms_sent
#             }, status=200)

#         except Exception as e:
#             traceback.print_exc()
#             return Response({"success": False, "error": str(e)}, status=500)
