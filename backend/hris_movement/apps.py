from django.apps import AppConfig


class HrisMovementConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "hris_movement"
    verbose_name = "HRIS Employee Movement"

    def ready(self):
        try:
            from django.urls import include, path

            from horilla.urls import urlpatterns

            routes = (
                path("api/v1/employee-movement/", include("hris_movement.api_urls")),
                path("", include("hris_movement.urls")),
            )
            for route in routes:
                if route not in urlpatterns:
                    urlpatterns.append(route)
        except Exception:
            pass

        from . import sidebar  # noqa: F401

        super().ready()
