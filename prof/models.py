from django.conf import settings
from django.db import models
from Main.models import CustomUser

class UserProfile(models.Model):
    JOURNEY_CHOICES = [
        ('Bus', 'Bus'),
        ('Air', 'Air'),
        ('Launch', 'Launch'),
        ('Train', 'Train'),
        # Add more choices as needed
    ]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    profile_picture = models.ImageField(upload_to='profile_pics/', default='prof_logo.jpg')
    full_name = models.CharField(max_length=100, blank=True)
    bio = models.TextField(blank=True)
    phone_number = models.CharField(max_length=15, blank=True)
    address = models.CharField(max_length=255, blank=True)
    profession = models.CharField(max_length=100, blank=True)
    journey_choice = models.CharField(max_length=20, choices=JOURNEY_CHOICES, blank=True)

    def __str__(self):
        return self.user.username

class TravelExperience(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="travel_experiences")
    title = models.CharField(max_length=255)
    description = models.TextField()
    photo = models.ImageField(upload_to='travel_photos/', blank=True, null=True)
    video = models.FileField(upload_to='travel_videos/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

    @property
    def like_count(self):
        return self.reactions.filter(reaction_type="like").count()

    @property
    def dislike_count(self):
        return self.reactions.filter(reaction_type="dislike").count()


class Reaction(models.Model):
    REACTION_CHOICES = [
        ("like", "Like"),
        ("dislike", "Dislike"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    experience = models.ForeignKey(TravelExperience, on_delete=models.CASCADE, related_name="reactions")
    reaction_type = models.CharField(max_length=10, choices=REACTION_CHOICES)

    def __str__(self):
        return f"{self.user} - {self.reaction_type} on {self.experience.title}"


class Comment(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    experience = models.ForeignKey(TravelExperience, on_delete=models.CASCADE, related_name="comments")
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} on {self.experience.title}"
    
    @property
    def like_count(self):
        return self.comment_reactions.filter(reaction_type="like").count()

    @property
    def dislike_count(self):
        return self.comment_reactions.filter(reaction_type="dislike").count()


class CommentReply(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    comment = models.ForeignKey(Comment, on_delete=models.CASCADE, related_name="replies")
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} replied to {self.comment.user}'s comment"
    
    class Meta:
        ordering = ['created_at']


class CommentReaction(models.Model):
    REACTION_CHOICES = [
        ("like", "Like"),
        ("dislike", "Dislike"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    comment = models.ForeignKey(Comment, on_delete=models.CASCADE, related_name="comment_reactions")
    reaction_type = models.CharField(max_length=10, choices=REACTION_CHOICES)

    class Meta:
        unique_together = ('user', 'comment')

    def __str__(self):
        return f"{self.user} - {self.reaction_type} on comment"


class TravelMedia(models.Model):
    MEDIA_TYPE_CHOICES = [
        ('photo', 'Photo'),
        ('video', 'Video'),
    ]
    
    experience = models.ForeignKey(TravelExperience, on_delete=models.CASCADE, related_name='media_files')
    media_type = models.CharField(max_length=10, choices=MEDIA_TYPE_CHOICES)
    file = models.FileField(upload_to='travel_media/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.media_type} for {self.experience.title}"
    
    class Meta:
        ordering = ['uploaded_at']


class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('booking', 'Booking Update'),
        ('offer', 'Special Offer'),
        ('alert', 'Travel Alert'),
        ('system', 'System Notification'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.title} - {self.user.username}"
    
    class Meta:
        ordering = ['-created_at']


class TravelAlert(models.Model):
    ALERT_TYPES = [
        ('weather', 'Weather Alert'),
        ('security', 'Security Alert'),
        ('delay', 'Delay/Cancellation'),
        ('general', 'General Alert'),
    ]
    
    SEVERITY_LEVELS = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    alert_type = models.CharField(max_length=20, choices=ALERT_TYPES)
    severity = models.CharField(max_length=20, choices=SEVERITY_LEVELS)
    title = models.CharField(max_length=200)
    description = models.TextField()
    location = models.CharField(max_length=200)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"{self.title} - {self.location}"
    
    class Meta:
        ordering = ['-created_at']


class Offer(models.Model):
    OFFER_TYPES = [
        ('discount', 'Discount'),
        ('cashback', 'Cashback'),
        ('special', 'Special Offer'),
    ]
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    offer_type = models.CharField(max_length=20, choices=OFFER_TYPES)
    discount_percentage = models.IntegerField(null=True, blank=True)
    promo_code = models.CharField(max_length=50, unique=True)
    image = models.ImageField(upload_to='offers/', null=True, blank=True)
    is_active = models.BooleanField(default=True)
    valid_from = models.DateTimeField()
    valid_until = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.title
    
    class Meta:
        ordering = ['-created_at']


class UserSettings(models.Model):
    LANGUAGE_CHOICES = [
        ('en', 'English'),
        ('bn', 'Bengali'),
        ('hi', 'Hindi'),
    ]
    
    REGION_CHOICES = [
        ('BD', 'Bangladesh'),
        ('IN', 'India'),
        ('PK', 'Pakistan'),
    ]
    
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='settings')
    language = models.CharField(max_length=10, choices=LANGUAGE_CHOICES, default='en')
    region = models.CharField(max_length=10, choices=REGION_CHOICES, default='BD')
    email_notifications = models.BooleanField(default=True)
    sms_notifications = models.BooleanField(default=False)
    booking_alerts = models.BooleanField(default=True)
    promotional_emails = models.BooleanField(default=True)
    
    def __str__(self):
        return f"Settings for {self.user.username}"