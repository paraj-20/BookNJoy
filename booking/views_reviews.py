# booking/views_reviews.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.db.models import Q, Avg, Count
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.core.exceptions import PermissionDenied

from .models import Turf, TurfReview, ReviewHelpfulVote, Booking
from .forms_reviews import TurfReviewForm, ReviewSearchForm, ReviewResponseForm


def turf_reviews(request, turf_id):
    """Display all reviews for a specific turf"""
    turf = get_object_or_404(Turf, id=turf_id)
    
    # Get search and filter parameters
    search_form = ReviewSearchForm(request.GET)
    reviews = turf.reviews.filter(is_approved=True)
    
    # Apply filters
    if search_form.is_valid():
        rating_filter = search_form.cleaned_data.get('rating_filter')
        search_query = search_form.cleaned_data.get('search_query')
        sort_by = search_form.cleaned_data.get('sort_by', 'newest')
        
        # Filter by rating
        if rating_filter:
            reviews = reviews.filter(rating=int(rating_filter))
        
        # Search in comment only
        if search_query:
            reviews = reviews.filter(
                Q(comment__icontains=search_query)
            )
        
        # Sort reviews
        if sort_by == 'newest':
            reviews = reviews.order_by('-created_at')
        elif sort_by == 'oldest':
            reviews = reviews.order_by('created_at')
        elif sort_by == 'highest':
            reviews = reviews.order_by('-rating', '-created_at')
        elif sort_by == 'lowest':
            reviews = reviews.order_by('rating', '-created_at')
        elif sort_by == 'most_helpful':
            reviews = reviews.order_by('-helpful_votes', '-created_at')
    
    # Paginate reviews
    paginator = Paginator(reviews, 10)
    page_number = request.GET.get('page')
    page_reviews = paginator.get_page(page_number)
    
    # Get turf statistics
    avg_rating = turf.get_average_rating()
    review_count = turf.get_review_count()
    rating_distribution = turf.get_rating_distribution()
    
    # Check if user can review
    can_review = turf.can_user_review(request.user)
    
    context = {
        'turf': turf,
        'reviews': page_reviews,
        'search_form': search_form,
        'avg_rating': avg_rating,
        'review_count': review_count,
        'rating_distribution': rating_distribution,
        'can_review': can_review,
    }
    
    return render(request, 'booking/turf_reviews.html', context)


@login_required
def submit_review(request, turf_id):
    """Submit a new review for a turf"""
    from django.http import JsonResponse
    from django.views.decorators.csrf import csrf_exempt
    import json
    
    turf = get_object_or_404(Turf, id=turf_id)
    
    # Check if user can review this turf
    if not turf.can_user_review(request.user):
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'message': 'You can only review turfs you have booked and used.'
            }, status=403)
        messages.error(request, "You can only review turfs you have booked and used.")
        return redirect('turf_detail', turf_id=turf_id)
    
    if request.method == 'POST':
        form = TurfReviewForm(request.POST, turf=turf, user=request.user)
        if form.is_valid():
            review = form.save(commit=False)
            review.turf = turf
            review.user = request.user
            
            # Try to link with a recent booking
            recent_booking = Booking.objects.filter(
                user=request.user,
                slot__turf=turf,
                status=Booking.STATUS_PAID
            ).order_by('-created_at').first()
            
            if recent_booking:
                review.booking = recent_booking
                review.is_verified = True
            
            review.save()
            
            # Check if this is an AJAX request
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': 'Thank you for your review! It has been submitted successfully.',
                    'review_id': review.id
                })
            
            messages.success(request, "Thank you for your review! It has been submitted successfully.")
            return redirect('turf_reviews', turf_id=turf_id)
        else:
            # Handle form errors for AJAX requests
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                errors = {}
                for field, field_errors in form.errors.items():
                    errors[field] = field_errors[0] if field_errors else ''
                
                return JsonResponse({
                    'success': False,
                    'message': 'Please correct the errors below.',
                    'errors': errors
                }, status=400)
    else:
        form = TurfReviewForm(turf=turf, user=request.user)
    
    context = {
        'turf': turf,
        'form': form,
    }
    
    return render(request, 'booking/submit_review.html', context)


@login_required
def edit_review(request, review_id):
    """Edit an existing review"""
    review = get_object_or_404(TurfReview, id=review_id)
    
    # Check if user owns this review
    if review.user != request.user:
        raise PermissionDenied("You can only edit your own reviews.")
    
    if request.method == 'POST':
        form = TurfReviewForm(request.POST, instance=review, turf=review.turf, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Your review has been updated successfully.")
            return redirect('turf_reviews', turf_id=review.turf.id)
    else:
        form = TurfReviewForm(instance=review, turf=review.turf, user=request.user)
    
    context = {
        'turf': review.turf,
        'form': form,
        'review': review,
        'is_edit': True,
    }
    
    return render(request, 'booking/submit_review.html', context)


@login_required
@require_POST
def delete_review(request, review_id):
    """Delete a review"""
    review = get_object_or_404(TurfReview, id=review_id)
    
    # Check if user owns this review
    if review.user != request.user:
        raise PermissionDenied("You can only delete your own reviews.")
    
    turf_id = review.turf.id
    review.delete()
    messages.success(request, "Your review has been deleted successfully.")
    
    return redirect('turf_reviews', turf_id=turf_id)


@login_required
@require_POST
def vote_helpful(request, review_id):
    """Vote a review as helpful"""
    review = get_object_or_404(TurfReview, id=review_id)
    
    # Check if user already voted
    existing_vote = ReviewHelpfulVote.objects.filter(
        review=review,
        user=request.user
    ).first()
    
    if existing_vote:
        # Remove existing vote
        existing_vote.delete()
        review.helpful_votes = max(0, review.helpful_votes - 1)
        review.save(update_fields=['helpful_votes'])
        voted = False
    else:
        # Add new vote
        ReviewHelpfulVote.objects.create(review=review, user=request.user)
        review.increment_helpful_votes()
        voted = True
    
    return JsonResponse({
        'voted': voted,
        'helpful_votes': review.helpful_votes
    })


def review_stats(request, turf_id):
    """Get review statistics for a turf (AJAX endpoint)"""
    turf = get_object_or_404(Turf, id=turf_id)
    
    avg_rating = turf.get_average_rating()
    review_count = turf.get_review_count()
    rating_distribution = turf.get_rating_distribution()
    
    return JsonResponse({
        'avg_rating': avg_rating,
        'review_count': review_count,
        'rating_distribution': rating_distribution,
    })


@login_required
def my_reviews(request):
    """Display user's own reviews"""
    reviews = TurfReview.objects.filter(user=request.user).order_by('-created_at')
    
    # Paginate reviews
    paginator = Paginator(reviews, 10)
    page_number = request.GET.get('page')
    page_reviews = paginator.get_page(page_number)
    
    context = {
        'reviews': page_reviews,
    }
    
    return render(request, 'booking/my_reviews.html', context)


def recent_reviews(request, limit=10):
    """Display recent reviews across all turfs"""
    reviews = TurfReview.objects.filter(
        is_approved=True
    ).select_related('turf', 'user').order_by('-created_at')[:limit]
    
    context = {
        'reviews': reviews,
    }
    
    return render(request, 'booking/recent_reviews.html', context)


def top_rated_turfs(request):
    """Display top-rated turfs based on reviews"""
    turfs = Turf.objects.annotate(
        avg_rating=Avg('reviews__rating', filter=Q(reviews__is_approved=True)),
        review_count=Count('reviews', filter=Q(reviews__is_approved=True))
    ).filter(
        review_count__gte=3,  # At least 3 reviews
        avg_rating__gte=4.0   # At least 4.0 average rating
    ).order_by('-avg_rating', '-review_count')[:20]
    
    context = {
        'turfs': turfs,
    }
    
    return render(request, 'booking/top_rated_turfs.html', context)
