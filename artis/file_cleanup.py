import logging

from django.db import transaction
from django.db.models.signals import post_delete, post_save, pre_save

logger = logging.getLogger(__name__)


def _remove_after_commit(storage, name):
    """Delete a stored file only once the database change has been committed."""
    def run():
        try:
            storage.delete(name)
        except Exception:
            logger.warning('Could not delete %s from storage', name, exc_info=True)
    transaction.on_commit(run)


def delete_files_with(model, field_name):
    """Remove a model's stored file when the row is deleted or the file is replaced."""
    attr = '_old_%s_name' % field_name

    def remember_old(sender, instance, **kwargs):
        update_fields = kwargs.get('update_fields')
        old = None
        if instance.pk and (update_fields is None or field_name in update_fields):
            old = (
                sender.objects.filter(pk=instance.pk)
                .values_list(field_name, flat=True)
                .first()
            )
        setattr(instance, attr, old)

    def drop_replaced(sender, instance, **kwargs):
        old = getattr(instance, attr, None)
        current = getattr(instance, field_name)
        if old and old != (current.name if current else None):
            _remove_after_commit(current.storage, old)

    def drop_deleted(sender, instance, **kwargs):
        current = getattr(instance, field_name)
        if current and current.name:
            _remove_after_commit(current.storage, current.name)

    uid = '%s.%s' % (model._meta.label_lower, field_name)
    pre_save.connect(remember_old, sender=model, weak=False, dispatch_uid=uid + '.pre')
    post_save.connect(drop_replaced, sender=model, weak=False, dispatch_uid=uid + '.post')
    post_delete.connect(drop_deleted, sender=model, weak=False, dispatch_uid=uid + '.del')