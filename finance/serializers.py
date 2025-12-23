from rest_framework import serializers

from core import models
from .models import CreditNote, CreditNoteItem, CreditNoteAttachment, CreditNoteRemark, CreditNotePaymentRefund, DebitNote, DebitNoteHistory, DebitNoteItem, DebitNoteAttachment, DebitNoteRemark, DebitNotePaymentRecover
from core.serializers import BranchSerializer, CandidateSerializer  , SupplierSerializer
from crm.serializers import CustomerSerializer, ProductSerializer, InvoiceSerializer
from purchase.serializers import PurchaseOrderSerializer
from masters.models import Product
from purchase.models import PurchaseOrder
from masters.models import Supplier




class CreditNoteAttachmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = CreditNoteAttachment
        fields = ['id', 'file']

class CreditNoteRemarkSerializer(serializers.ModelSerializer):
    class Meta:
        model = CreditNoteRemark
        fields = ['id', 'text', 'created_by', 'timestamp'] 
        read_only_fields = ['created_by', 'timestamp']

class CreditNoteItemSerializer(serializers.ModelSerializer):
    product = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.all()
    )

    class Meta:
        model = CreditNoteItem
        fields = ['id', 'product', 'product_id', 'returned_qty', 'uom', 'return_reason', 'unit_price', 'tax', 'discount', 'total']
        read_only_fields = ['uom', 'unit_price', 'tax', 'discount', 'total']

def create(self, validated_data):
        product = validated_data['product']

        validated_data['uom'] = product.uom
        validated_data['unit_price'] = product.unit_price or 0
        validated_data['tax'] = product.tax or 0
        validated_data['discount'] = product.discount or 0

        return super().create(validated_data)

class CreditNotePaymentRefundSerializer(serializers.ModelSerializer):
    class Meta:
        model = CreditNotePaymentRefund
        fields = ['id', 'amount_paid_by_customer', 'balance_due_by_customer', 'invoice_return_amount', 'balance_to_refund', 'refund_mode', 'refund_paid', 'refund_date', 'adjusted_invoice_reference']

class CreditNoteSerializer(serializers.ModelSerializer):
    items = CreditNoteItemSerializer(many=True, required=False)
    attachments = CreditNoteAttachmentSerializer(many=True, required=False)
    remarks = CreditNoteRemarkSerializer(many=True, required=False)
    payment_refund = CreditNotePaymentRefundSerializer(required=False)
    invoice_reference = InvoiceSerializer()
    customer = CustomerSerializer()
    created_by = CandidateSerializer()
    branch = BranchSerializer()

    class Meta:
        model = CreditNote
        fields = ['id', 'CREDIT_NOTE_ID', 'credit_note_date', 'invoice_reference', 'created_by', 'branch', 'currency', 'customer', 'customer_id', 'billing_address', 'phone_number', 'invoice_date', 'due_date', 'payment_terms', 'invoice_status', 'payment_status', 'invoice_total', 'items', 'attachments', 'remarks', 'payment_refund']
        read_only_fields = [
            'balance_due_by_customer',
            'invoice_return_amount',
            'balance_to_refund'
        ]
    def create(self, validated_data):
        items_data = validated_data.pop('items', [])
        attachments_data = validated_data.pop('attachments', [])
        remarks_data = validated_data.pop('remarks', [])
        payment_refund_data = validated_data.pop('payment_refund', None)
        credit_note = CreditNote.objects.create(**validated_data)
        for item_data in items_data:
            item = CreditNoteItemSerializer().create(item_data)
            credit_note.items.add(item)
        for attachment_data in attachments_data:
            CreditNoteAttachment.objects.create(credit_note=credit_note, **attachment_data)
        for remark_data in remarks_data:
            CreditNoteRemark.objects.create(credit_note=credit_note, **remark_data)
        if payment_refund_data:
            CreditNotePaymentRefund.objects.create(credit_note=credit_note, **payment_refund_data)
        return credit_note

class DebitNoteAttachmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = DebitNoteAttachment
        fields = ['id', 'file','uploaded_at']

class DebitNoteRemarkSerializer(serializers.ModelSerializer):
    class Meta:
        model = DebitNoteRemark
        fields = ['id', 'text', 'created_by', 'timestamp']
        read_only_fields = ['created_by', 'timestamp']
class DebitNoteHistorySerializer(serializers.ModelSerializer):
    performed_by_name = serializers.CharField(source='performed_by.username', read_only=True)

    class Meta:
        model = DebitNoteHistory
        fields = ['id', 'action', 'performed_by', 'performed_by_name', 'timestamp']


class DebitNoteItemSerializer(serializers.ModelSerializer):
    product_details = ProductSerializer(source='product', read_only=True)
    product_id = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.all(),
        source='product',
        write_only=True
    )

    class Meta:
        model = DebitNoteItem
        fields = ['id', 'product', 'product_id', 'returned_qty', 'uom', 'return_reason', 'unit_price', 'tax', 'discount', 'total']
        read_only_fields = ['uom', 'unit_price', 'tax', 'discount', 'total']
    

class DebitNotePaymentRecoverSerializer(serializers.ModelSerializer):
    class Meta:
        model = DebitNotePaymentRecover
        fields = ['id', 'amount_paid_to_vendor', 'balance_due_to_vendor', 'purchase_return_amount', 'balance_to_recover', 'refund_mode', 'refund_received', 'refund_date', 'adjusted_invoice_reference']
        read_only_fields = [
            'balance_due_to_vendor',
            'purchase_return_amount',
            'balance_to_recover'
        ]
class DebitNoteSerializer(serializers.ModelSerializer):
    items = DebitNoteItemSerializer(many=True, required=False)
    attachments = DebitNoteAttachmentSerializer(many=True, required=False)
    remarks = DebitNoteRemarkSerializer(many=True, required=False)
    payment_recover = DebitNotePaymentRecoverSerializer(required=False)
    po_reference_id = serializers.PrimaryKeyRelatedField(
        queryset=PurchaseOrder.objects.all(),
        source='po_reference',
        write_only=True,
        required=False
    )
    supplier = SupplierSerializer(read_only=True)
    supplier_id = serializers.PrimaryKeyRelatedField(
        queryset=Supplier.objects.all(),
        source='supplier',
        write_only=True
    )
    created_by = CandidateSerializer()
    branch = BranchSerializer()

    class Meta:
        model = DebitNote
        fields = ['id', 'DEBIT_NOTE_ID', 'debit_note_date', 'po_reference', 'created_by', 'branch', 'currency', 'supplier', 'supplier_id', 'po_date', 'due_date', 'payment_terms', 'inco_terms', 'payment_status', 'credit_limit', 'purchase_total', 'items', 'attachments', 'remarks', 'payment_recover']
        read_only_fields = ['DEBIT_NOTE_ID', 'total']
    def create(self, validated_data):
        items_data = validated_data.pop('items', [])
        attachments_data = validated_data.pop('attachments', [])
        remarks_data = validated_data.pop('remarks', [])
        payment_recover_data = validated_data.pop('payment_recover', None)
        debit_note = DebitNote.objects.create(**validated_data)
        for item_data in items_data:
            item = DebitNoteItemSerializer().create(item_data)
            debit_note.items.add(item)
        for attachment_data in attachments_data:
            DebitNoteAttachment.objects.create(debit_note=debit_note, **attachment_data)
        for remark_data in remarks_data:
            DebitNoteRemark.objects.create(debit_note=debit_note, **remark_data)
        if payment_recover_data:
            DebitNotePaymentRecover.objects.create(debit_note=debit_note, **payment_recover_data)
        return debit_note
from rest_framework import serializers
from .models import (
    PurchaseBill,
    PurchaseBillItem,
    PurchaseBillHistory,
    PurchaseBillComment,
    PurchaseBillAttachment
)
from masters.models import Product, Supplier
from purchase.models import PurchaseOrder


# -----------------------------
#   PURCHASE BILL ITEM
# -----------------------------
class PurchaseBillItemSerializer(serializers.ModelSerializer):

    class Meta:
        model = PurchaseBillItem
        fields = [
            'id',
            'bill_id',
            'item_code',
            'uom',
            'product',
            'quantity',
            'unit_price',
            'tax',
            'discount',
            'total',
        ]
        read_only_fields = ['total']


# -----------------------------
#   PURCHASE BILL COMMENT
# -----------------------------
class PurchaseBillCommentSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(
        source="created_by.username", read_only=True
    )

    class Meta:
        model = PurchaseBillComment
        fields = [
            'id',
            'comment',
            'created_by',
            'created_by_name',
            'created_at'
        ]
        read_only_fields = ['created_by', 'created_at']

# -----------------------------
#   PURCHASE BILL ATTACHMENT
# -----------------------------
class PurchaseBillAttachmentSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(
        source="uploaded_by.username", read_only=True
    )

    class Meta:
        model = PurchaseBillAttachment
        fields = [
            'id',
            'file',
            'uploaded_by',
            'uploaded_by_name',
            'uploaded_at'
        ]


# -----------------------------
#   PURCHASE BILL HISTORY
# -----------------------------
class PurchaseBillHistorySerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = PurchaseBillHistory
        fields = [
            'id',
            'action',
            'timestamp',
            'user',
            'user_name'
        ]


# -----------------------------
#   MAIN PURCHASE BILL SERIALIZER
# -----------------------------
class PurchaseBillSerializer(serializers.ModelSerializer):

    # NESTED FIELDS READ
    items = PurchaseBillItemSerializer(many=True, read_only=True)
    comments = PurchaseBillCommentSerializer(many=True, read_only=True)
    attachments = PurchaseBillAttachmentSerializer(many=True, read_only=True)
    history = PurchaseBillHistorySerializer(many=True, read_only=True)

    supplier_name = serializers.CharField(source='supplier.name', read_only=True)
    purchase_order_no = serializers.CharField(
        source='related_po.order_no', read_only=True
    )

    class Meta:
        model = PurchaseBill
        fields = [
            'id',
            'bill_no',

            # Vendor Invoice
            'vendor_invoice_number',
            'vendor_invoice_date',
            'invoice_received_date',

            # Dates
            'bill_date',
            'due_date',

            # PO and type
            'related_po',
            'purchase_order_no',
            'purchase_type',
            'department',
            'approved_status',
            'bill_description',

            # Supplier Info
            'supplier',
            'supplier_name',
            'payment_term',
            'currency',
            'tax_identification_no',
            'contact_person',
            'supplier_email',
            'supplier_address',

            # Reference Docs
            'purchase_order_number',
            'grn_number',

            # Financial
            'invoice_amount',
            'tax_amount',
            'total_amount',
            'payment_date',

            # Status
            'status',
            'payment_status',

            # Audit
            'created_by',
            'created_at',
            'updated_at',

            # Nested
            'items',
            'comments',
            'attachments',
            'history'
        ]

        read_only_fields = ['total_amount', 'created_at', 'updated_at']


# -----------------------------
#   BILL CREATE/UPDATE WITH ITEMS
# -----------------------------
class PurchaseBillCreateUpdateSerializer(serializers.ModelSerializer):
    items = PurchaseBillItemSerializer(many=True)

    class Meta:
        model = PurchaseBill
        fields = [
            'bill_no',
            'vendor_invoice_number',
            'vendor_invoice_date',
            'invoice_received_date',
            'bill_date',
            'due_date',
            'related_po',
            'purchase_type',
            'department',
            'approved_status',
            'bill_description',
            'supplier',
            'payment_term',
            'currency',
            'tax_identification_no',
            'contact_person',
            'supplier_email',
            'supplier_address',
            'purchase_order_number',
            'grn_number',
            'invoice_amount',
            'tax_amount',
            'payment_date',
            'status',
            'payment_status',
            'created_by',
            'items'
        ]

    def create(self, validated_data):
        items_data = validated_data.pop('items')
        bill = PurchaseBill.objects.create(**validated_data)

        for item in items_data:
            PurchaseBillItem.objects.create(purchase_bill=bill, **item)

        bill.update_total()
        return bill

    def update(self, instance, validated_data):
        items_data = validated_data.pop('items', None)

        # Update main fields
        for key, value in validated_data.items():
            setattr(instance, key, value)
        instance.save()

        # Replace all items
        if items_data is not None:
            instance.items.all().delete()
            for item in items_data:
                PurchaseBillItem.objects.create(purchase_bill=instance, **item)

        instance.update_total()
        return instance

   
from rest_framework import serializers
from .models import (
    PettyCashVoucher,
    PettyCashLineItem,
    VoucherComment,
    VoucherHistory,
    VoucherAttachment,
    PettyCashVoucherRevision,
    ExpenseType
)
from masters.models import Department
from crm.models import SalesOrder

class ExpenseTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExpenseType
        fields = ['id', 'name']

class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ['id', 'department', 'code']


class SalesOrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = SalesOrder
        fields = ['id', 'order_number']   

class PettyCashLineItemSerializer(serializers.ModelSerializer):
    department = DepartmentSerializer(read_only=True)

    class Meta:
        model = PettyCashLineItem
        fields = [
            'id',
            'voucher',
            'line_no',
            'expense_type',
            'description',
            'date',
            'amount',
            'department',
            'remarks',
            'voucher_number',
            'action'
        ]


 
class VoucherCommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = VoucherComment
        fields = ['id', 'voucher', 'comment', 'commented_by', 'timestamp', 'action']

class VoucherHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = VoucherHistory
        fields = [
            'id',
            'voucher',
            'changed_by',
            'timestamp',
            'field_name',
            'old_value',
            'new_value',
            'action'
        ]


class VoucherAttachmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = VoucherAttachment
        fields = ['id', 'voucher', 'file', 'uploaded_by', 'uploaded_at']


class PettyCashVoucherRevisionSerializer(serializers.ModelSerializer):
    class Meta:
        model = PettyCashVoucherRevision
        fields = [
            'id',
            'original_voucher',
            'revision_number',
            'voucher_snapshot',
            'created_at',
            'changed_by'
        ]

class PettyCashVoucherSerializer(serializers.ModelSerializer):
    expense_type = ExpenseTypeSerializer(read_only=True)
    department = DepartmentSerializer(read_only=True)
    sales_order_reference = SalesOrderSerializer(read_only=True)
    line_items = PettyCashLineItemSerializer(many=True, read_only=True)
    comments = VoucherCommentSerializer(many=True, read_only=True)
    history = VoucherHistorySerializer(many=True, read_only=True)
    attachments = VoucherAttachmentSerializer(many=True, read_only=True)
    revisions = PettyCashVoucherRevisionSerializer(many=True, read_only=True)

    class Meta:
        model = PettyCashVoucher
        fields = [
            'id',
            'voucher_no',
            'transaction_id',
            'voucher_date',
            'employee_id',
            'requested_by',
            'sales_order_reference',
            'expense_type',
            'description',
            'amount',
            'department',
            'payment_mode',
            'approved_by',
            'status',
            'reimbursement_date',
            'created_at',
            'updated_at',
            'line_items',
            'comments',
            'history',
            'attachments',
            'revisions'
        ]



# pettycash  Payment & Approval_serializer Page 

from rest_framework import serializers
from .models import PettyCashPayment, PaymentLineItem, PaymentAttachment, PaymentComment, PaymentHistory


class PaymentLineItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentLineItem
        fields = [
            'id', 'line_no', 'bill_id', 'item_code', 'item_name',
            'quantity', 'uom', 'unit_price', 'tax', 'discount', 'total', 'action'
        ]

class PaymentAttachmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentAttachment
        fields = ['id', 'file', 'uploaded_by', 'uploaded_at']

class PaymentCommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentComment
        fields = ['id', 'comment', 'commented_by', 'timestamp', 'action']

class PaymentHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentHistory
        fields = ['id', 'changed_by', 'timestamp', 'field_name', 'old_value', 'new_value', 'action']

class PettyCashPaymentSerializer(serializers.ModelSerializer):
    line_items = PaymentLineItemSerializer(many=True, read_only=True, source='voucher.payment_line_items')
    attachments = PaymentAttachmentSerializer(many=True, read_only=True)
    comments = PaymentCommentSerializer(many=True, read_only=True)
    history = PaymentHistorySerializer(many=True, read_only=True)

    class Meta:
        model = PettyCashPayment
        fields = [
            'id', 'voucher', 'payment_mode', 'approved_by', 'status',
            'reimbursement_date', 'transaction_id', 'processed_by', 'payment_date',
            'line_items', 'attachments', 'comments', 'history'
        ]



# Ledger Posting Information Page

# serializers.py
from rest_framework import serializers
from .models import (
    Ledger,
    LedgerLineItem,
    LedgerHistory,
    LedgerComment,
    LedgerAttachment
)
from django.contrib.auth import get_user_model

User = get_user_model()


class LedgerLineItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = LedgerLineItem
        fields = [
            'id',
            'ledger_date',
            'ledger_account_name',
            'ledger_account_code',
            'debit',
            'credit',
            'description',
            'posted_status',
            'posted_by',
        ]
        read_only_fields = ['posted_by']


class LedgerHistorySerializer(serializers.ModelSerializer):
    changed_by = serializers.StringRelatedField(read_only=True)
    changed_at = serializers.DateTimeField(format="%Y-%m-%d %H:%M:%S", read_only=True)

    class Meta:
        model = LedgerHistory
        fields = ['id', 'old_status', 'new_status', 'changed_by', 'changed_at', 'remarks']
        read_only_fields = ['changed_by', 'changed_at']


class LedgerCommentSerializer(serializers.ModelSerializer):
    commented_by = serializers.StringRelatedField(read_only=True)
    commented_at = serializers.DateTimeField(format="%Y-%m-%d %H:%M:%S", read_only=True)

    class Meta:
        model = LedgerComment
        fields = ['id', 'comment', 'commented_by', 'commented_at']
        read_only_fields = ['commented_by', 'commented_at']


class LedgerAttachmentSerializer(serializers.ModelSerializer):
    uploaded_by = serializers.StringRelatedField(read_only=True)
    uploaded_at = serializers.DateTimeField(format="%Y-%m-%d %H:%M:%S", read_only=True)
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = LedgerAttachment
        fields = ['id', 'file', 'file_url', 'uploaded_at', 'uploaded_by']
        read_only_fields = ['uploaded_by', 'uploaded_at', 'file_url']

    def get_file_url(self, obj):
        if obj.file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.file.url)
            return obj.file.url
        return None


class LedgerSerializer(serializers.ModelSerializer):
    line_items = LedgerLineItemSerializer(many=True, read_only=True)
    history = LedgerHistorySerializer(many=True, read_only=True)
    comments = LedgerCommentSerializer(many=True, read_only=True)
    attachments = LedgerAttachmentSerializer(many=True, read_only=True)

    # Display voucher number instead of full object
    voucher_no = serializers.CharField(source='voucher.voucher_no', read_only=True)
    
    # Show posted_by username
    posted_by = serializers.StringRelatedField(read_only=True)

    # Total debit & credit for quick view
    total_debit = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    total_credit = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    created_at = serializers.DateTimeField(format="%Y-%m-%d %H:%M:%S", read_only=True)
    updated_at = serializers.DateTimeField(format="%Y-%m-%d %H:%M:%S", read_only=True)

    class Meta:
        model = Ledger
        fields = [
            'id',
            'voucher',
            'voucher_no',
            'ledger_date',
            'debit_amount',
            'credit_amount',
            'ledger_status',
            'posted_status',
            'ledger_account_name',
            'ledger_account_code',
            'narration',
            'posted_by',
            'total_debit',
            'total_credit',
            'created_at',
            'updated_at',
            'line_items',
            'history',
            'comments',
            'attachments',
        ]
        read_only_fields = ['posted_by', 'total_debit', 'total_credit', 'voucher_no']

    def get_total_debit(self, obj):
        return obj.line_items.aggregate(total=models.Sum('debit'))['total'] or 0

    def get_total_credit(self, obj):
        return obj.line_items.aggregate(total=models.Sum('credit'))['total'] or 0
  
    def create(self, validated_data):
         return super().create(validated_data)
