from django.urls import path
from .views import CreditNoteListView, CreditNoteDetailView, CreditNoteItemView, CreditNoteEmailView, DebitNoteListView, DebitNoteDetailView, DebitNoteItemView, DebitNotePDFView, DebitNoteEmailView
from .views import (CreditNotePDFView,PurchaseBillListCreateView,PurchaseBillDetailView,PurchaseBillAddCommentView,
    PurchaseBillCommentListView,
    PurchaseBillAddAttachmentView,
    PurchaseBillAttachmentListView,
    PurchaseBillHistoryListView,
    PurchaseBillAddHistoryView,PurchaseBillSubmitView,
    PurchaseBillApproveView,
    PurchaseBillCancelView)
from .views import PurchaseBillPDFView
from .views import (PettyCashVoucherListView,PettyCashVoucherDetailView,PettyCashLineItemView,VoucherCommentView,VoucherAttachmentView,VoucherHistoryListView,VoucherRevisionListView,
)
from .views import (
    PettyCashPaymentListCreateAPIView,
    PettyCashPaymentDetailAPIView,
    PaymentApprovalAPIView,
    PaymentAttachmentAddAPIView,
    PaymentCommentAddAPIView,
    PaymentHistoryAddAPIView
)
from .views import (
    LedgerListCreateAPIView,
    LedgerDetailAPIView,
    LedgerAddCommentAPIView,
    LedgerUploadAttachmentAPIView,
    LedgerApproveAPIView,
    LedgerRejectAPIView,

)

urlpatterns = [
    # CreditNote URLs
    path('credit-notes/', CreditNoteListView.as_view(), name='credit-note-list'),
    path('credit-notes/<int:pk>/', CreditNoteDetailView.as_view(), name='credit-note-detail'),
    path('credit-notes/<int:pk>/items/', CreditNoteItemView.as_view(), name='credit-note-items'),
    path('credit-notes/<int:pk>/email/', CreditNoteEmailView.as_view(), name='credit-note-email'),
    path("credit-notes/<int:pk>/pdf/", CreditNotePDFView.as_view(), name="credit_note_pdf"),


    # DebitNote URLs
    path('debit-notes/', DebitNoteListView.as_view(), name='debit-note-list'),
    path('debit-notes/<int:pk>/', DebitNoteDetailView.as_view(), name='debit-note-detail'),
    path('debit-notes/<int:pk>/items/', DebitNoteItemView.as_view(), name='debit-note-items'),
    path('debit-notes/<int:pk>/pdf/', DebitNotePDFView.as_view(), name='debit-note-pdf'),
    path('debit-notes/<int:pk>/email/', DebitNoteEmailView.as_view(), name='debit-note-email'),

    path("purchase-bills/", PurchaseBillListCreateView.as_view(), name="purchase-bill-list-create"),
     path("purchase-bills/<int:pk>/", PurchaseBillDetailView.as_view(), name="purchase-bill-detail"),

    path("purchase-bills/<int:pk>/comments/", PurchaseBillCommentListView.as_view(),name="purchase-bill-comment-list"),
   
    path("purchase-bills/<int:pk>/comments/add/", PurchaseBillAddCommentView.as_view(),name="purchase-bill-add-comment"),
    path("purchase-bills/<int:pk>/attachments/", PurchaseBillAttachmentListView.as_view(),name="purchase-bill-attachment-list"),
    path("purchase-bills/<int:pk>/attachments/add/", PurchaseBillAddAttachmentView.as_view(),name="purchase-bill-add-attachment"),
    path("purchase-bills/<int:pk>/history/", PurchaseBillHistoryListView.as_view(),name="purchase-bill-history-list"),
    path("purchase-bills/<int:pk>/history/add/", PurchaseBillAddHistoryView.as_view(),name="purchase-bill-add-history"),
    path('purchase-bills/<int:pk>/submit/', PurchaseBillSubmitView.as_view()),
    path('purchase-bills/<int:pk>/approve/', PurchaseBillApproveView.as_view()),
    path('purchase-bills/<int:pk>/cancel/', PurchaseBillCancelView.as_view()),
    path("purchase-bills/<int:pk>/pdf/", PurchaseBillPDFView, name="purchase-bill-pdf"),

    # Pettycash Vouchers & info

    path("vouchers/", PettyCashVoucherListView.as_view(), name="pettycash-list"),
    path("vouchers/<int:pk>/", PettyCashVoucherDetailView.as_view(), name="pettycash-detail"),
    path("vouchers/<int:pk>/line-items/", PettyCashLineItemView.as_view(), name="pettycash-lineitem"),
    path("vouchers/<int:pk>/comments/", VoucherCommentView.as_view(), name="pettycash-comments"),
    path("vouchers/<int:pk>/attachments/", VoucherAttachmentView.as_view(), name="pettycash-attachments"),
    path("vouchers/<int:pk>/history/", VoucherHistoryListView.as_view(), name="pettycash-history"),
    path("vouchers/<int:pk>/revisions/", VoucherRevisionListView.as_view(), name="pettycash-revisions"),

 # Pettycash Payment & Approval
     
    path('payments/', PettyCashPaymentListCreateAPIView.as_view(), name='payment-list-create'),
    path('payments/<int:pk>/', PettyCashPaymentDetailAPIView.as_view(), name='payment-detail'),
    path('payments/<int:pk>/approval/', PaymentApprovalAPIView.as_view(), name='payment-approval'),
    path('payments/<int:pk>/attachments/', PaymentAttachmentAddAPIView.as_view(), name='payment-attachment-add'),
    path('payments/<int:pk>/comments/', PaymentCommentAddAPIView.as_view(), name='payment-comment-add'),
    path('payments/<int:pk>/history/', PaymentHistoryAddAPIView.as_view(), name='payment-history-add'),



# Ledger Posting Information Page

    path('ledgers/', LedgerListCreateAPIView.as_view(), name='ledger-list-create'),
    path('ledgers/<int:pk>/', LedgerDetailAPIView.as_view(), name='ledger-detail'),
    path('ledgers/<int:pk>/add-comment/', LedgerAddCommentAPIView.as_view(), name='ledger-add-comment'),
    path('ledgers/<int:pk>/upload-attachment/', LedgerUploadAttachmentAPIView.as_view(), name='ledger-upload'),
    path('ledgers/<int:pk>/approve/', LedgerApproveAPIView.as_view(), name='ledger-approve'),
    path('ledgers/<int:pk>/reject/', LedgerRejectAPIView.as_view(), name='ledger-reject'),
    
]