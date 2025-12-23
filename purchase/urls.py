from django.urls import path
from .views import generate_purchase_order_pdf
from .views import generate_stock_receipt_pdf
from .views import generate_stock_return_pdf

from .views import (
    PurchaseOrderListView,
    PurchaseOrderDetailView,
    PurchaseOrderItemView,
    PurchaseOrderHistoryView,
    PurchaseOrderCommentView,
    PurchaseOrderEmailView,
    StockReceiptListView,
    StockReceiptDetailView,
    StockReceiptItemView,
    SerialNumberListView,
    BatchNumberListView,
    StockReceiptPDFView,
    StockReceiptEmailView,
    StockReturnListView,
    StockReturnDetailView,
    StockReturnItemView,
    SerialNumberReturnListView,
    StockReturnEmailView
)

urlpatterns = [
    # Purchase Orders
    path('purchase-orders/', PurchaseOrderListView.as_view(), name='purchase-order-list'),
    path('purchase-orders/<int:pk>/', PurchaseOrderDetailView.as_view(), name='purchase-order-detail'),
    path('purchase-orders/<int:pk>/items/', PurchaseOrderItemView.as_view(), name='purchase-order-items'),
    path('purchase-orders/<int:pk>/history/', PurchaseOrderHistoryView.as_view(), name='purchase-order-history'),
    path('purchase-orders/<int:pk>/comments/', PurchaseOrderCommentView.as_view(), name='purchase-order-comments'),
    path('purchase-orders/<int:pk>/email/', PurchaseOrderEmailView.as_view(), name='purchase-order-email'),
    path('purchase_orders/<int:po_id>/pdf/', generate_purchase_order_pdf, name='purchase_order_pdf'),
    # Stock Receipts
    path('stock-receipts/', StockReceiptListView.as_view(), name='stock-receipt-list'),
    path('stock-receipts/<int:pk>/', StockReceiptDetailView.as_view(), name='stock-receipt-detail'),
    path('stock-receipts/<int:pk>/items/', StockReceiptItemView.as_view(), name='stock-receipt-items'),
    path('stock-receipts/<int:pk>/items/<int:item_pk>/serial-numbers/', SerialNumberListView.as_view(), name='serial-number-list'),
    path('stock-receipts/<int:pk>/items/<int:item_pk>/batch-numbers/', BatchNumberListView.as_view(), name='batch-number-list'),
    path('stock-receipts/<int:pk>/email/', StockReceiptEmailView.as_view(), name='stock-receipt-email'),
    path('stock_receipts/<int:receipt_id>/pdf/', generate_stock_receipt_pdf, name='stock-receipt-pdf-new'),  
    # Stock Returns
    path('stock-returns/', StockReturnListView.as_view(), name='stock-return-list'),
    path('stock-returns/<int:pk>/', StockReturnDetailView.as_view(), name='stock-return-detail'),
    path('stock-returns/<int:pk>/items/', StockReturnItemView.as_view(), name='stock-return-items'),
    path('stock-returns/<int:pk>/items/<int:item_pk>/serial-numbers/', SerialNumberReturnListView.as_view(), name='serial-return-list'),
    path('stock-returns/<int:pk>/email/', StockReturnEmailView.as_view(), name='stock-return-email'),
    path('stock_returns/<int:return_id>/pdf/', generate_stock_return_pdf, name='stock_return_pdf'),
]


