from django.db import models
from django.utils import timezone
from django.contrib.auth import get_user_model
from decimal import Decimal

from masters.models import Branch, Department,Supplier,Customer, Product
from core.models import Candidate
from crm.models import Invoice
from purchase.models import PurchaseOrder

User = get_user_model()

def generate_credit_note_id():  
    last_cn = CreditNote.objects.order_by('-id').first()
    return f"CRN-{str(last_cn.id + 1).zfill(4)}" if last_cn else "CRN-0001"


def generate_debit_note_id():
    from .models import DebitNote
    last_dn = DebitNote.objects.order_by('-id').first()
    return f"DBN-{str(last_dn.id + 1).zfill(4)}" if last_dn else "DBN-0001"


class CreditNoteAttachment(models.Model):
    credit_note = models.ForeignKey('CreditNote', on_delete=models.CASCADE, related_name='attachments')
    file = models.FileField(upload_to='credit_note_attachments/')

class CreditNoteRemark(models.Model):
    credit_note = models.ForeignKey('CreditNote', on_delete=models.CASCADE, related_name='remarks')
    text = models.TextField()
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    timestamp = models.DateTimeField(default=timezone.now)

class CreditNote(models.Model):
    CREDIT_NOTE_ID = models.CharField(max_length=20, unique=True, editable=False, default=generate_credit_note_id)
    credit_note_date = models.DateField(default=timezone.now)
    invoice_reference = models.ForeignKey(Invoice, on_delete=models.SET_NULL, null=True, blank=True)
    created_by = models.ForeignKey(Candidate, on_delete=models.SET_NULL, null=True, limit_choices_to={'department__department_name__icontains': 'sales'})
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True)
    currency = models.CharField(max_length=3, choices=[('USD', 'USD'), ('EUR', 'EUR'), ('INR', 'INR'), ('GBP', 'GBP'), ('SGD', 'SGD')], default='INR')
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True)
    # Removed customer_id since it clashes with customer
    billing_address = models.TextField(blank=True)
    phone_number = models.CharField(max_length=15, blank=True)
    invoice_date = models.DateField(blank=True, null=True)
    due_date = models.DateField(blank=True, null=True)
    payment_terms = models.CharField(max_length=20, choices=[('Net 15', 'Net 15'), ('Net 30', 'Net 30'), ('Net 45', 'Net 45'), ('Due on Receipt', 'Due on Receipt')], default='Net 30')
    invoice_status = models.CharField(max_length=20, choices=[('Draft', 'Draft'), ('Sent', 'Sent'), ('Paid', 'Paid'), ('Overdue', 'Overdue'), ('Cancelled', 'Cancelled')], default='Draft')
    payment_status = models.CharField(max_length=20, choices=[('Paid', 'Paid'), ('Partial', 'Partial'), ('Unpaid', 'Unpaid')], default='Unpaid')
    invoice_total = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    status = models.CharField(
           max_length=20,
           choices=[
        ('Draft', 'Draft'),
        ('Submitted', 'Submitted'),
        ('Paid', 'Paid'),
        ('Cancelled', 'Cancelled')
    ],
        default='Draft'
)
    credit_reason = models.CharField(
        max_length=200,
        blank=True
    )
    internal_notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return self.CREDIT_NOTE_ID
class CreditNoteItem(models.Model):
    credit_note = models.ForeignKey(CreditNote, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True)
    returned_qty = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    uom = models.CharField(max_length=20, blank=True)
    return_reason = models.CharField(max_length=200, blank=True)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    tax = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    discount = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))

    def save(self, *args, **kwargs):
        # Ensure all are Decimal
        self.returned_qty = Decimal(self.returned_qty or 0)
        self.unit_price = Decimal(self.unit_price or 0)
        self.discount = Decimal(self.discount or 0)
        self.tax = Decimal(self.tax or 0)

        # Calculate total using only Decimals
        self.total = self.returned_qty * self.unit_price * (1 - self.discount / 100) * (1 + self.tax / 100)
        super().save(*args, **kwargs)

class CreditNotePaymentRefund(models.Model):
    credit_note = models.OneToOneField(CreditNote, on_delete=models.CASCADE, related_name='payment_refund')
    amount_paid_by_customer = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    balance_due_by_customer = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    invoice_return_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, editable=False)
    balance_to_refund = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, editable=False)
    refund_mode = models.CharField(max_length=20, choices=[('None', 'None'), ('Refund', 'Refund'), ('Adjust', 'Adjust'), ('Refund & Adjust', 'Refund & Adjust')], default='None')
    refund_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, editable=False)
    refund_date = models.DateField(blank=True, null=True, editable=False)
    adjusted_invoice_reference = models.CharField(max_length=100, blank=True, editable=False)

    def save(self, *args, **kwargs):
        credit_note = self.credit_note
        self.balance_due_by_customer = credit_note.invoice_total - self.amount_paid_by_customer
        if credit_note.invoice_reference:
            self.invoice_return_amount = sum(item.total for item in credit_note.items.all())  # Simplified
            self.balance_to_refund = self.invoice_return_amount - self.refund_paid
        super().save(*args, **kwargs)
class CreditNoteHistory(models.Model):
    credit_note = models.ForeignKey(CreditNote, on_delete=models.CASCADE)
    action = models.CharField(max_length=100)
    performed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)

   

class DebitNoteAttachment(models.Model):
    debit_note = models.ForeignKey('DebitNote', on_delete=models.CASCADE, related_name='attachments')
    file = models.FileField(upload_to='debit_note_attachments/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
class DebitNoteHistory(models.Model):
    debit_note = models.ForeignKey('DebitNote',on_delete=models.CASCADE,related_name='history')
    action = models.CharField(max_length=150)
    performed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)


class DebitNoteRemark(models.Model):
    debit_note = models.ForeignKey('DebitNote', on_delete=models.CASCADE, related_name='remarks')
    text = models.TextField()
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    timestamp = models.DateTimeField(default=timezone.now)

class DebitNote(models.Model):
    DEBIT_NOTE_ID = models.CharField(max_length=20, unique=True, editable=False, default=generate_debit_note_id)
    debit_note_date = models.DateField(default=timezone.now)
    po_reference = models.ForeignKey(PurchaseOrder, on_delete=models.SET_NULL, null=True, blank=True)
    created_by = models.ForeignKey(Candidate, on_delete=models.SET_NULL, null=True, limit_choices_to={'department__department_name__icontains': 'sales'})
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True)
    currency = models.CharField(max_length=3, choices=[('USD', 'USD'), ('EUR', 'EUR'), ('INR', 'INR'), ('GBP', 'GBP'), ('SGD', 'SGD')], default='INR')
    supplier = models.ForeignKey(Supplier, on_delete=models.SET_NULL, null=True)
    # Removed supplier_id since it clashes with supplier
    po_date = models.DateField(blank=True, null=True)
    due_date = models.DateField(blank=True, null=True)
    payment_terms = models.CharField(max_length=20, choices=[('Net 30', 'Net 30'), ('Net 45', 'Net 45'), ('Net 90', 'Net 90'), ('Credit', 'Credit'), ('Advance', 'Advance'), ('Partial Advance', 'Partial Advance'), ('On Delivery (COD)', 'On Delivery (COD)'), ('Upon Invoice', 'Upon Invoice')], default='Net 30')
    inco_terms = models.CharField(max_length=30, choices=[('FOB', 'FOB (Free On Board)'), ('CIF', 'CIF (Cost, Insurance & Freight)'), ('EXW', 'EXW (Ex Works)'), ('DDP', 'DDP (Delivered Duty Paid)'), ('DAP', 'DAP (Delivered at Place)'), ('FCA', 'FCA (Free Carrier)'), ('CFR', 'CFR (Cost and Freight)')], default='FOB')
    payment_status = models.CharField(max_length=20, choices=[('Paid', 'Paid'), ('Partial', 'Partial'), ('Unpaid', 'Unpaid')], default='Unpaid')
    credit_limit = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    purchase_total = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    STATUS_CHOICES = [
        ('Draft', 'Draft'),
        ('Submitted', 'Submitted'),
        ('Settled', 'Settled'),
        ('Cancelled', 'Cancelled'),
    ]
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Draft'
    )
    is_emailed = models.BooleanField(default=False)
    is_pdf_generated = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)


    def update_total(self):
       self.total = sum(item.total for item in self.items.all())
       self.save()

class DebitNoteItem(models.Model):
    debit_note = models.ForeignKey(DebitNote, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True)
    returned_qty = models.IntegerField(default=0)
    uom = models.CharField(max_length=50, blank=True)
    return_reason = models.TextField(blank=True)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    tax = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    discount = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    def save(self, *args, **kwargs):
        if self.product:
            self.uom = self.product.uom or ''
            self.unit_price = self.product.unit_price or 0.00
            self.tax = getattr(self.product,"gst",0)or 0.0
            self.discount = self.product.discount or 0.00

        # Calculate line total
        self.total = (
        Decimal(self.returned_qty) *
        Decimal(self.unit_price) *
        (1 - Decimal(self.discount) / 100) *
        (1 + Decimal(self.tax) / 100)
    )

        super().save(*args, **kwargs)

        # Update parent debit note total
        if self.debit_note:
            self.debit_note.update_total()

class DebitNotePaymentRecover(models.Model):
    debit_note = models.OneToOneField(DebitNote, on_delete=models.CASCADE, related_name='payment_recover')
    amount_paid_to_vendor = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    balance_due_to_vendor = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    purchase_return_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, editable=False)
    balance_to_recover = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, editable=False)
    refund_mode = models.CharField(max_length=20, choices=[('None', 'None'), ('Refund', 'Refund'), ('Adjust', 'Adjust'), ('Refund & Adjust', 'Refund & Adjust')], default='None')
    refund_received = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, editable=False)
    refund_date = models.DateField(blank=True, null=True, editable=False)
    adjusted_invoice_reference = models.CharField(max_length=100, blank=True, editable=False)

    def save(self, *args, **kwargs):
        debit_note = self.debit_note
        self.balance_due_to_vendor = debit_note.purchase_total - self.amount_paid_to_vendor
        if debit_note.po_reference:
            self.purchase_return_amount = sum(item.total for item in debit_note.items.all())  # Simplified
            self.balance_to_recover = self.purchase_return_amount - self.refund_received
            if self.refund_mode in ['Refund', 'Refund & Adjust'] and self.purchase_return_amount > 0:
                self.editable = True
            else:
                self.editable = False
        super().save(*args, **kwargs)

class PurchaseBill(models.Model):
    bill_no = models.CharField(max_length=50, unique=True)
    vendor_invoice_number = models.CharField(max_length=100, blank=True, null=True)
    vendor_invoice_date = models.DateField(blank=True, null=True)
    invoice_received_date = models.DateField(blank=True, null=True)
    bill_date = models.DateField(default=timezone.now)
    due_date = models.DateField(blank=True, null=True)

    related_po = models.ForeignKey(
        PurchaseOrder, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='purchase_bills'
    )
    linked_po_status = models.CharField(
        max_length=50,
        blank=True, null=True,
        help_text="Auto / Manual / Linked to PO #"
    )

    purchase_type = models.CharField(
        max_length=20,
        choices=[('Custom', 'Custom'), ('Goods', 'Goods'),
                 ('Services', 'Services'), ('Assets', 'Assets')],
        blank=True, null=True
    )

    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="purchase_bills"
    )
    approved_status = models.CharField(
        max_length=30,
        choices=[('Pending', 'Pending'), ('Approved', 'Approved')],
        default='Pending'
    )

    bill_description = models.TextField(blank=True, null=True)

    # Supplier Section
    supplier = models.ForeignKey(
        Supplier, on_delete=models.CASCADE,
        related_name='finance_purchasebills'
    )
    payment_term = models.CharField(max_length=50, blank=True, null=True)
    currency = models.CharField(max_length=10, default="INR")
    tax_identification_no = models.CharField(max_length=100, blank=True, null=True)
    contact_person = models.CharField(max_length=100, blank=True, null=True)
    supplier_email = models.EmailField(blank=True, null=True)
    supplier_address = models.TextField(blank=True, null=True)

    # Reference docs
    purchase_order_number = models.CharField(max_length=100, blank=True, null=True)
    grn_number = models.CharField(max_length=100, blank=True, null=True)
    document_verification_status = models.CharField(
        max_length=20,
        choices=[
            ('Pending', 'Pending'),
            ('Verified', 'Verified'),
            ('Rejected', 'Rejected')
        ],
        default='Pending'
    )

    document_type = models.CharField(
        max_length=50,
        blank=True, null=True,
        help_text="Invoice / PO / GRN / Contract"
    )

    # Financial section
    invoice_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    payment_date = models.DateField(blank=True, null=True)
    

    # Existing fields
    status = models.CharField(
        max_length=20,
        choices=[('Draft', 'Draft'),
                 ('Submitted', 'Submitted'),
                 ('Cancelled', 'Cancelled'),
                 ('Approved', 'Approved')],
        default='Draft'
    )

    payment_status = models.CharField(
        max_length=20,
        choices=[('Pending', 'Pending'),
                 ('Paid', 'Paid'),
                 ('Unpaid', 'Unpaid')],
        default='Pending'
    )
    created_source = models.CharField(
        max_length=20,
        choices=[
            ("System", "System"),
            ("Manual", "Manual")
        ],
        default="Manual"
    )

    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL,
        null=True, related_name='finance_created_bills'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def update_total(self):
        self.total_amount = sum(item.total for item in self.items.all())
        self.save()

    def __str__(self):
        return self.bill_no
class PurchaseBillItem(models.Model):
    purchase_bill = models.ForeignKey(PurchaseBill, on_delete=models.CASCADE, related_name="items")
    bill_id = models.CharField(max_length=50, blank=True, null=True)
    item_code = models.CharField(max_length=50, blank=True, null=True)
    uom = models.CharField(max_length=20, blank=True, null=True)

    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, related_name='finance_purchasebill_items')
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tax = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    def save(self, *args, **kwargs):
        subtotal = self.quantity * self.unit_price
        discount_amount = subtotal * (self.discount / 100)
        tax_amount = subtotal * (self.tax / 100)
        self.total = subtotal - discount_amount + tax_amount

        super().save(*args, **kwargs)
        self.purchase_bill.update_total()
    def __str__(self):
        return f"{self.purchase_bill.bill_no} - {self.product}"
class PurchaseBillHistory(models.Model):
    purchase_bill = models.ForeignKey(PurchaseBill, on_delete=models.CASCADE, related_name="history")
    action = models.CharField(max_length=200)
    timestamp = models.DateTimeField(auto_now_add=True)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    def __str__(self):
        return f"{self.purchase_bill.bill_no} - {self.action}"

class PurchaseBillComment(models.Model):
    purchase_bill = models.ForeignKey(
        PurchaseBill, on_delete=models.CASCADE, related_name="comments"
    )
    comment = models.TextField()
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='finance_purchasebill_comments'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Comment on {self.purchase_bill.bill_no}"

class PurchaseBillAttachment(models.Model):
    purchase_bill = models.ForeignKey(
        PurchaseBill, on_delete=models.CASCADE, related_name="attachments"
    )
    file = models.FileField(upload_to="purchase_bill_attachments/")
    uploaded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='finance_purchasebill_attachments'
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Attachment for {self.purchase_bill.bill_no}"
    

from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator
from masters.models import Department
from crm.models import SalesOrder
import json

class ExpenseType(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class PettyCashVoucher(models.Model):
    voucher_no = models.CharField(max_length=20, unique=True, editable=False)
    transaction_id = models.CharField(max_length=50, blank=True, null=True)
    voucher_date = models.DateField(default=timezone.now)

    employee_id = models.CharField(max_length=50)
    requested_by = models.CharField(max_length=100)
    sales_order_reference = models.ForeignKey(
        SalesOrder, on_delete=models.SET_NULL, null=True, blank=True
    )
    expense_type = models.ForeignKey(
        ExpenseType, on_delete=models.SET_NULL, null=True, related_name="voucher_expenses"
    )
    description = models.TextField(blank=True, null=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    department = models.ForeignKey(
        Department, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="voucher_departments"
    )

    PAYMENT_CHOICES = [
        ('cash', 'Cash'),
        ('cheque', 'Cheque'),
        ('bank', 'Bank transfer/NEFT/RTGS'),
        ('dd', 'Demand Draft (DD)'),
    ]
    payment_mode = models.CharField(max_length=20, choices=PAYMENT_CHOICES)
    approved_by = models.CharField(max_length=100, blank=True, null=True)

    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('sent_back', 'Sent Back'),
        ('paid', 'Paid'),
        ('cancelled', 'Cancelled'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    reimbursement_date = models.DateField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Voucher number generate only ONCE
    def save(self, *args, **kwargs):
        if not self.pk:  # new record
            year = timezone.now().year
            prefix = f"PCV-{year}-"

            last = PettyCashVoucher.objects.filter(
                voucher_no__startswith=prefix
            ).order_by("id").last()

            next_no = 1
            if last:
                next_no = int(last.voucher_no.split("-")[-1]) + 1

            self.voucher_no = f"{prefix}{next_no:03d}"
        else:
            # Update existing voucher → create revision
            self.create_revision()

        super().save(*args, **kwargs)

    def create_revision(self):
        """Create snapshot revision before updating"""
        snapshot = {
            "voucher_no": self.voucher_no,
            "transaction_id": self.transaction_id,
            "voucher_date": str(self.voucher_date),
            "employee_id": self.employee_id,
            "requested_by": self.requested_by,
            "sales_order_reference": self.sales_order_reference.id if self.sales_order_reference else None,
            "expense_type": self.expense_type.id if self.expense_type else None,
            "description": self.description,
            "amount": str(self.amount),
            "department": self.department.id if self.department else None,
            "payment_mode": self.payment_mode,
            "approved_by": self.approved_by,
            "status": self.status,
            "reimbursement_date": str(self.reimbursement_date) if self.reimbursement_date else None
        }
        revision_number = self.revisions.count() + 1
        PettyCashVoucherRevision.objects.create(
            original_voucher=self,
            revision_number=revision_number,
            voucher_snapshot=snapshot,
            changed_by=self.requested_by
        )

    def __str__(self):
        return self.voucher_no


class PettyCashLineItem(models.Model):
    voucher = models.ForeignKey(
        PettyCashVoucher,
        on_delete=models.CASCADE,
        related_name="line_items"
    )
    line_no = models.PositiveIntegerField(default=1)
    expense_type = models.CharField(max_length=100)
    description = models.CharField(max_length=255)
    date = models.DateField()
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True)
    remarks = models.CharField(max_length=255, blank=True, null=True)
    voucher_number = models.CharField(max_length=20, blank=True)

    ACTION_CHOICES = [
        ('view', 'View'),
        ('edit', 'Edit'),
        ('delete', 'Delete'),
        ('remove', 'Remove'),
    ]
    action = models.CharField(max_length=20, choices=ACTION_CHOICES, default="view")

    def save(self, *args, **kwargs):
        if self.voucher and not self.voucher_number:
            self.voucher_number = self.voucher.voucher_no
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.expense_type} - {self.amount}"


class VoucherComment(models.Model):
    voucher = models.ForeignKey(PettyCashVoucher, on_delete=models.CASCADE, related_name="comments")
    comment = models.TextField()
    commented_by = models.CharField(max_length=100)
    timestamp = models.DateTimeField(auto_now_add=True)

    ACTION_CHOICES = [
        ('draft', 'Saved as Draft'),
        ('submitted', 'Submitted'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('sent_back', 'Sent Back'),
        ('paid', 'Marked as Paid'),
        ('cancelled', 'Cancelled'),
    ]
    action = models.CharField(max_length=50, choices=ACTION_CHOICES, blank=True, null=True)

    def __str__(self):
        return f"{self.voucher.voucher_no} - {self.commented_by}"


class VoucherHistory(models.Model):
    voucher = models.ForeignKey(PettyCashVoucher, on_delete=models.CASCADE, related_name="history")
    changed_by = models.CharField(max_length=100)
    timestamp = models.DateTimeField(auto_now_add=True)
    field_name = models.CharField(max_length=100)
    old_value = models.TextField(blank=True, null=True)
    new_value = models.TextField(blank=True, null=True)

    ACTION_CHOICES = [
        ('create', 'Created'),
        ('update', 'Updated'),
        ('status', 'Status Changed'),
        ('approve', 'Approved'),
        ('reject', 'Rejected'),
        ('sent_back', 'Sent Back'),
        ('paid', 'Paid'),
        ('cancel', 'Cancelled'),
    ]
    action = models.CharField(max_length=50, choices=ACTION_CHOICES, blank=True, null=True)

    def __str__(self):
        return f"History - {self.voucher.voucher_no}"


class VoucherAttachment(models.Model):
    voucher = models.ForeignKey(PettyCashVoucher, on_delete=models.CASCADE, related_name="attachments")
    file = models.FileField(upload_to="pettycash/")
    uploaded_by = models.CharField(max_length=100)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.file.name


 
class PettyCashVoucherRevision(models.Model):
    original_voucher = models.ForeignKey(
        PettyCashVoucher, on_delete=models.CASCADE, related_name="revisions"
    )
    revision_number = models.PositiveIntegerField()
    voucher_snapshot = models.JSONField()  # snapshot of full voucher
    created_at = models.DateTimeField(auto_now_add=True)
    changed_by = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.original_voucher.voucher_no} - Rev {self.revision_number}"
    
# pettycash Payment & Approval page

from django.db import models
from django.utils import timezone
from .models import PettyCashVoucher

class PettyCashPayment(models.Model):
    voucher = models.OneToOneField(
        PettyCashVoucher, 
        on_delete=models.CASCADE, 
        related_name="payment"
    )

    payment_mode = models.CharField(
        max_length=20, 
        choices=PettyCashVoucher.PAYMENT_CHOICES, 
        default="cash"
    )
    approved_by = models.CharField(max_length=100, blank=True, null=True)
    status = models.CharField(
        max_length=20, 
        choices=PettyCashVoucher.STATUS_CHOICES, 
        default="draft"
    )
    reimbursement_date = models.DateField(blank=True, null=True)

    transaction_id = models.CharField(max_length=100, blank=True, null=True)
    processed_by = models.CharField(max_length=100, blank=True, null=True)
    payment_date = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Payment for {self.voucher.voucher_no}"


class PaymentLineItem(models.Model):
    voucher = models.ForeignKey(
        PettyCashVoucher, 
        on_delete=models.CASCADE, 
        related_name="payment_line_items"
    )
    line_no = models.PositiveIntegerField(default=1)
    bill_id = models.CharField(max_length=50)
    item_code = models.CharField(max_length=50)
    item_name = models.CharField(max_length=255)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    uom = models.CharField(max_length=20)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    tax = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2)

    ACTION_CHOICES = [
        ('view','View'),
        ('edit','Edit'),
        ('delete','Delete'),
        ('remove','Remove'),
    ]
    action = models.CharField(max_length=20, choices=ACTION_CHOICES, default="view")

    def __str__(self):
        return f"{self.line_no}-{self.item_code}-{self.total}"


class PaymentAttachment(models.Model):
    payment = models.ForeignKey(
        PettyCashPayment, 
        on_delete=models.CASCADE, 
        related_name="attachments"
    )
    file = models.FileField(upload_to="pettycash/payment/")
    uploaded_by = models.CharField(max_length=100)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.file.name


class PaymentComment(models.Model):
    payment = models.ForeignKey(
        PettyCashPayment, 
        on_delete=models.CASCADE, 
        related_name="comments"
    )
    comment = models.TextField()
    commented_by = models.CharField(max_length=100)
    timestamp = models.DateTimeField(auto_now_add=True)

    ACTION_CHOICES = [
        ('draft', 'Saved as Draft'),
        ('submitted', 'Submitted'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('sent_back', 'Sent Back'),
        ('paid', 'Marked as Paid'),
        ('cancelled', 'Cancelled'),
    ]
    action = models.CharField(max_length=50, choices=ACTION_CHOICES, blank=True, null=True)

    def __str__(self):
        return f"{self.payment.voucher.voucher_no} - {self.commented_by}"


class PaymentHistory(models.Model):
    payment = models.ForeignKey(
        PettyCashPayment, 
        on_delete=models.CASCADE, 
        related_name="history"
    )
    changed_by = models.CharField(max_length=100)
    timestamp = models.DateTimeField(auto_now_add=True)
    field_name = models.CharField(max_length=100)
    old_value = models.TextField(blank=True, null=True)
    new_value = models.TextField(blank=True, null=True)

    ACTION_CHOICES = [
        ('create', 'Created'),
        ('update', 'Updated'),
        ('status', 'Status Changed'),
        ('approve', 'Approved'),
        ('reject', 'Rejected'),
        ('sent_back', 'Sent Back'),
        ('paid', 'Paid'),
        ('cancel', 'Cancelled'),
    ]
    action = models.CharField(max_length=50, choices=ACTION_CHOICES, blank=True, null=True)

    def __str__(self):
        return f"History - {self.payment.voucher.voucher_no}"


# Ledger Posting Information Page

from django.db import models
from django.utils import timezone
from django.conf import settings

 

class Ledger(models.Model):
 
  
    voucher = models.ForeignKey(
        "finance.PettyCashVoucher",            
        on_delete=models.CASCADE,
        related_name="ledger_entries"          
    )

    ledger_date = models.DateField(default=timezone.now)

     
    debit_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    credit_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    # Status
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    ]
    ledger_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")

    POSTED_CHOICES = [
        ("posted", "Posted"),
        ("non_posted", "Non-Posted"),
    ]
    posted_status = models.CharField(max_length=20, choices=POSTED_CHOICES, default="non_posted")

    # Account details
    ledger_account_name = models.CharField(max_length=200)
    ledger_account_code = models.CharField(max_length=50)
    narration = models.TextField(blank=True, null=True)

    # Who posted
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ledger_postings"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Ledger Entry"
        verbose_name_plural = "Ledger Entries"
        ordering = ["-created_at"]
      
    def __str__(self):
        return f"{self.voucher.voucher_no} - {self.ledger_account_name} ({self.debit_amount or self.credit_amount})"
 
class LedgerLineItem(models.Model):
    ledger = models.ForeignKey(
        Ledger,
        on_delete=models.CASCADE,
        related_name="line_items"
    )

    ledger_date = models.DateField(default=timezone.now)
    ledger_account_name = models.CharField(max_length=200)
    ledger_account_code = models.CharField(max_length=50)

    debit = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    credit = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    description = models.TextField(blank=True, null=True)

    # Posted status per line
    posted_status = models.CharField(
        max_length=20,
        choices=[("posted", "Posted"), ("pending", "Pending"), ("rejected", "Rejected")],
        default="posted"
    )

    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    class Meta:
        verbose_name = "Ledger Line Item"
        ordering = ["id"]

    def __str__(self):
        return f"{self.ledger_account_code} | Dr: {self.debit} Cr: {self.credit}"

 
class LedgerHistory(models.Model):
    ledger = models.ForeignKey(Ledger, on_delete=models.CASCADE, related_name="history")
    old_status = models.CharField(max_length=20)
    new_status = models.CharField(max_length=20)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    changed_at = models.DateTimeField(auto_now_add=True)
    remarks = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.ledger.voucher.voucher_no} | {self.old_status} → {self.new_status}"


class LedgerComment(models.Model):
    ledger = models.ForeignKey(Ledger, on_delete=models.CASCADE, related_name="comments")
    comment = models.TextField()
    commented_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    commented_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Comment by {self.commented_by} on {self.ledger.voucher.voucher_no}"


class LedgerAttachment(models.Model):
    ledger = models.ForeignKey(Ledger, on_delete=models.CASCADE, related_name="attachments")
    file = models.FileField(upload_to="ledger_attachments/")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    def __str__(self):
        return f"Attachment - {self.ledger.voucher.voucher_no} ({self.file.name})"
    
