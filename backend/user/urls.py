from django.urls import path
from . import views
from django.conf import settings
from django.conf.urls.static import static
from .views import ImportComplaintExcel
from .views import preview_complaint_no
from .views import ExportBookServiceComplaintsExcel,delete_invoice_file
from .views import complaint_update_by_complaint_no,upload_invoice_image,upload_warranty_photo
from .views import hardware_employee_list, RemovedHardwareUsersView, get_employee, restore_hardware_employee
from .views import get_customer_by_phone, get_customer_by_id, product_list, create_product, update_product, delete_product

urlpatterns = [
    # ------------------------------
    # ✅ Customer Management
    # ------------------------------
    path('', views.customer_list, name='customer_list'),
    path('customer-by-phone/', get_customer_by_phone, name='get_customer_by_phone'),
    path('customer-by-id/', get_customer_by_id, name='get_customer_by_id'),
    path('create/', views.create_customer, name='create_customer'),

    # ------------------------------
    # ✅ Authentication
    # ------------------------------
    # path('login/', views.login, name='login'),

    # ------------------------------
    # ✅ Staff Management
    # ------------------------------
    # path('staff/add/', views.add_staff, name='add_staff'),
    #path('staff/', views.get_staff, name='get_staff'),
    # path('staff/<str:staff_id>/edit/', views.edit_staff, name='edit_staff'),
    # path('staff/<str:staff_id>/delete/', views.delete_staff, name='delete_staff'),

    # # Deleted Staff Management
    # path('staff/deleted-staffs/', views.deleted_staff_list, name='deleted_staff_list'),
    # path('staff/<str:staff_id>/restore/', views.restore_staff, name='restore_staff'),

    # ------------------------------
    # ✅ Complaints Management
    # ------------------------------
    path("bookservice/export/", ExportBookServiceComplaintsExcel.as_view(), name="export_bookservice"),

    path('complaints/', views.complaint_list, name='complaint_list'),
    path('complaints/<str:pk>/', views.complaint_detail, name='complaint_detail'),
    path("complaints/by-complaint-no/<str:complaint_no>/",complaint_update_by_complaint_no,name="complaint-update-by-complaint-no"),
    path('get-complaints/', views.get_complaints, name='get_complaints'),
    path('update-complaint/<str:complaint_id>/', views.update_complaint, name='update_complaint'),

    # ------------------------------
    # ✅ Dashboard
    # ------------------------------
    # ------------------------------
    path('dashboard-stats/', views.dashboard_stats, name='dashboard_stats'),

    # ------------------------------
    # ✅ Email
    # ------------------------------
    path('send-email/', views.send_email, name='send_email'),

    # ------------------------------
    # ✅ Booking Services
    # ------------------------------
    path('bookservice/', views.BookServiceCreateView.as_view(), name='bookservice_create'),
    path('selectstaff/', views.SelectStaffListView.as_view(), name='select_staff'),
    path('assignstaff/', views.AssignStaffToComplaintView.as_view(), name='assign_staff'),



    path("import-excel/", ImportComplaintExcel.as_view()),
    path('bookservice/preview/', preview_complaint_no),
    path("complaints/<str:complaint_id>/delete-invoice/",delete_invoice_file),
    path("complaints/<str:complaint_id>/upload-invoice/",upload_invoice_image,name="upload_invoice_image"),
    path("complaints/<str:complaint_id>/upload-warranty/",upload_warranty_photo,name="upload_warranty_photo"),
     # Active hardware employees
    path("hardware-employees/", hardware_employee_list),

    # Removed hardware employees
    path("hardware-removed-users/", RemovedHardwareUsersView.as_view()),
     path("restore-hardware-employee/<str:removed_user_id>/",restore_hardware_employee),

    # Get employee details by emp_id
    path("employee/<str:emp_id>/", get_employee, name="get_employee"),

    # # Remove employee
    # path("hardware-delete/<str:emp_id>/", remove_employee, name="remove_employee"),

    # # Restore employee
    # path("hardware-restore/<str:emp_id>/", restore_employee, name="restore_employee"),

    # ------------------------------
    # ✅ Product Management
    # ------------------------------
    path('products/', product_list, name='product_list'),
    path('products/create/', create_product, name='create_product'),
    path('products/<str:product_id>/update/', update_product, name='update_product'),
    path('products/<str:product_id>/delete/', delete_product, name='delete_product'),

]

# ✅ Enable media access during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
