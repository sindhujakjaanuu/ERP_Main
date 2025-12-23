from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from .models import CreditNote, CreditNoteItem, CreditNoteAttachment, CreditNoteRemark, CreditNotePaymentRefund, DebitNote, DebitNoteItem, DebitNoteAttachment, DebitNoteRemark, DebitNotePaymentRecover
from .serializers import CreditNoteSerializer, CreditNoteItemSerializer, CreditNoteAttachmentSerializer, CreditNoteRemarkSerializer, CreditNotePaymentRefundSerializer, DebitNoteSerializer, DebitNoteItemSerializer, DebitNoteAttachmentSerializer, DebitNoteRemarkSerializer, DebitNotePaymentRecoverSerializer
from django.core.exceptions import ObjectDoesNotExist
from django.http import HttpResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
import io
from django.utils import timezone

class CreditNoteListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        credit_notes = CreditNote.objects.all().order_by('-credit_note_date')
        serializer = CreditNoteSerializer(credit_notes, many=True)
        return Response(serializer.data)

    def post(self, request):
        # Ensure created_by is a valid Candidate from sales department
        request_data = request.data.copy()
        if 'created_by' in request_data and not request_data['created_by']:
            request_data['created_by'] = request.user.profile.candidate.id if hasattr(request.user.profile, 'candidate') else None
        serializer = CreditNoteSerializer(data=request_data)
        if serializer.is_valid():
            credit_note = serializer.save()
            return Response(CreditNoteSerializer(credit_note).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class CreditNoteDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        try:
            credit_note = CreditNote.objects.get(id=pk)
            serializer = CreditNoteSerializer(credit_note)
            return Response(serializer.data)
        except ObjectDoesNotExist:
            return Response({'error': 'Credit Note not found'}, status=status.HTTP_404_NOT_FOUND)

    def put(self, request, pk):
        try:
            credit_note = CreditNote.objects.get(id=pk)
            action = request.data.get('action')
            if action == 'delete_credit_note':
                credit_note.delete()
            elif action == 'cancel':
                credit_note.invoice_status = 'Cancelled'
            elif action == 'save_draft':
                credit_note.invoice_status = 'Draft'
            elif action == 'mark_as_paid':
                credit_note.payment_status = 'Paid'
            else:
                serializer = CreditNoteSerializer(credit_note, data=request.data, partial=True)
                if serializer.is_valid():
                    serializer.save()
                    return Response(CreditNoteSerializer(credit_note).data, status=status.HTTP_200_OK)
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            credit_note.save()
            if credit_note.payment_refund:
                credit_note.payment_refund.save()
            return Response(CreditNoteSerializer(credit_note).data, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'error': 'Credit Note not found'}, status=status.HTTP_404_NOT_FOUND)

class CreditNoteItemView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        credit_note = get_object_or_404(CreditNote, pk=pk)

        data = request.data.copy()
        data['credit_note'] = credit_note.id

        serializer = CreditNoteItemSerializer(data=data)
        if serializer.is_valid():
            item = serializer.save()
            return Response(
                CreditNoteItemSerializer(item).data,
                status=status.HTTP_201_CREATED
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from rest_framework.views import APIView
from rest_framework import permissions
from django.http import HttpResponse
import io
from finance.models import CreditNote
class CreditNotePDFView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        

        try:
            credit_note = get_object_or_404(CreditNote, pk=pk)
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=18)
            styles = getSampleStyleSheet()

            # Styles
            title_style = ParagraphStyle(
                'TitleStyle',
                parent=styles['Heading1'],
                fontName='Helvetica-Bold',
                fontSize=16,
                spaceAfter=12
            )

            normal_style = ParagraphStyle(
                'NormalStyle',
                parent=styles['Normal'],
                fontSize=12,
                spaceAfter=6
            )

            elements = []

            # -------------------------------
            # Title
            # -------------------------------
            elements.append(Paragraph("Credit Note", title_style))
            elements.append(Spacer(1, 12))

            # -------------------------------
            # Credit Note & Customer Info Table
            # -------------------------------
            customer_name = f"{credit_note.customer.first_name} {credit_note.customer.last_name}" if credit_note.customer else 'N/A'
            customer_email = credit_note.customer.email if credit_note.customer else 'N/A'
            customer_phone = credit_note.customer.phone_number if credit_note.customer else 'N/A'

            info_data = [
                 ['Credit Note ID:', credit_note.CREDIT_NOTE_ID],
                ['Date:', credit_note.credit_note_date],
                ['Status:', credit_note.invoice_status],
                ['Invoice Ref:', credit_note.invoice_reference.INVOICE_ID if credit_note.invoice_reference else '-'],
                ['Branch:', credit_note.branch.name if credit_note.branch else '-'],
                ['Currency:', credit_note.currency],
                ['Customer Name:', customer_name],
                ['Email:', customer_email],
                ['Phone:', customer_phone],
                ['Billing Address:', credit_note.billing_address or '-'],
                ['Invoice Date:', credit_note.invoice_date or '-'],
                ['Due Date:', credit_note.due_date or '-'],
                ['Payment Terms:', credit_note.payment_terms],
                 ['Payment Status:', credit_note.payment_status],  # ADD THIS LINE
                ['Invoice Total:', f"{credit_note.invoice_total:.2f}"],
            ]

            info_table = Table(info_data, colWidths=[120, 300])
            info_table.setStyle(TableStyle([
                ('ALIGN', (0,0), (0,-1), 'LEFT'),
                ('FONTNAME', (0,0), (-1,-1), 'Helvetica'),
                ('FONTSIZE', (0,0), (-1,-1), 12),
                ('BOTTOMPADDING', (0,0), (-1,-1), 6),
            ]))
            elements.append(info_table)
            elements.append(Spacer(1, 12))

            # -------------------------------
            # Returned Items Table
            # -------------------------------
            items = CreditNoteItem.objects.filter(credit_note=credit_note)
            items_data = [['Product', 'Qty', 'UOM', 'Return Reason', 'Unit Price', 'Tax %', 'Discount %', 'Total']]

            for item in items:

                items_data.append([
                    item.product.name if item.product else 'N/A',
                    item.returned_qty,
                    item.uom,
                    item.return_reason,
                    f"{item.unit_price:.2f}",
                    f"{item.tax:.2f}",
                    f"{item.discount:.2f}",
                    f"{item.total:.2f}"
                ])

            table = Table(items_data, colWidths=[120, 40, 50, 120, 60, 50, 60, 60])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.lightgrey),
                ('TEXTCOLOR', (0,0), (-1,0), colors.black),
                ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
                ('ALIGN', (1,1), (2,-1), 'CENTER'),  # Qty & UOM center
                ('ALIGN', (4,1), (-1,-1), 'RIGHT'),  # Price, Tax, Discount, Total right
                ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ]))
            elements.append(table)
            elements.append(Spacer(1, 12))

            # -------------------------------
            # Total Credit Amount
            # -------------------------------
            total_amount = sum(item.total for item in credit_note.items.all())
            elements.append(Paragraph(f"Total Credit Amount: {total_amount:.2f}", title_style))
            payment_refund = getattr(credit_note, 'payment_refund', None)
            if payment_refund:
                refund_data = [
                    ['Amount Paid by Customer:', f"{payment_refund.amount_paid_by_customer:.2f}"],
                    ['Balance Due by Customer:', f"{payment_refund.balance_due_by_customer:.2f}"],
                    ['Invoice Return Amount:', f"{payment_refund.invoice_return_amount:.2f}"],
                    ['Balance to Refund:', f"{payment_refund.balance_to_refund:.2f}"],
                    ['Refund Mode:', payment_refund.refund_mode],
                    ['Refund Paid:', f"{payment_refund.refund_paid:.2f}"],
                    ['Refund Date:', payment_refund.refund_date or '-'],
                    ['Adjusted Invoice Reference:', payment_refund.adjusted_invoice_reference or '-'],
                ]
                elements.append(Spacer(1, 12))
                elements.append(Paragraph("Payment / Refund Info", title_style))
                refund_table = Table(refund_data, colWidths=[180, 300])
                refund_table.setStyle(TableStyle([
                    ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                    ('FONTNAME', (0,0), (-1,-1), 'Helvetica'),
                    ('FONTSIZE', (0,0), (-1,-1), 10),
                    ('BOTTOMPADDING', (0,0), (-1,-1), 4),
                ]))
                elements.append(refund_table)

            # -------------------------------
            # Build PDF
            # -------------------------------
            doc.build(elements)
            buffer.seek(0)
            response = HttpResponse(buffer, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="credit_note_{credit_note.CREDIT_NOTE_ID}.pdf"'
            return response

        except CreditNote.DoesNotExist:
            return Response({'error': 'Credit Note not found'}, status=404)
class CreditNoteEmailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            credit_note = CreditNote.objects.get(id=pk)
            email = request.data.get('email')
            if not email:
                return Response({'error': 'Email is required'}, status=status.HTTP_400_BAD_REQUEST)
            subject = f'Credit Note {credit_note.CREDIT_NOTE_ID}'
            html_message = render_to_string('credit_note_email_template.html', {'credit_note': credit_note})
            msg = EmailMessage(subject, html_message, to=[email])
            msg.content_subtype = 'html'
            msg.send()
            return Response({'message': 'Email sent successfully'}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'error': 'Credit Note not found'}, status=status.HTTP_404_NOT_FOUND)

class DebitNoteListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        debit_notes = DebitNote.objects.all().order_by('-debit_note_date')
        serializer = DebitNoteSerializer(debit_notes, many=True)
        return Response(serializer.data)

    def post(self, request):
        request_data = request.data.copy()
        if 'created_by' in request_data and not request_data['created_by']:
            request_data['created_by'] = request.user.profile.candidate.id if hasattr(request.user.profile, 'candidate') else None
        serializer = DebitNoteSerializer(data=request_data)
        if serializer.is_valid():
            debit_note = serializer.save()
            return Response(DebitNoteSerializer(debit_note).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class DebitNoteDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        try:
            debit_note = DebitNote.objects.get(id=pk)
            serializer = DebitNoteSerializer(debit_note)
            return Response(serializer.data)
        except ObjectDoesNotExist:
            return Response({'error': 'Debit Note not found'}, status=status.HTTP_404_NOT_FOUND)

    def put(self, request, pk):
        try:
            debit_note = DebitNote.objects.get(id=pk)
            action = request.data.get('action')
            if action == 'delete_debit_note':
                debit_note.delete()
            elif action == 'cancel':
                debit_note.payment_status = 'Cancelled'
            elif action == 'save_draft':
                debit_note.payment_status = 'Draft'
            elif action == 'mark_as_settled':
                debit_note.payment_status = 'Paid'
            else:
                serializer = DebitNoteSerializer(debit_note, data=request.data, partial=True)
                if serializer.is_valid():
                    serializer.save()
                    return Response(DebitNoteSerializer(debit_note).data, status=status.HTTP_200_OK)
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            debit_note.save()
            if debit_note.payment_recover:
                debit_note.payment_recover.save()
            return Response(DebitNoteSerializer(debit_note).data, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'error': 'Debit Note not found'}, status=status.HTTP_404_NOT_FOUND)

class DebitNoteItemView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            debit_note = DebitNote.objects.get(id=pk)
            item_data = request.data
            item_data['debit_note'] = pk
            serializer = DebitNoteItemSerializer(data=item_data)
            if serializer.is_valid():
                item = serializer.save()
                debit_note.items.add(item)
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except ObjectDoesNotExist:
            return Response({'error': 'Debit Note not found'}, status=status.HTTP_404_NOT_FOUND)

import io
from django.http import HttpResponse
from rest_framework.views import APIView
from rest_framework import permissions, status
from rest_framework.response import Response

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors

from .models import DebitNote

class DebitNotePDFView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        try:
            debit_note = DebitNote.objects.get(id=pk)
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(
                buffer,
                pagesize=letter,
                rightMargin=30,
                leftMargin=30,
                topMargin=30,
                bottomMargin=30
            )

            styles = getSampleStyleSheet()
            title_style = styles['Heading2']
            normal = styles['Normal']
            bold = styles['Heading4']

            elements = []

            # HEADER
            elements.append(Paragraph("<b>DEBIT NOTE</b>", title_style))
            elements.append(Spacer(1, 12))

            # BASIC INFO
            elements.append(Paragraph(f"<b>Debit Note ID:</b> {debit_note.DEBIT_NOTE_ID}", normal))
            elements.append(Paragraph(f"<b>Date:</b> {debit_note.debit_note_date}", normal))
            elements.append(Spacer(1, 10))

            # SUPPLIER DETAILS
            supplier = debit_note.supplier
            elements.append(Paragraph(f"<b>Name:</b> {supplier.name if supplier else '-'}", normal))
            
            elements.append(Paragraph(f"<b>Email:</b> {supplier.email if supplier else '-'}", normal))
            elements.append(Paragraph(f"<b>Address:</b> {supplier.address if supplier else '-'}", normal))
            elements.append(Spacer(1, 12))

            # BRANCH DETAILS
            branch = debit_note.branch
            elements.append(Paragraph("<b>Branch:</b>", bold))
            elements.append(Paragraph(f"{branch.name if branch else '-'}", normal))
            elements.append(Spacer(1, 12))

            # LINE ITEMS
            try:
                line_items = debit_note.items.all()
            except AttributeError:
                line_items = debit_note.debitnoteitem_set.all()

            data = [["#", "Product", "Returned Qty", "UOM", "Unit Price", "Tax", "Discount", "Total"]]
            for i, item in enumerate(line_items.all(), start=1):
                data.append([
                    i,
                    item.product.name,
                    item.returned_qty,
                    item.uom,
                    str(item.unit_price),
                    str(item.tax or 0),
                    str(item.discount or 0),
                    str(item.total),
                ])

            table = Table(data, colWidths=[30, 130, 70, 50, 60, 50, 50, 60])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ]))

            elements.append(Paragraph("<b>Returned Items:</b>", bold))
            elements.append(table)
            elements.append(Spacer(1, 15))

            # TOTAL AMOUNT
            elements.append(Paragraph(f"<b>Total Amount:</b> {debit_note.total}", bold))
            elements.append(Spacer(1, 15))

            # BUILD PDF
            doc.build(elements)
            buffer.seek(0)

            response = HttpResponse(buffer, content_type='application/pdf')
            response['Content-Disposition'] = f'inline; filename="debit_note_{debit_note.DEBIT_NOTE_ID}.pdf"'
            return response

        except DebitNote.DoesNotExist:
            return Response({"error": "Debit Note not found"}, status=status.HTTP_404_NOT_FOUND)

class DebitNoteEmailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            debit_note = DebitNote.objects.get(id=pk)
            email = request.data.get('email')
            if not email:
                return Response({'error': 'Email is required'}, status=status.HTTP_400_BAD_REQUEST)
            subject = f'Debit Note {debit_note.DEBIT_NOTE_ID}'
            html_message = render_to_string('debit_note_email_template.html', {'debit_note': debit_note})
            msg = EmailMessage(subject, html_message, to=[email])
            msg.content_subtype = 'html'
            msg.send()
            return Response({'message': 'Email sent successfully'}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'error': 'Debit Note not found'}, status=status.HTTP_404_NOT_FOUND)
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser

from .models import (
    PurchaseBill,
    PurchaseBillItem,
    PurchaseBillComment,
    PurchaseBillAttachment,
    PurchaseBillHistory
)

from .serializers import (
    PurchaseBillSerializer,
    PurchaseBillCreateUpdateSerializer,
    PurchaseBillItemSerializer,
    PurchaseBillCommentSerializer,
    PurchaseBillAttachmentSerializer,
    PurchaseBillHistorySerializer
)
class PurchaseBillListCreateView(generics.ListCreateAPIView):
    queryset = PurchaseBill.objects.all().order_by('-id')
    serializer_class = PurchaseBillSerializer

    def get_serializer_class(self):
        if self.request.method == "POST":
            return PurchaseBillCreateUpdateSerializer
        return PurchaseBillSerializer
class PurchaseBillDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = PurchaseBill.objects.all()

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return PurchaseBillCreateUpdateSerializer
        return PurchaseBillSerializer
class PurchaseBillAddCommentView(generics.CreateAPIView):
    serializer_class = PurchaseBillCommentSerializer

    def perform_create(self, serializer):
        bill_id = self.kwargs["pk"]
        bill = PurchaseBill.objects.get(id=bill_id)
        serializer.save(purchase_bill=bill)
class PurchaseBillCommentListView(generics.ListAPIView):
    serializer_class = PurchaseBillCommentSerializer

    def get_queryset(self):
        bill_id = self.kwargs["pk"]
        return PurchaseBillComment.objects.filter(purchase_bill_id=bill_id)
class PurchaseBillAddAttachmentView(generics.CreateAPIView):
    serializer_class = PurchaseBillAttachmentSerializer
    parser_classes = [MultiPartParser, FormParser]

    def perform_create(self, serializer):
        bill_id = self.kwargs["pk"]
        bill = PurchaseBill.objects.get(id=bill_id)
        serializer.save(purchase_bill=bill)
class PurchaseBillAttachmentListView(generics.ListAPIView):
    serializer_class = PurchaseBillAttachmentSerializer

    def get_queryset(self):
        bill_id = self.kwargs["pk"]
        return PurchaseBillAttachment.objects.filter(purchase_bill_id=bill_id)
class PurchaseBillHistoryListView(generics.ListAPIView):
    serializer_class = PurchaseBillHistorySerializer

    def get_queryset(self):
        bill_id = self.kwargs["pk"]
        return PurchaseBillHistory.objects.filter(purchase_bill_id=bill_id).order_by('-timestamp')
class PurchaseBillAddHistoryView(generics.CreateAPIView):
    serializer_class = PurchaseBillHistorySerializer

    def perform_create(self, serializer):
        bill_id = self.kwargs["pk"]
        bill = PurchaseBill.objects.get(id=bill_id)
        serializer.save(purchase_bill=bill)

from rest_framework.views import APIView

class PurchaseBillSubmitView(APIView):
    def post(self, request, pk):
        try:
            bill = PurchaseBill.objects.get(id=pk)
        except PurchaseBill.DoesNotExist:
            return Response({"error": "Bill not found"}, status=404)

        bill.status = "Submitted"
        bill.approved_status = "Pending"
        bill.save()

        # Add to history
        PurchaseBillHistory.objects.create(
            purchase_bill=bill,
            action="Bill Submitted",
            user=request.user
        )

        return Response({"message": "Bill Submitted Successfully"}, status=200)
from django.shortcuts import get_object_or_404
class PurchaseBillApproveView(APIView):
    def post(self, request, pk):
        bill = get_object_or_404(PurchaseBill, id=pk)
        bill = PurchaseBill.objects.get(id=pk)
        bill.status = "Approved"
        bill.approved_status = "Cancelled"
        bill.save()

        PurchaseBillHistory.objects.create(
            purchase_bill=bill,
            action="Bill Approved",
            user=request.user
        )

        return Response({"message": "Bill Approved"})
class PurchaseBillCancelView(APIView):
    def post(self, request, pk):
        bill = PurchaseBill.objects.get(id=pk)
        bill.status = "Cancelled"
        bill.approved_status = "Cancelled"
        bill.save()

        PurchaseBillHistory.objects.create(
            purchase_bill=bill,
            action="Bill Cancelled",
            user=request.user
        )
        return Response({"message": "Bill Cancelled"})
from django.shortcuts import get_object_or_404
from django.http import HttpResponse
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from .models import PurchaseBill

def PurchaseBillPDFView(request, pk):
    bill = get_object_or_404(PurchaseBill, pk=pk)
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename=purchase_bill_{bill.bill_no}.pdf'

    doc = SimpleDocTemplate(response, pagesize=A4, leftMargin=35, rightMargin=35, topMargin=30, bottomMargin=25)
    styles = getSampleStyleSheet()
    story = []
    normal = styles['Normal']

    # Header
    story.append(Paragraph(f"<b><font size=18>PURCHASE BILL</font></b>", styles['Title']))
    story.append(Spacer(1, 10))
    status_color = {
        'Draft': colors.yellow,
        'Submitted': colors.lightblue,
        'Cancelled': colors.pink,
        'Approved': colors.lightgreen
    }.get(bill.status, colors.white)
    status_style = ParagraphStyle(name='status', alignment=1, fontSize=12, backColor=status_color, spaceAfter=10)
    story.append(Paragraph(f"<b>Status: {bill.status}</b>", status_style))
    story.append(Spacer(1, 10))

    # Supplier Details
    story.append(Paragraph("<b>Supplier Details</b>", styles['Heading3']))
    supplier_data = [
        ['Name', bill.supplier.name],
        ['Contact Person', bill.contact_person or '-'],
        ['Email', bill.supplier_email or '-'],
        ['Address', bill.supplier_address or '-'],
        ['Payment Term', bill.payment_term or '-'],
        ['Currency', bill.currency],
        ['Tax ID No', bill.tax_identification_no or '-']
    ]
    table = Table(supplier_data, colWidths=[150, 350])
    table.setStyle(TableStyle([("GRID", (0,0), (-1,-1), 0.5, colors.black)]))
    story.append(table)
    story.append(Spacer(1, 10))

    # Bill Details
    story.append(Paragraph("<b>Bill Details</b>", styles['Heading3']))
    bill_info = [
        ['Bill No', bill.bill_no],
        ['Bill Date', str(bill.bill_date)],
        ['Due Date', str(bill.due_date) if bill.due_date else '-'],
        ['Vendor Invoice No', bill.vendor_invoice_number or '-'],
        ['Vendor Invoice Date', str(bill.vendor_invoice_date) if bill.vendor_invoice_date else '-'],
        ['Purchase Type', bill.purchase_type or '-'],
        ['Department', bill.department or '-'],
        ['Description', bill.bill_description or '-']
    ]
    table = Table(bill_info, colWidths=[150, 350])
    table.setStyle(TableStyle([("GRID", (0,0), (-1,-1), 0.5, colors.black)]))
    story.append(table)
    story.append(Spacer(1, 10))

    # Reference Documents
    story.append(Paragraph("<b>Reference Documents</b>", styles['Heading3']))
    ref_data = [
        ['Purchase Order No', bill.purchase_order_number or '-'],
        ['GRN Number', bill.grn_number or '-']
    ]
    table = Table(ref_data, colWidths=[150, 350])
    table.setStyle(TableStyle([("GRID", (0,0), (-1,-1), 0.5, colors.black)]))
    story.append(table)
    story.append(Spacer(1, 10))

    # Line Items
    story.append(Paragraph("<b>Line Items</b>", styles['Heading3']))
    items_table = [['#','Item Code','Product','Qty','UOM','Unit Price','Tax %','Discount %','Total']]
    for idx, item in enumerate(bill.items.all(), start=1):
        items_table.append([
            str(idx),
            item.item_code or '-',
            item.product.name if item.product else '-',
            str(item.quantity),
            item.uom or '-',
            f'₹ {item.unit_price:.2f}',
            f'{item.tax_percentage:.2f}',
            f'{item.discount_percentage:.2f}',
            f'₹ {item.total:.2f}'
        ])
    table = Table(items_table, colWidths=[30, 80, 120, 40, 40, 60, 50, 50, 60])
    table.setStyle(TableStyle([
        ("GRID", (0,0), (-1,-1), 0.5, colors.black),
        ("BACKGROUND", (0,0), (-1,0), colors.lightgrey),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold")
    ]))
    story.append(table)
    story.append(Spacer(1, 10))

    # Financials
    story.append(Paragraph("<b>Financial Details</b>", styles['Heading3']))
    financial_data = [
        ['Invoice Amount', f'₹ {bill.invoice_amount:.2f}'],
        ['Tax Amount', f'₹ {bill.tax_amount:.2f}'],
        ['Total Amount', f'₹ {bill.total_amount:.2f}'],
        ['Payment Date', str(bill.payment_date) if bill.payment_date else '-'],
        ['Payment Status', bill.payment_status]
    ]
    table = Table(financial_data, colWidths=[150, 350])
    table.setStyle(TableStyle([("GRID", (0,0), (-1,-1), 0.5, colors.black)]))
    story.append(table)
    story.append(Spacer(1, 10))

    # Comments
    if bill.comments.exists():
        story.append(Paragraph("<b>Comments</b>", styles['Heading3']))
        for comment in bill.comments.all():
            story.append(Paragraph(f"{comment.created_by.username if comment.created_by else 'Unknown'}: {comment.comment}", normal))
        story.append(Spacer(1,10))

    # History
    if bill.history.exists():
        story.append(Paragraph("<b>History</b>", styles['Heading3']))
        for h in bill.history.all():
            story.append(Paragraph(f"{h.timestamp.strftime('%d-%m-%Y %H:%M')} - {h.user.username if h.user else 'Unknown'}: {h.action}", normal))
        story.append(Spacer(1,10))

    # Attachments
    if bill.attachments.exists():
        story.append(Paragraph("<b>Attachments</b>", styles['Heading3']))
        for attach in bill.attachments.all():
            story.append(Paragraph(f"{attach.file.name} uploaded by {attach.uploaded_by.username if attach.uploaded_by else 'Unknown'}", normal))

    doc.build(story)
    return response


from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone

from .models import (
    PettyCashVoucher,
    PettyCashLineItem,
    VoucherComment,
    VoucherHistory,
    VoucherAttachment,
    PettyCashVoucherRevision,
)
from .serializers import (
    PettyCashVoucherSerializer,
    PettyCashLineItemSerializer,
    VoucherCommentSerializer,
    VoucherHistorySerializer,
    VoucherAttachmentSerializer,
    PettyCashVoucherRevisionSerializer,
)


 
class PettyCashVoucherListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        vouchers = PettyCashVoucher.objects.all().order_by('-created_at')
        serializer = PettyCashVoucherSerializer(vouchers, many=True)
        return Response(serializer.data)

    def post(self, request):
        data = request.data.copy()

        serializer = PettyCashVoucherSerializer(data=data)
        if serializer.is_valid():
            voucher = serializer.save()
            return Response(PettyCashVoucherSerializer(voucher).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


 
class PettyCashVoucherDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        try:
            voucher = PettyCashVoucher.objects.get(id=pk)
            serializer = PettyCashVoucherSerializer(voucher)
            return Response(serializer.data)
        except ObjectDoesNotExist:
            return Response({'error': 'Voucher not found'}, status=status.HTTP_404_NOT_FOUND)

    def put(self, request, pk):
        try:
            voucher = PettyCashVoucher.objects.get(id=pk)
        except ObjectDoesNotExist:
            return Response({'error': 'Voucher not found'}, status=status.HTTP_404_NOT_FOUND)

        action = request.data.get('action')

        
        if action == "delete":
            voucher.delete()
            return Response({'message': 'Voucher deleted'}, status=status.HTTP_200_OK)

        
        elif action == "submit":
            voucher.status = "submitted"

        elif action == "approve":
            voucher.status = "approved"

        elif action == "reject":
            voucher.status = "rejected"

        elif action == "sent_back":
            voucher.status = "sent_back"

        elif action == "mark_as_paid":
            voucher.status = "paid"

        elif action == "cancel":
            voucher.status = "cancelled"

        else:
            
            serializer = PettyCashVoucherSerializer(voucher, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(PettyCashVoucherSerializer(voucher).data)

            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        # Save changes and update revision/history
        voucher.save()
        return Response(PettyCashVoucherSerializer(voucher).data, status=status.HTTP_200_OK)


 
class PettyCashLineItemView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            voucher = PettyCashVoucher.objects.get(id=pk)
        except ObjectDoesNotExist:
            return Response({'error': 'Voucher not found'}, status=status.HTTP_404_NOT_FOUND)

        item_data = request.data.copy()
        item_data['voucher'] = pk

        serializer = PettyCashLineItemSerializer(data=item_data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


 
class VoucherCommentView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            voucher = PettyCashVoucher.objects.get(id=pk)
        except ObjectDoesNotExist:
            return Response({'error': 'Voucher not found'}, status=status.HTTP_404_NOT_FOUND)

        data = request.data.copy()
        data['voucher'] = pk

        serializer = VoucherCommentSerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class VoucherAttachmentView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            voucher = PettyCashVoucher.objects.get(id=pk)
        except ObjectDoesNotExist:
            return Response({'error': 'Voucher not found'}, status=status.HTTP_404_NOT_FOUND)

        data = request.data.copy()
        data['voucher'] = pk

        serializer = VoucherAttachmentSerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

 
class VoucherHistoryListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        try:
            voucher = PettyCashVoucher.objects.get(id=pk)
        except ObjectDoesNotExist:
            return Response({'error': 'Voucher not found'}, status=status.HTTP_404_NOT_FOUND)

        history = voucher.history.all().order_by('-timestamp')
        serializer = VoucherHistorySerializer(history, many=True)
        return Response(serializer.data)

class VoucherRevisionListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        try:
            voucher = PettyCashVoucher.objects.get(id=pk)
        except ObjectDoesNotExist:
            return Response({'error': 'Voucher not found'}, status=status.HTTP_404_NOT_FOUND)

        revisions = voucher.revisions.all().order_by('-created_at')
        serializer = PettyCashVoucherRevisionSerializer(revisions, many=True)
        return Response(serializer.data)


#  pettycash  Payment & Approval view page

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404

from .models import (
    PettyCashPayment,
    PettyCashVoucher,
    PaymentHistory,
    PaymentAttachment,
    PaymentComment
)
from .serializers import (
    PettyCashPaymentSerializer,
    PaymentAttachmentSerializer,
    PaymentCommentSerializer,
    PaymentHistorySerializer
)

# -------------------------------------------------------------
# 1. LIST + CREATE (Voucher → Auto-fill)
# -------------------------------------------------------------
class PettyCashPaymentListCreateAPIView(APIView):

    def get(self, request):
        payments = PettyCashPayment.objects.all()
        serializer = PettyCashPaymentSerializer(payments, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        # Accept either "voucher" or "PettyCashVoucher" from frontend
        voucher_id = request.data.get("voucher") or request.data.get("PettyCashVoucher")
        if not voucher_id:
            return Response({"error": "Voucher ID is required"}, status=status.HTTP_400_BAD_REQUEST)

        # Fetch voucher object
        voucher = get_object_or_404(PettyCashVoucher, id=voucher_id)

        # Auto-fill fields from voucher
        auto_fields = {
            "voucher": voucher.id,  # Must be PK, not voucher.no
            "payment_mode": voucher.payment_mode,
            "approved_by": voucher.approved_by,
            "status": voucher.status,
            "reimbursement_date": voucher.reimbursement_date
        }

        # Merge user input + auto-fill
        final_data = {**request.data, **auto_fields}

        serializer = PettyCashPaymentSerializer(data=final_data)
        if serializer.is_valid():
            payment = serializer.save()

            # Log history
            PaymentHistory.objects.create(
                payment=payment,
                changed_by=request.user,
                field_name="CREATE",
                old_value="-",
                new_value="Payment created (Voucher Auto-fill)"
            )

            return Response(serializer.data, status=status.HTTP_201_CREATED)

        # Debug: print errors if serializer fails
        print(serializer.errors)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# -------------------------------------------------------------
# 2. RETRIEVE + UPDATE + DELETE
# -------------------------------------------------------------
class PettyCashPaymentDetailAPIView(APIView):

    def get(self, request, pk):
        payment = get_object_or_404(PettyCashPayment, pk=pk)
        serializer = PettyCashPaymentSerializer(payment)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def patch(self, request, pk):
        payment = get_object_or_404(PettyCashPayment, pk=pk)
        serializer = PettyCashPaymentSerializer(payment, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()

            PaymentHistory.objects.create(
                payment=payment,
                changed_by=request.user,
                field_name="UPDATE",
                old_value="-",
                new_value="Payment updated"
            )
            return Response(serializer.data, status=status.HTTP_200_OK)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        payment = get_object_or_404(PettyCashPayment, pk=pk)
        payment.delete()

        PaymentHistory.objects.create(
            payment=payment,
            changed_by=request.user,
            field_name="DELETE",
            old_value="-",
            new_value="Payment deleted"
        )
        return Response({"message": "Payment deleted"}, status=status.HTTP_204_NO_CONTENT)


# -------------------------------------------------------------
# 3. APPROVAL API
# -------------------------------------------------------------
class PaymentApprovalAPIView(APIView):

    def post(self, request, pk):
        payment = get_object_or_404(PettyCashPayment, pk=pk)
        action = request.data.get("action")  # approve / reject

        if action not in ["approve", "reject"]:
            return Response({"error": "Invalid action"}, status=status.HTTP_400_BAD_REQUEST)

        old_status = payment.status
        payment.status = "Approved" if action == "approve" else "Rejected"
        payment.save()

        # Log history
        PaymentHistory.objects.create(
            payment=payment,
            changed_by=request.user,
            field_name="status",
            old_value=old_status,
            new_value=payment.status
        )

        serializer = PettyCashPaymentSerializer(payment)
        return Response(serializer.data, status=status.HTTP_200_OK)


# -------------------------------------------------------------
# 4. ADD ATTACHMENT API
# -------------------------------------------------------------
class PaymentAttachmentAddAPIView(APIView):

    def post(self, request, pk):
        payment = get_object_or_404(PettyCashPayment, pk=pk)
        file = request.FILES.get("file")

        if not file:
            return Response({"error": "File is required"}, status=status.HTTP_400_BAD_REQUEST)

        attachment = PaymentAttachment.objects.create(
            payment=payment,
            file=file,
            uploaded_by=request.user
        )

        PaymentHistory.objects.create(
            payment=payment,
            changed_by=request.user,
            field_name="attachment",
            old_value="-",
            new_value=f"Attachment added: {file.name}"
        )

        serializer = PaymentAttachmentSerializer(attachment)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


# -------------------------------------------------------------
# 5. ADD COMMENT API
# -------------------------------------------------------------
class PaymentCommentAddAPIView(APIView):

    def post(self, request, pk):
        payment = get_object_or_404(PettyCashPayment, pk=pk)
        comment_text = request.data.get("comment")

        if not comment_text:
            return Response({"error": "Comment cannot be empty"}, status=status.HTTP_400_BAD_REQUEST)

        comment = PaymentComment.objects.create(
            payment=payment,
            comment=comment_text,
            commented_by=request.user
        )

        PaymentHistory.objects.create(
            payment=payment,
            changed_by=request.user,
            field_name="comment",
            old_value="-",
            new_value=f"New comment added"
        )

        serializer = PaymentCommentSerializer(comment)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


# -------------------------------------------------------------
# 6. ADD HISTORY (Manual)
# -------------------------------------------------------------
class PaymentHistoryAddAPIView(APIView):

    def post(self, request, pk):
        payment = get_object_or_404(PettyCashPayment, pk=pk)
        field_name = request.data.get("field_name")
        old_value = request.data.get("old_value", "-")
        new_value = request.data.get("new_value", "-")

        if not field_name:
            return Response({"error": "field_name is required"}, status=status.HTTP_400_BAD_REQUEST)

        history = PaymentHistory.objects.create(
            payment=payment,
            changed_by=request.user,
            field_name=field_name,
            old_value=old_value,
            new_value=new_value
        )

        serializer = PaymentHistorySerializer(history)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


# Ledger Posting Information Page

# views.py (Only APIView – No ViewSet)

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import api_view, permission_classes
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.http import JsonResponse

from .models import Ledger, LedgerComment, LedgerAttachment, LedgerHistory
from .serializers import (
    LedgerSerializer,
    LedgerCommentSerializer,
    LedgerAttachmentSerializer
)


class LedgerListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        ledgers = Ledger.objects.select_related('voucher', 'posted_by') \
            .prefetch_related('line_items', 'comments', 'attachments') \
            .all().order_by('-created_at')
        
        serializer = LedgerSerializer(ledgers, many=True, context={'request': request})
        return Response(serializer.data)

    def post(self, request):
        serializer = LedgerSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LedgerDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, pk):
        return get_object_or_404(Ledger, pk=pk)

    def get(self, request, pk):
        ledger = self.get_object(pk)
        serializer = LedgerSerializer(ledger, context={'request': request})
        return Response(serializer.data)

    def put(self, request, pk):
        ledger = self.get_object(pk)
        serializer = LedgerSerializer(ledger, data=request.data, partial=True, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        ledger = self.get_object(pk)
        ledger.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class LedgerAddCommentAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        ledger = get_object_or_404(Ledger, pk=pk)
        serializer = LedgerCommentSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(ledger=ledger, commented_by=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LedgerUploadAttachmentAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        ledger = get_object_or_404(Ledger, pk=pk)
        file = request.FILES.get('file')

        if not file:
            return Response({"error": "File is required"}, status=status.HTTP_BAD_REQUEST)

        attachment = LedgerAttachment.objects.create(
            ledger=ledger,
            file=file,
            uploaded_by=request.user
        )
        serializer = LedgerAttachmentSerializer(attachment, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class LedgerApproveAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        ledger = get_object_or_404(Ledger, pk=pk)

        if ledger.ledger_status != 'pending':
            return Response({"error": "Only pending ledgers  approved here"}, 
                          status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            # History entry
            LedgerHistory.objects.create(
                ledger=ledger,
                old_status=ledger.ledger_status,
                new_status='approved',
                changed_by=request.user,
                remarks=request.data.get('remarks', 'Approved')
            )

            ledger.ledger_status = 'approved'
            ledger.posted_status = 'posted'
            ledger.posted_by = request.user
            ledger.save()

        serializer = LedgerSerializer(ledger, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)


class LedgerRejectAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        ledger = get_object_or_404(Ledger, pk=pk)
        remarks = request.data.get('remarks', '').strip()

        if not remarks:
            return Response({"error": "Remarks are required for rejection"}, 
                          status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            LedgerHistory.objects.create(
                ledger=ledger,
                old_status=ledger.ledger_status,
                new_status='rejected',
                changed_by=request.user,
                remarks=remarks
            )

            ledger.ledger_status = 'rejected'
            ledger.save()

        serializer = LedgerSerializer(ledger, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)
