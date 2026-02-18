from django.urls import path
from . import views
from .views import *
from .views import TeamMembersView
from .views import (teamleader_requests,)
from .views import CreateSickLeave, SickCountThisMonth, CheckSickLeaveToday
from .views import restore_user

urlpatterns = [
    path('signup/', SignupView.as_view(), name='signup'),
    path('login/', LoginView.as_view(), name='login'),
    path('forgot-password/', ForgotPasswordView.as_view(), name="forgot-password"),
    path('reset-password/', ResetPasswordView.as_view(), name="reset-password"),
    path('punchin/', punchin, name='punchin'),
    path('punchout/', punchout, name='punchout'),
    path('permissions/', create_permission, name="create_permission"),
    path('lunch/<str:action>/', lunch_event, name="lunch_event"),       # /lunch/in or /lunch/out
    path('tea/<str:action>/', tea_event, name="tea_event"),             # /tea/in or /tea/out
    path('freshup/<str:action>/', freshup_event, name="freshup_event"),
    path('site/session/event/', views.site_session_event, name='site_session_event'),   # GET all leave requests
    path("leaves/create/", views.create_leave, name="create_leave"),
    path("admin-login/", views.admin_login, name="admin-login"),
    path("admin-profile/", get_admin_profile, name="admin_profile"),
    path("admin-profile/update/", views.update_admin_profile, name="update_admin_profile"),
    path('punchin/dashboard/', views.punchin_dashboard, name='punchin_dashboard'),
    path("restore_user/", restore_user, name="restore_user"),
    path('admin-forgot-password/', AdminForgotPasswordView.as_view(), name='admin-forgot-password'),
    path('admin-verify-otp/', AdminVerifyOTPView.as_view(), name='admin-verify-otp'),
    path('admin-reset-password/', AdminResetPasswordView.as_view(), name='admin-reset-password'),

    path("teamleader-login/", teamleader_login, name="teamleader-login"),

    path("users/", UserListView.as_view(), name="users"),
    path("removed_users/", RemovedUserListView.as_view(), name="removed_users"),
    path("remove_user/", remove_user, name="remove_user"),

    path('permissions/active/<str:emp_id>/', views.get_active_permissions),
    path('permissions/history/<str:emp_id>/', views.get_history_permissions),
    # NEW routes for your React app
    path('leaves/active/<str:emp_id>/', views.active_leaves, name='active_leaves'),
    path('leaves/history/<str:emp_id>/', views.history_leaves, name='history_leaves'),

    path('user/requests/', views.user_requests, name='user_requests'),
    path('admin/update-request-status/', views.update_request_status, name='update_request_status'),
    path('request-history/', request_history, name='request_history'),
    path("teamleader-login/", teamleader_login, name="teamleader-login"),
    path('teamleader/<str:emp_id>/', teamleader_detail, name='teamleader-detail'),
    path('teamleader/<str:emp_id>/profile/', teamleader_detail, name='teamleader-detail'),
    path('teamleaders/<str:emp_id>/team-management/', teamleader_team_management, name='teamleader-team-management'),
    # 🔹 NEW endpoint to fetch employees filtered by TeamLeader's department
    path('teamleader/<str:leader_emp_id>/members/', TeamMembersView.as_view(), name='teamleader-members'),
    # Employee management
    path('employees/', get_employees, name='get_employees'),
    path("old-employees/", get_old_employees, name="get_old_employees"),
    path("remove-employee/<str:emp_id>/", remove_employee, name="remove_employee"),
    path("old-employees/<str:leader_emp_id>/", get_old_employees, name="get_old_employees_by_leader"),

    path("teamleader/<str:leader_emp_id>/requests/", views.teamleader_requests, name="teamleader_requests"),
    path("update-request-status/", views.update_request_status, name="update_request_status"),
    path("teamleader-forgot-password/", TeamLeaderForgotPasswordView.as_view(), name="teamleader-forgot-password"),
    path("teamleader-verify-otp/", TeamLeaderVerifyOTPView.as_view(), name="teamleader-verify-otp"),
    path("teamleader-reset-password/", TeamLeaderResetPasswordView.as_view(), name="teamleader-reset-password"),
    path("tlupdate-request-status/", views.tlupdate_request_status, name="update_request_status"),
    # history
    path("teamleader/<str:leader_emp_id>/history/", views.teamleader_history, name="teamleader_history"),
    path('site/session/<str:session_id>/', views.get_site_session),

    path('punchin/dashboard/', views.punchin_dashboard, name='punchin_dashboard'),
    path('punch_records/', views.punch_records, name='punch-records'),
    path('site-sessions/', views.site_sessions_list, name='site_sessions_list'),  # 👈 new GET endpoint

    path("leaves/check_Emergency_leave/<str:emp_id>/", CheckSickLeaveToday.as_view()),
    path("leaves/Emergency_count/<str:emp_id>/", SickCountThisMonth.as_view()),
    path("leaves/create_Emergency_leave/", CreateSickLeave.as_view()),
]
