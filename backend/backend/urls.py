from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from user.views import create_customer, customer_list

urlpatterns = [
    path('admin/', admin.site.urls),
    path('customers/', customer_list, name='customers_list'),
    path('customers/create/', create_customer, name='create_customer'),
    path('api/', include('empmanage.urls')),
    path('api/user/', include('user.urls')),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
