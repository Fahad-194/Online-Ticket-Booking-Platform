from django.contrib import admin
from .models import (UserProfile, TravelExperience, TravelMedia, Reaction, Comment, 
                     CommentReply, CommentReaction, Notification, TravelAlert, Offer, UserSettings)


class UserProfileAdmin(admin.ModelAdmin):
    # List of fields to display in the admin list view
    list_display = (
    'user', 'full_name', 'bio', 'phone_number', 'address', 'profession', 'journey_choice', 'profile_picture')

    # Fields to be used for searching in the admin
    search_fields = ('user__username', 'full_name', 'bio', 'phone_number', 'profession')

    # Add filters for fields like journey_choice
    list_filter = ('journey_choice', 'profession')

    # Make fields editable directly in the list view
    list_editable = ('full_name', 'bio', 'phone_number', 'address', 'profession', 'journey_choice')


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'notification_type', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read', 'created_at')
    search_fields = ('title', 'message', 'user__username')
    list_editable = ('is_read',)


@admin.register(TravelAlert)
class TravelAlertAdmin(admin.ModelAdmin):
    list_display = ('title', 'alert_type', 'severity', 'location', 'is_active', 'created_at')
    list_filter = ('alert_type', 'severity', 'is_active', 'created_at')
    search_fields = ('title', 'description', 'location')
    list_editable = ('is_active',)


@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    list_display = ('title', 'offer_type', 'promo_code', 'discount_percentage', 'is_active', 'valid_until')
    list_filter = ('offer_type', 'is_active', 'created_at')
    search_fields = ('title', 'promo_code', 'description')
    list_editable = ('is_active',)


@admin.register(UserSettings)
class UserSettingsAdmin(admin.ModelAdmin):
    list_display = ('user', 'language', 'region', 'email_notifications', 'sms_notifications')
    list_filter = ('language', 'region', 'email_notifications')
    search_fields = ('user__username',)


# Register UserProfile model with the admin
admin.site.register(UserProfile, UserProfileAdmin)
admin.site.register(TravelExperience)
admin.site.register(TravelMedia)
admin.site.register(Reaction)
admin.site.register(Comment)
admin.site.register(CommentReply)
admin.site.register(CommentReaction)
