from django.contrib import admin
from apps.masters.models import (
    City, Designation, District, DistrictAssociation, EducationType,
    Group, LocalAssociation, School, State, Subject, UnitLeader,
)

admin.site.register([State, District, City, DistrictAssociation, LocalAssociation, EducationType, Designation, Group, Subject, School, UnitLeader])
