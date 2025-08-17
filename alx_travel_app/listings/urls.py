from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ListingViewSet, BookingViewSet
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from .views import InitiatePaymentView, VerifyPaymentView

router = DefaultRouter()
router.register(r"listings", ListingViewSet, basename="listing")
router.register(r"bookings", BookingViewSet, basename="booking")

schema_view = get_schema_view(
    openapi.Info(
        title="Travel API",
        default_version="v1",
        description="API for Listings and Bookings",
    ),
    public=True,
    permission_classes=[permissions.AllowAny],
)

urlpatterns = [
    path("api/", include(router.urls)),
    # Swagger/OpenAPI UI
    path("api/docs/", schema_view.with_ui("swagger",
         cache_timeout=0), name="schema-swagger-ui"),
    path("api/redoc/", schema_view.with_ui("redoc",
         cache_timeout=0), name="schema-redoc"),
    path("payments/initiate/<int:booking_id>/",
         InitiatePaymentView.as_view(), name="initiate-payment"),
    path("payments/verify/<str:tx_ref>/",
         VerifyPaymentView.as_view(), name="verify-payment"),
]
