from django.contrib import admin

from .models import Doctor, Availability, Specialization

admin.site.register(Specialization)
admin.site.register(Doctor)
admin.site.register(Availability)
