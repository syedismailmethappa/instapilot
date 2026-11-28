from django.urls import path

from .views import AccountDeleteView, AccountListView, CallbackView, ConnectView

urlpatterns = [
    path("connect/", ConnectView.as_view(), name="instagram_connect"),
    path("callback/", CallbackView.as_view(), name="instagram_callback"),
    path("accounts/", AccountListView.as_view(), name="instagram_accounts"),
    path("accounts/<uuid:account_id>/", AccountDeleteView.as_view(), name="instagram_account_delete"),
]
