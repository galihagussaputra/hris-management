import django_filters

from .models import EmployeeMovement


class EmployeeMovementFilter(django_filters.FilterSet):
    class Meta:
        model = EmployeeMovement
        fields = {
            "employee": ["exact"],
            "movement_type": ["exact"],
            "status": ["exact"],
            "effective_date": ["exact", "gte", "lte"],
        }
