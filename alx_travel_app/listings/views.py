from django.shortcuts import render

# Create your views here.
from rest_framework import viewsets, filters
from .models import Listing, Booking
from .serializers import ListingSerializer, BookingSerializer
import requests
import uuid
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Booking, Payment


class InitiatePaymentView(APIView):
    def post(self, request, booking_id):
        try:
            booking = Booking.objects.get(id=booking_id)
        except Booking.DoesNotExist:
            return Response({"error": "Booking not found"}, status=status.HTTP_404_NOT_FOUND)

        tx_ref = str(uuid.uuid4())
        amount = booking.listing.price_per_night

        payment = Payment.objects.create(
            booking=booking,
            amount=amount,
            chapa_tx_ref=tx_ref,
        )

        payload = {
            "amount": str(amount),
            "currency": "ETB",
            "email": "test@example.com",
            "first_name": booking.user_name,
            "tx_ref": tx_ref,
            "callback_url": "http://localhost:8000/api/payments/verify/",
            "return_url": "http://localhost:8000/success/"
        }

        headers = {"Authorization": f"Bearer {settings.CHAPA_SECRET_KEY}"}
        response = requests.post(
            f"{settings.CHAPA_BASE_URL}/transaction/initialize",
            json=payload,
            headers=headers,
        )

        if response.status_code == 200:
            data = response.json()
            return Response({"checkout_url": data["data"]["checkout_url"]}, status=status.HTTP_200_OK)
        else:
            payment.status = "Failed"
            payment.save()
            return Response({"error": "Payment initiation failed"}, status=status.HTTP_400_BAD_REQUEST)


class VerifyPaymentView(APIView):
    def get(self, request, tx_ref):
        try:
            payment = Payment.objects.get(chapa_tx_ref=tx_ref)
        except Payment.DoesNotExist:
            return Response({"error": "Payment not found"}, status=status.HTTP_404_NOT_FOUND)

        headers = {"Authorization": f"Bearer {settings.CHAPA_SECRET_KEY}"}
        response = requests.get(
            f"{settings.CHAPA_BASE_URL}/transaction/verify/{tx_ref}",
            headers=headers,
        )

        if response.status_code == 200:
            data = response.json()
            status_response = data.get("data", {}).get("status")

            if status_response == "success":
                payment.status = "Completed"
                payment.chapa_transaction_id = data["data"]["transaction_id"]
                payment.save()
                # TODO: Trigger Celery task to send email
                return Response({"message": "Payment verified successfully"}, status=status.HTTP_200_OK)
            else:
                payment.status = "Failed"
                payment.save()
                return Response({"error": "Payment failed"}, status=status.HTTP_400_BAD_REQUEST)

        return Response({"error": "Verification failed"}, status=status.HTTP_400_BAD_REQUEST)


class ListingViewSet(viewsets.ModelViewSet):
    queryset = Listing.objects.all()
    serializer_class = ListingSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["title", "location", "description"]
    ordering_fields = ["price_per_night"]


class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.select_related("listing").all()
    serializer_class = BookingSerializer
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["check_in", "check_out"]
