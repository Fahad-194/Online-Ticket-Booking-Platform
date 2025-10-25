from django.shortcuts import render, redirect,get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import UserProfile
from .forms import UserUpdateForm, ProfileUpdateForm
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from django.contrib import messages
from .forms import UserUpdateForm, ProfileUpdateForm
from .forms import TravelExperienceForm
from .models import TravelExperience, Reaction, Comment, TravelMedia, CommentReply, CommentReaction, Notification, TravelAlert, Offer, UserSettings
from django.http import JsonResponse
from django.contrib.auth import logout

# Create your views here.
def profile_management(request):
    return render(request,'profile/profile_management.html')

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from django.contrib import messages
from .forms import UserUpdateForm, ProfileUpdateForm

@login_required
def user_profile(request):
    return render(request, 'profile/user_profile.html', {'user': request.user})


@login_required
def edit_profile(request):
    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user.userprofile)

        # Get password fields from the form
        old_password = request.POST.get('old_password')
        new_password1 = request.POST.get('new_password1')
        new_password2 = request.POST.get('new_password2')

        if user_form.is_valid() and profile_form.is_valid():
            # Handle password change if it's filled
            if new_password1 or new_password2:  # Only change password if both fields are filled
                if request.user.check_password(old_password):  # Check if old password is correct
                    if new_password1 == new_password2:  # Check if new password and confirm password match
                        request.user.set_password(new_password1)  # Set the new password
                        update_session_auth_hash(request, request.user)  # Keep the user logged in after password change
                        messages.success(request, 'Password updated successfully.')
                    else:
                        messages.error(request, 'New passwords do not match.')
                else:
                    messages.error(request, 'Old password is incorrect.')

            # Save user and profile updates after handling password change
            user_form.save()
            profile_form.save()
            messages.success(request, 'Profile updated successfully.')
            return redirect('user_profile')

    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = ProfileUpdateForm(instance=request.user.userprofile)

    return render(request, 'profile/edit_profile.html', {
        'user_form': user_form,
        'profile_form': profile_form,
    })

@login_required
def share_experience(request):
    if request.method == "POST":
        form = TravelExperienceForm(request.POST, request.FILES)
        if form.is_valid():
            # Create the main experience
            experience = form.save(commit=False)
            experience.user = request.user
            experience.save()
            
            # Handle multiple photos
            photos = request.FILES.getlist('photos')
            for photo in photos:
                TravelMedia.objects.create(
                    experience=experience,
                    media_type='photo',
                    file=photo
                )
            
            # Handle multiple videos
            videos = request.FILES.getlist('videos')
            for video in videos:
                TravelMedia.objects.create(
                    experience=experience,
                    media_type='video',
                    file=video
                )
            
            messages.success(request, 'Your travel experience has been shared successfully!')
            return redirect('user_forum')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = TravelExperienceForm()
    return render(request, 'profile/share_experience.html', {'form': form})

def user_forum(request):
    experiences = TravelExperience.objects.all().order_by('-created_at')
    return render(request, 'profile/user_forum.html', {'experiences': experiences})

@login_required
def add_reaction(request, experience_id, reaction_type):
    experience = get_object_or_404(TravelExperience, id=experience_id)
    reaction, created = Reaction.objects.get_or_create(user=request.user, experience=experience)

    if not created:
        # Update reaction if it already exists
        reaction.reaction_type = reaction_type
        reaction.save()
    else:
        reaction.reaction_type = reaction_type

    return JsonResponse({
        "like_count": experience.like_count,
        "dislike_count": experience.dislike_count,
    })


@login_required
def add_comment(request, experience_id):
    experience = get_object_or_404(TravelExperience, id=experience_id)

    if request.method == "POST":
        comment_text = request.POST.get("comment")
        if comment_text:
            Comment.objects.create(user=request.user, experience=experience, text=comment_text)

    return redirect("user_forum")

@login_required
def edit_experience(request, experience_id):
    experience = get_object_or_404(TravelExperience, id=experience_id)
    
    # Only the owner can edit
    if request.user != experience.user:
        messages.error(request, "You can only edit your own posts.")
        return redirect('user_forum')
    
    if request.method == "POST":
        form = TravelExperienceForm(request.POST, request.FILES, instance=experience)
        if form.is_valid():
            form.save()
            
            # Handle multiple photos
            photos = request.FILES.getlist('photos')
            for photo in photos:
                TravelMedia.objects.create(
                    experience=experience,
                    media_type='photo',
                    file=photo
                )
            
            # Handle multiple videos
            videos = request.FILES.getlist('videos')
            for video in videos:
                TravelMedia.objects.create(
                    experience=experience,
                    media_type='video',
                    file=video
                )
            
            messages.success(request, 'Your experience has been updated successfully!')
            return redirect('user_forum')
    else:
        form = TravelExperienceForm(instance=experience)
    
    return render(request, 'profile/edit_experience.html', {'form': form, 'experience': experience})

@login_required
def delete_experience(request, experience_id):
    experience = get_object_or_404(TravelExperience, id=experience_id)

    # Owner or employee can delete
    if request.user != experience.user and not request.user.is_employee():
        messages.error(request, "You don't have permission to delete this post.")
        return redirect('user_forum')

    if request.method == "POST":
        experience.delete()
        messages.success(request, "Post deleted successfully.")
        return redirect("user_forum")

    return render(request, "profile/confirm_delete.html", {"experience": experience})

@login_required
def delete_comment(request, comment_id):
    comment = get_object_or_404(Comment, id=comment_id)
    experience = comment.experience
    
    # Comment owner, post owner, or employee can delete comments
    if request.user != comment.user and request.user != experience.user and not request.user.is_employee():
        messages.error(request, "You don't have permission to delete this comment.")
        return redirect('user_forum')
    
    if request.method == "POST":
        comment.delete()  # Replies will be automatically deleted due to CASCADE
        messages.success(request, "Comment deleted successfully.")
    
    return redirect('user_forum')


@login_required
def add_comment_reply(request, comment_id):
    comment = get_object_or_404(Comment, id=comment_id)
    
    if request.method == "POST":
        reply_text = request.POST.get("reply")
        if reply_text:
            CommentReply.objects.create(user=request.user, comment=comment, text=reply_text)
            messages.success(request, "Reply added successfully.")
    
    return redirect("user_forum")


@login_required
def delete_reply(request, reply_id):
    reply = get_object_or_404(CommentReply, id=reply_id)
    comment = reply.comment
    experience = comment.experience
    
    # Reply owner, comment owner, post owner, or employee can delete replies
    if (request.user != reply.user and 
        request.user != comment.user and 
        request.user != experience.user and 
        not request.user.is_employee):
        messages.error(request, "You don't have permission to delete this reply.")
        return redirect('user_forum')
    
    if request.method == "POST":
        reply.delete()
        messages.success(request, "Reply deleted successfully.")
    
    return redirect('user_forum')


@login_required
def add_comment_reaction(request, comment_id, reaction_type):
    comment = get_object_or_404(Comment, id=comment_id)
    reaction, created = CommentReaction.objects.get_or_create(user=request.user, comment=comment)

    if not created:
        # If user clicks same reaction, remove it; otherwise update it
        if reaction.reaction_type == reaction_type:
            reaction.delete()
            return JsonResponse({
                "like_count": comment.like_count,
                "dislike_count": comment.dislike_count,
                "user_reaction": None
            })
        else:
            reaction.reaction_type = reaction_type
            reaction.save()
    else:
        reaction.reaction_type = reaction_type
        reaction.save()

    return JsonResponse({
        "like_count": comment.like_count,
        "dislike_count": comment.dislike_count,
        "user_reaction": reaction_type
    })

@login_required
def delete_account(request):
    if request.method == "POST":
        # Delete the user account
        user = request.user
        user.delete()
        # Log out the user after deleting the account
        logout(request)
        # Redirect to a confirmation page or the home page
        return redirect('account_deleted_confirmation')

    return render(request, 'profile/delete_account.html')

def account_deleted_confirmation(request):
    return render(request, 'profile/account_deleted_confirmation.html')


@login_required
def notifications(request):
    notifications = Notification.objects.filter(user=request.user)
    return render(request, 'profile/notifications.html', {'notifications': notifications})


@login_required
def mark_notifications_read(request):
    if request.method == 'POST':
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return JsonResponse({'success': True})
    return JsonResponse({'success': False})


@login_required
def travel_alerts(request):
    alerts = TravelAlert.objects.filter(is_active=True)
    return render(request, 'profile/travel_alerts.html', {'alerts': alerts})


@login_required
def offers(request):
    from django.utils import timezone
    offers = Offer.objects.filter(is_active=True, valid_until__gte=timezone.now())
    return render(request, 'profile/offers.html', {'offers': offers})


@login_required
def settings(request):
    user_settings, created = UserSettings.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        user_settings.language = request.POST.get('language', 'en')
        user_settings.region = request.POST.get('region', 'BD')
        user_settings.email_notifications = 'email_notifications' in request.POST
        user_settings.sms_notifications = 'sms_notifications' in request.POST
        user_settings.booking_alerts = 'booking_alerts' in request.POST
        user_settings.promotional_emails = 'promotional_emails' in request.POST
        user_settings.save()
        
        messages.success(request, 'Settings updated successfully!')
        return redirect('settings')
    
    return render(request, 'profile/settings.html', {'settings': user_settings})


@login_required
def help_center(request):
    return render(request, 'profile/help_center.html')


@login_required
def language_region(request):
    user_settings, created = UserSettings.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        user_settings.language = request.POST.get('language', 'en')
        user_settings.region = request.POST.get('region', 'BD')
        user_settings.save()
        
        messages.success(request, 'Language and region preferences updated successfully!')
        return redirect('language_region')
    
    return render(request, 'profile/language_region.html', {'settings': user_settings})


@login_required
def user_guide(request):
    return render(request, 'profile/user_guide.html')


# Utility function to create notifications
def create_notification(user, notification_type, title, message):
    """Helper function to create notifications for users"""
    Notification.objects.create(
        user=user,
        notification_type=notification_type,
        title=title,
        message=message
    )


@login_required
def booking_help(request):
    return render(request, 'profile/booking_help.html')


@login_required
def payment_help(request):
    return render(request, 'profile/payment_help.html')


@login_required
def account_security(request):
    return render(request, 'profile/account_security.html')


@login_required
def mobile_app(request):
    return render(request, 'profile/mobile_app.html')


@login_required
def tips_tricks(request):
    return render(request, 'profile/tips_tricks.html')


