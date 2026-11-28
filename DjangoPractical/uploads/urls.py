from django.urls import path

from .views import AttachmentComplete, AttachmentCreate, AttachmentDownload

urlpatterns = [
    path("posts/<int:post_id>/attachments/", AttachmentCreate.as_view(), name="attachment-create"),
    path("attachments/<uuid:attachment_id>/complete/", AttachmentComplete.as_view(),
         name="attachment-complete"),
    path("attachments/<uuid:attachment_id>/download/", AttachmentDownload.as_view(),
         name="attachment-download"),
]
