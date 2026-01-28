from django.contrib import admin
from .models import StockMovement, MovementLog


class MovementLogInline(admin.TabularInline):
    model = MovementLog
    extra = 0
    readonly_fields = ['action', 'performed_by', 'timestamp', 'notes']
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ['movement_id', 'item', 'from_location', 'to_location',
                    'quantity', 'status', 'requested_at', 'is_locked']
    list_filter = ['status', 'delivery_method', 'condition_on_arrival',
                   'is_flagged', 'is_locked', 'requested_at']
    search_fields = ['movement_id', 'item__name', 'from_location__name',
                     'to_location__name', 'delivery_note_number']
    readonly_fields = ['movement_id', 'is_locked', 'completed_at',
                       'created_at', 'updated_at']
    autocomplete_fields = ['item', 'from_location', 'to_location',
                           'requested_by', 'approved_by', 'dispatched_by',
                           'delivered_by', 'received_by', 'flagged_by']
    inlines = [MovementLogInline]

    fieldsets = (
        ('Movement Information', {
            'fields': ('company', 'movement_id', 'item', 'quantity', 'status')
        }),
        ('Locations', {
            'fields': ('from_location', 'to_location')
        }),
        ('Request (Step 1)', {
            'fields': ('requested_by', 'requested_at', 'request_reason')
        }),
        ('Approval (Step 2)', {
            'fields': ('approved_by', 'approved_at', 'approval_notes'),
            'classes': ('collapse',)
        }),
        ('Dispatch (Step 3)', {
            'fields': ('dispatched_by', 'dispatched_at', 'delivery_method'),
            'classes': ('collapse',)
        }),
        ('Delivery (Step 4)', {
            'fields': ('delivered_by', 'delivered_at', 'delivery_signature',
                       'delivery_photo', 'delivery_note_number'),
            'classes': ('collapse',)
        }),
        ('Receiving (Step 5)', {
            'fields': ('received_by', 'received_at', 'received_quantity',
                       'condition_on_arrival', 'receiving_notes'),
            'classes': ('collapse',)
        }),
        ('Flags & Issues', {
            'fields': ('is_flagged', 'flag_reason', 'flagged_by', 'flagged_at'),
            'classes': ('collapse',)
        }),
        ('Audit Trail', {
            'fields': ('is_locked', 'completed_at', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_readonly_fields(self, request, obj=None):
        """Lock all fields if movement is locked"""
        readonly = list(self.readonly_fields)
        if obj and obj.is_locked:
            return [f.name for f in self.model._meta.fields]
        return readonly


@admin.register(MovementLog)
class MovementLogAdmin(admin.ModelAdmin):
    list_display = ['movement', 'action', 'performed_by', 'timestamp']
    list_filter = ['action', 'timestamp']
    search_fields = ['movement__movement_id', 'action', 'notes']
    readonly_fields = ['movement', 'action', 'performed_by', 'timestamp',
                       'notes', 'data_snapshot']

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
