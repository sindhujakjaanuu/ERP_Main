from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from .models import PurchaseOrder,  PurchaseOrderHistory
from .serializers import PurchaseOrderSerializer, PurchaseOrderItemSerializer, PurchaseOrderHistorySerializer, PurchaseOrderCommentSerializer
from django.core.exceptions import ObjectDoesNotExist
from django.http import HttpResponse
from reportlab.lib import colors
# from reportlab.lib.pagesizes = letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
import io
import pdfkit
from .models import PurchaseOrder, PurchaseOrderItem
from django.utils import timezone
from django.conf import settings
PDFKIT_CONFIG = settings.PDFKIT_CONFIG


config = pdfkit.configuration(
    wkhtmltopdf=r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"
)

import os

class PurchaseOrderListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        purchase_orders = PurchaseOrder.objects.all().order_by('-PO_date')
        serializer = PurchaseOrderSerializer(purchase_orders, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = PurchaseOrderSerializer(data=request.data)
        if serializer.is_valid():
            purchase_order = serializer.save()
            return Response(PurchaseOrderSerializer(purchase_order).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class PurchaseOrderDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        try:
            purchase_order = PurchaseOrder.objects.get(id=pk)
            serializer = PurchaseOrderSerializer(purchase_order)
            return Response(serializer.data)
        except ObjectDoesNotExist:
            return Response({'error': 'Purchase Order not found'}, status=status.HTTP_404_NOT_FOUND)

    def put(self, request, pk):
        try:
            purchase_order = PurchaseOrder.objects.get(id=pk)
            action = request.data.get('action')
            if action == 'submit_draft':
                purchase_order.status = 'Submitted'
            elif action == 'cancel':
                purchase_order.status = 'Canceled'
            else:
                serializer = PurchaseOrderSerializer(purchase_order, data=request.data, partial=True)
                if serializer.is_valid():
                    serializer.save()
                    return Response(PurchaseOrderSerializer(purchase_order).data, status=status.HTTP_200_OK)
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            purchase_order.save()
            PurchaseOrderHistory.objects.create(purchase_order=purchase_order, action=action, performed_by=request.user.username)
            return Response(PurchaseOrderSerializer(purchase_order).data, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'error': 'Purchase Order not found'}, status=status.HTTP_404_NOT_FOUND)

class PurchaseOrderItemView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            purchase_order = PurchaseOrder.objects.get(id=pk)
            item_data = request.data
            item_data['purchase_order'] = pk
            serializer = PurchaseOrderItemSerializer(data=item_data)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except ObjectDoesNotExist:
            return Response({'error': 'Purchase Order not found'}, status=status.HTTP_404_NOT_FOUND)

class PurchaseOrderHistoryView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        try:
            purchase_order = PurchaseOrder.objects.get(id=pk)
            history = purchase_order.history.all()
            serializer = PurchaseOrderHistorySerializer(history, many=True)
            return Response(serializer.data)
        except ObjectDoesNotExist:
            return Response({'error': 'Purchase Order not found'}, status=status.HTTP_404_NOT_FOUND)

    def post(self, request, pk):
        try:
            purchase_order = PurchaseOrder.objects.get(id=pk)
            history_data = request.data
            history_data['purchase_order'] = pk
            serializer = PurchaseOrderHistorySerializer(data=history_data)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except ObjectDoesNotExist:
            return Response({'error': 'Purchase Order not found'}, status=status.HTTP_404_NOT_FOUND)

class PurchaseOrderCommentView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        try:
            purchase_order = PurchaseOrder.objects.get(id=pk)
            comments = purchase_order.comments.all()
            serializer = PurchaseOrderCommentSerializer(comments, many=True)
            return Response(serializer.data)
        except ObjectDoesNotExist:
            return Response({'error': 'Purchase Order not found'}, status=status.HTTP_404_NOT_FOUND)

    def post(self, request, pk):
        try:
            purchase_order = PurchaseOrder.objects.get(id=pk)
            comment_data = request.data
            comment_data['purchase_order'] = pk
            serializer = PurchaseOrderCommentSerializer(data=comment_data)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except ObjectDoesNotExist:
            return Response({'error': 'Purchase Order not found'}, status=status.HTTP_404_NOT_FOUND)

# class PurchaseOrderPDFView(APIView):
#     permission_classes = [permissions.IsAuthenticated]

#     def get(self, request, pk):
#         try:
#             purchase_order = PurchaseOrder.objects.get(id=pk)
#             buffer = io.BytesIO()
#             doc = SimpleDocTemplate(buffer, pagesize=letter)
#             elements = []

#             data = [
#                 ['PO ID', purchase_order.PO_ID],
#                 ['PO Date', purchase_order.PO_date],
#                 ['Supplier', purchase_order.supplier_name],
#                 ['Total', purchase_order.total_order_value],
#             ]
#             table = Table(data)
#             table.setStyle(TableStyle([
#                 ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
#                 ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
#                 ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
#                 ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
#                 ('FONTSIZE', (0, 0), (-1, 0), 14),
#                 ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
#                 ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
#                 ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
#                 ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
#                 ('FONTSIZE', (0, 1), (-1, -1), 12),
#             ]))
#             elements.append(table)

#             doc.build(elements)
#             buffer.seek(0)
#             response = HttpResponse(buffer, content_type='application/pdf')
#             response['Content-Disposition'] = f'attachment; filename="purchase_order_{purchase_order.PO_ID}.pdf"'
#             return response
#         except ObjectDoesNotExist:
#             return Response({'error': 'Purchase Order not found'}, status=status.HTTP_404_NOT_FOUND)
#         except Exception as e:
#             return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string


class PurchaseOrderEmailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            purchase_order = PurchaseOrder.objects.get(id=pk)
            recipient_email = request.data.get('email')

            if not recipient_email:
                return Response({'error': 'Email is required'}, status=status.HTTP_400_BAD_REQUEST)

            subject = f'Purchase Order {purchase_order.PO_ID}'
            context = {
                'purchase_order': purchase_order,
                 'comments': purchase_order.comments.all(),  # adjust as per your model
                 'history': purchase_order.history.all(),    # adjust as per your model
        }
                

            # Render both plain text and HTML versions
            text_content = render_to_string('purchase/purchase_order_email_template.txt', context)
            html_content = render_to_string('purchase/purchase_order_email_template.html', context)

            # Create the email
            email = EmailMultiAlternatives(
                subject=subject,
                body=text_content,
                from_email="you@example.com",
                to=[recipient_email]
            )
            email.attach_alternative(html_content, "text/html")  # Attach HTML version
            email.send()

            return Response({'message': 'Email sent successfully'}, status=status.HTTP_200_OK)

        except PurchaseOrder.DoesNotExist:
            return Response({'error': 'Purchase Order not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from .models import StockReceipt, StockReceiptItem, SerialNumber, BatchNumber, BatchSerialNumber, StockReceiptRemark, StockReceiptAttachment
from .serializers import StockReceiptSerializer, StockReceiptItemSerializer, SerialNumberSerializer, BatchNumberSerializer, StockReceiptAttachmentSerializer, StockReceiptRemarkSerializer
from django.core.exceptions import ObjectDoesNotExist
from django.http import HttpResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
import io

class StockReceiptListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        stock_receipts = StockReceipt.objects.all().order_by('-received_date')
        serializer = StockReceiptSerializer(stock_receipts, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = StockReceiptSerializer(data=request.data)
        if serializer.is_valid():
            stock_receipt = serializer.save()
            return Response(StockReceiptSerializer(stock_receipt).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class StockReceiptDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        try:
            stock_receipt = StockReceipt.objects.get(id=pk)
            serializer = StockReceiptSerializer(stock_receipt)
            return Response(serializer.data)
        except ObjectDoesNotExist:
            return Response({'error': 'Stock Receipt not found'}, status=status.HTTP_404_NOT_FOUND)

    def put(self, request, pk):
        try:
            stock_receipt = StockReceipt.objects.get(id=pk)
            action = request.data.get('action')
            if action == 'cancel':
                stock_receipt.status = 'Cancelled'
            else:
                serializer = StockReceiptSerializer(stock_receipt, data=request.data, partial=True)
                if serializer.is_valid():
                    serializer.save()
                    return Response(StockReceiptSerializer(stock_receipt).data, status=status.HTTP_200_OK)
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            stock_receipt.save()
            return Response(StockReceiptSerializer(stock_receipt).data, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'error': 'Stock Receipt not found'}, status=status.HTTP_404_NOT_FOUND)

class StockReceiptItemView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            stock_receipt = StockReceipt.objects.get(id=pk)
            item_data = request.data
            item_data['stock_receipt'] = pk
            serializer = StockReceiptItemSerializer(data=item_data)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except ObjectDoesNotExist:
            return Response({'error': 'Stock Receipt not found'}, status=status.HTTP_404_NOT_FOUND)

class SerialNumberListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk, item_pk):
        try:
            stock_receipt_item = StockReceiptItem.objects.get(id=item_pk, stock_receipt_id=pk)
            serial_numbers = stock_receipt_item.serial_numbers.all()
            serializer = SerialNumberSerializer(serial_numbers, many=True)
            return Response(serializer.data)
        except ObjectDoesNotExist:
            return Response({'error': 'Stock Receipt Item or Serial Numbers not found'}, status=status.HTTP_404_NOT_FOUND)

    def post(self, request, pk, item_pk):
        try:
            stock_receipt_item = StockReceiptItem.objects.get(id=item_pk, stock_receipt_id=pk)
            serializer = SerialNumberSerializer(data=request.data, many=True, context={'stock_receipt_item': stock_receipt_item})
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except ObjectDoesNotExist:
            return Response({'error': 'Stock Receipt Item not found'}, status=status.HTTP_404_NOT_FOUND)

class BatchNumberListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk, item_pk):
        try:
            stock_receipt_item = StockReceiptItem.objects.get(id=item_pk, stock_receipt_id=pk)
            batch_numbers = stock_receipt_item.batch_numbers.all()
            serializer = BatchNumberSerializer(batch_numbers, many=True)
            return Response(serializer.data)
        except ObjectDoesNotExist:
            return Response({'error': 'Stock Receipt Item or Batch Numbers not found'}, status=status.HTTP_404_NOT_FOUND)

    def post(self, request, pk, item_pk):
        try:
            stock_receipt_item = StockReceiptItem.objects.get(id=item_pk, stock_receipt_id=pk)
            serializer = BatchNumberSerializer(data=request.data, many=True, context={'stock_receipt_item': stock_receipt_item})
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except ObjectDoesNotExist:
            return Response({'error': 'Stock Receipt Item not found'}, status=status.HTTP_404_NOT_FOUND)

class StockReceiptPDFView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        try:
            stock_receipt = StockReceipt.objects.get(id=pk)
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=letter)
            elements = []

            header_data = [
                ['GRN ID', stock_receipt.GRN_ID],
                ['Received Date', stock_receipt.received_date],
                ['Supplier', stock_receipt.supplier.name if stock_receipt.supplier else 'N/A'],
                ['Total Items', len(stock_receipt.items.all())],
            ]
            header_table = Table(header_data)
            header_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 14),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 12),
            ]))
            elements.append(header_table)

            items_data = [['Product', 'UOM', 'Qty Ordered', 'Qty Received', 'Accepted Qty', 'Unit Price', 'Tax (%)', 'Discount (%)', 'Total', 'Serials', 'Batches']]
            for item in stock_receipt.items.all():
                serials = ', '.join(sn.serial_no for sn in item.serial_numbers.all()) if item.serial_numbers.exists() else 'N/A'
                batches = ', '.join(bn.batch_no for bn in item.batch_numbers.all()) if item.batch_numbers.exists() else 'N/A'
                items_data.append([
                    item.product.name if item.product else 'N/A',
                    item.uom,
                    item.qty_ordered or 0,
                    item.qty_received,
                    item.accepted_qty,
                    f"{item.unit_price:.2f}",
                    f"{item.tax:.2f}",
                    f"{item.discount:.2f}",
                    f"{item.total:.2f}",
                    serials,
                    batches
                ])
            items_table = Table(items_data)
            items_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 10),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ]))
            elements.append(items_table)

            doc.build(elements)
            buffer.seek(0)
            response = HttpResponse(buffer, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="stock_receipt_{stock_receipt.GRN_ID}.pdf"'
            return response
        except ObjectDoesNotExist:
            return Response({'error': 'Stock Receipt not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class StockReceiptEmailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            stock_receipt = StockReceipt.objects.get(id=pk)
            email = request.data.get('email')
            if not email:
                return Response({'error': 'Email is required'}, status=status.HTTP_400_BAD_REQUEST)

            subject = f'Stock Receipt {stock_receipt.GRN_ID}'
            html_message = render_to_string('purchase/stock_receipt_email_template.html', {'stock_receipt': stock_receipt})
            msg = EmailMessage(subject, html_message, to=[email])
            msg.content_subtype = 'html'
            msg.send()
            return Response({'message': 'Email sent successfully'}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'error': 'Stock Receipt not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
  # stock/utils.py

from django.template.loader import render_to_string
from django.core.mail import EmailMessage
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

def send_stock_receipt_email(stock_receipt, to_email):
    subject = f"Stock Receipt - {stock_receipt.GRN_ID}"
    
    html_message = render_to_string('emails/stock_receipt_email_template.html', {
        'stock_receipt': stock_receipt,
    })

    email = EmailMessage(
        subject=subject,
        body=html_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[to_email],
    )
    email.content_subtype = 'html'

    try:
        email.send()
    except Exception as e:
        logger.error(f"Failed to send stock receipt email for {stock_receipt.GRN_ID}: {e}")

      

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from .models import StockReturn, StockReturnItem, SerialNumberReturn, StockReturnRemark, StockReturnAttachment
from .serializers import StockReturnSerializer, StockReturnItemSerializer, SerialNumberReturnSerializer, StockReturnAttachmentSerializer, StockReturnRemarkSerializer
from .models import StockReceiptItem, SerialNumber
from django.core.exceptions import ObjectDoesNotExist
from django.http import HttpResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
import io

class StockReturnListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        stock_returns = StockReturn.objects.all().order_by('-return_date')
        serializer = StockReturnSerializer(stock_returns, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = StockReturnSerializer(data=request.data)
        if serializer.is_valid():
            stock_return = serializer.save()
            return Response(StockReturnSerializer(stock_return).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class StockReturnDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        try:
            stock_return = StockReturn.objects.get(id=pk)
            serializer = StockReturnSerializer(stock_return)
            return Response(serializer.data)
        except ObjectDoesNotExist:
            return Response({'error': 'Stock Return not found'}, status=status.HTTP_404_NOT_FOUND)

    def put(self, request, pk):
        try:
            stock_return = StockReturn.objects.get(id=pk)
            action = request.data.get('action')
            if action == 'cancel':
                stock_return.status = 'Cancelled'
            else:
                serializer = StockReturnSerializer(stock_return, data=request.data, partial=True)
                if serializer.is_valid():
                    serializer.save()
                    return Response(StockReturnSerializer(stock_return).data, status=status.HTTP_200_OK)
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            stock_return.save()
            return Response(StockReturnSerializer(stock_return).data, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'error': 'Stock Return not found'}, status=status.HTTP_404_NOT_FOUND)

class StockReturnItemView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            stock_return = StockReturn.objects.get(id=pk)
            item_data = request.data
            item_data['stock_return'] = pk
            serializer = StockReturnItemSerializer(data=item_data)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except ObjectDoesNotExist:
            return Response({'error': 'Stock Return not found'}, status=status.HTTP_404_NOT_FOUND)

class SerialNumberReturnListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk, item_pk):
        try:
            stock_return_item = StockReturnItem.objects.get(id=item_pk, stock_return_id=pk)
            if stock_return_item.stock_receipt_item and stock_return_item.stock_receipt_item.stock_dim == 'Serial':
                available_serials = SerialNumber.objects.filter(stock_receipt_item=stock_return_item.stock_receipt_item).exclude(
                    id__in=SerialNumberReturn.objects.filter(stock_return_item=stock_return_item).values('serial_no')
                )
                serializer = SerialNumberReturnSerializer(available_serials, many=True, context={'stock_return_item': stock_return_item})
                return Response(serializer.data)
            return Response({'error': 'No serial numbers available or item not serial-tracked'}, status=status.HTTP_404_NOT_FOUND)
        except ObjectDoesNotExist:
            return Response({'error': 'Stock Return Item or Serial Numbers not found'}, status=status.HTTP_404_NOT_FOUND)

    def post(self, request, pk, item_pk):
        try:
            stock_return_item = StockReturnItem.objects.get(id=item_pk, stock_return_id=pk)
            serializer = SerialNumberReturnSerializer(data=request.data, many=True, context={'stock_return_item': stock_return_item})
            if serializer.is_valid():
                for serial_data in serializer.validated_data:
                    if stock_return_item.qty_returned > stock_return_item.serial_numbers.count() and SerialNumber.objects.filter(
                        stock_receipt_item=stock_return_item.stock_receipt_item, serial_no=serial_data['serial_no']
                    ).exists():
                        SerialNumberReturn.objects.create(stock_return_item=stock_return_item, **serial_data)
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except ObjectDoesNotExist:
            return Response({'error': 'Stock Return Item not found'}, status=status.HTTP_404_NOT_FOUND)

"""class StockReturnPDFView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        try:
            stock_return = StockReturn.objects.get(id=pk)
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=letter)
            elements = []

            header_data = [
                ['SRN ID', stock_return.SRN_ID],
                ['Return Date', stock_return.return_date],
                ['Supplier', stock_return.supplier.name if stock_return.supplier else 'N/A'],
                ['Total Items', len(stock_return.items.all())],
            ]
            header_table = Table(header_data)
            header_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 14),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 12),
            ]))
            elements.append(header_table)

            items_data = [['Product', 'UOM', 'Qty Ordered', 'Qty Rejected', 'Qty Returned', 'Unit Price', 'Tax (%)', 'Discount (%)', 'Total', 'Serials']]
            for item in stock_return.items.all():
                serials = ', '.join(sn.serial_no for sn in item.serial_numbers.all()) if item.serial_numbers.exists() else 'N/A'
                items_data.append([
                    item.product.name if item.product else 'N/A',
                    item.uom,
                    item.qty_ordered or 0,
                    item.qty_rejected or 0,
                    item.qty_returned,
                    f"{item.unit_price:.2f}",
                    f"{item.tax:.2f}",
                    f"{item.discount:.2f}",
                    f"{item.total:.2f}",
                    serials
                ])
            items_table = Table(items_data)
            items_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 10),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ]))
            elements.append(items_table)

            calc_data = [
                ['Original Purchased Total', f"₹{stock_return.original_purchased_total:.2f}"],
                ['Global Discount (%)', f"{stock_return.global_discount:.2f}%"],
                ['Return Subtotal', f"₹{stock_return.return_subtotal:.2f}"],
                ['Global Discount Amount', f"₹{stock_return.global_discount_amount:.2f}"],
                ['Rounding Adjustment', f"₹{stock_return.rounding_adjustment:.2f}"],
                ['Amount to Recover', f"₹{stock_return.amount_to_recover:.2f}"],
            ]
            calc_table = Table(calc_data)
            calc_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 10),
            ]))
            elements.append(calc_table)

            doc.build(elements)
            buffer.seek(0)
            response = HttpResponse(buffer, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="stock_return_{stock_return.SRN_ID}.pdf"'
            return response
        except ObjectDoesNotExist:
            return Response({'error': 'Stock Return not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)"""

class StockReturnEmailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            stock_return = StockReturn.objects.get(id=pk)
            email = request.data.get('email')
            if not email:
                return Response({'error': 'Email is required'}, status=status.HTTP_400_BAD_REQUEST)

            subject = f'Stock Return {stock_return.SRN_ID}'
            html_message = render_to_string('purchase/stock_return_email_template.html', {'stock_return': stock_return})
            msg = EmailMessage(subject, html_message, to=[email])
            msg.content_subtype = 'html'
            msg.send()
            return Response({'message': 'Email sent successfully'}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'error': 'Stock Return not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        

from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.http import HttpResponse
import pdfkit
from .models import (
    PurchaseOrder,
    PurchaseOrderItem,
    PurchaseOrderComment,
    PurchaseOrderHistory
)

PDFKIT_CONFIG = pdfkit.configuration(
    wkhtmltopdf=r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"
)

def generate_purchase_order_pdf(request, po_id):

    purchase_order = get_object_or_404(
        PurchaseOrder.objects.select_related('supplier'),
        id=po_id
    )
    # Fetch related objects
    items = PurchaseOrderItem.objects.filter(purchase_order=purchase_order).select_related('product')
    comments = PurchaseOrderComment.objects.filter(purchase_order=purchase_order).order_by('-timestamp')
    history = PurchaseOrderHistory.objects.filter(purchase_order=purchase_order).order_by('-timestamp')
    supplier = purchase_order.supplier
    for item in items:
       item.total = item.qty_ordered * item.unit_price
       total_amount = sum(item.qty_ordered * item.unit_price for item in items)
       total_tax = sum((item.qty_ordered * item.unit_price) * item.tax / 100 for item in items)
       shipping_charges = getattr(purchase_order, 'shipping_charges', 0) or 0
       rounding_adjustment = getattr(purchase_order, 'rounding_adjustment', 0) or 0

# If there’s a discount field, use it. Otherwise, 0
       global_discount_amount = getattr(purchase_order, 'discount_amount', 0) or 0

       grand_total = total_amount - global_discount_amount + total_tax + shipping_charges + rounding_adjustment

    # Pass to template
    context = {
        'purchase_order': purchase_order,
        'supplier': supplier,
        'items': items,
        'comments': comments,
        'history': history,
        'total_amount': total_amount,
        'total_tax': total_tax,
        'global_discount_amount': global_discount_amount,
        'shipping_charges': shipping_charges,
        'rounding_adjustment': rounding_adjustment,
        'grand_total': total_amount + total_tax,
    }

    html = render_to_string('purchase/purchase_order_pdf.html', context)

    pdf = pdfkit.from_string(html, False, configuration=PDFKIT_CONFIG)

    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="PO_{purchase_order.PO_ID}.pdf"'
    return response
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.http import HttpResponse
import pdfkit
from .models import StockReceipt

PDFKIT_CONFIG = pdfkit.configuration(
    wkhtmltopdf=r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"
)

def generate_stock_receipt_pdf(request, receipt_id):
    receipt = get_object_or_404(StockReceipt, id=receipt_id)

    # ✔ Correct related_name for items
    items = receipt.items.select_related('product').all()

    # ❌ WRONG: receipt.stockreceiptremark_set
    # ✔ CORRECT related_name for remarks
    comments = receipt.remarks.all()

    # ❌ WRONG: receipt.stockreceipthistory_set
    # ✔ You DO NOT have history model → remove this line
    history = []   # or comment out completely

    # ✔ Use items queryset for total
    total_value = sum(item.total for item in items)

    context = {
        'receipt': receipt,
        'items': items,
        'comments': comments,
        'history': history,
        'total_value': total_value,
    }

    html = render_to_string('purchase/stock_receipt_pdf.html', context)
    pdf = pdfkit.from_string(html, False, configuration=PDFKIT_CONFIG)

    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = (
        f'inline; filename="stock_receipt_{receipt.GRN_ID}.pdf"'
    )
    return response

# views.py
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.http import HttpResponse
import pdfkit
from .models import StockReturn

# Configure wkhtmltopdf path
PDFKIT_CONFIG = pdfkit.configuration(
    wkhtmltopdf=r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"
)

def generate_stock_return_pdf(request, return_id):
    # 1️⃣ Fetch the StockReturn instance
    stock_return = get_object_or_404(StockReturn, id=return_id)

    items = stock_return.items.select_related('product').prefetch_related('serial_numbers').all()

    # 2️⃣ Ensure all line item totals are correct
    for item in stock_return.items.all():
        # calculate total per item
        item.total = item.qty_returned * item.unit_price * (1 - item.discount / 100) * (1 + item.tax / 100)
        item.save(update_fields=['total'])

    # 3️⃣ Calculate return summary totals
    stock_return.calculate_totals()

    # 4️⃣ Fetch all line items
    items = stock_return.items.all()

    # 5️⃣ Prepare template context
    context = {
        "stock_return": stock_return,
        "items": items,
        "total_items": items.count(),
        "total_amount": stock_return.amount_to_recover,
    }

    # 6️⃣ Render HTML template
    html = render_to_string("purchase/stock_return_pdf.html", context)

    # 7️⃣ PDF options
    options = {
        "page-size": "A4",
        "encoding": "UTF-8",
        "enable-local-file-access": None,
        "margin-top": "5mm",
        "margin-bottom": "5mm",
        "margin-left": "5mm",
        "margin-right": "5mm",
    }

    # 8️⃣ Generate PDF
    pdf = pdfkit.from_string(html, False, configuration=PDFKIT_CONFIG, options=options)

    # 9️⃣ Return PDF as HTTP response
    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="Stock_Return_{stock_return.SRN_ID}.pdf"'
    return response
