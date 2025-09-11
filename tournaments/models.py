from django.db import models

# Create your models here.
from django.db import models
from django.conf import settings

class TournamentUnit(models.Model):
    """
    Sub-area of a Turf (e.g., Court A, Pitch 2).
    Lives in the tournaments app but points to booking.Turf.
    """
    turf = models.ForeignKey('booking.Turf', on_delete=models.CASCADE, related_name='tournament_units')
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    price_per_hour = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True,
                                         help_text="Leave blank to use Turf.default_price_per_hour")
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('turf', 'name')
        ordering = ['turf__name', 'name']

    def __str__(self):
        return f"{self.turf.name} — {self.name}"

    @property
    def effective_price(self):
        return self.price_per_hour or getattr(self.turf, 'default_price_per_hour', None)


class Payment(models.Model):
    """Demo payment record; replace later with Razorpay/Stripe integration."""
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
        ('cancelled', 'Cancelled'),
    )
    provider = models.CharField(max_length=50, default='demo')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default='INR')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    reference = models.CharField(max_length=128, blank=True)
    meta = models.JSONField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.provider}:{self.reference or 'no-ref'} {self.amount} {self.currency} [{self.status}]"
from django.core.exceptions import ValidationError

class Tournament(models.Model):
    BRACKET_CHOICES = (
        ('knockout', 'Knockout'),
        ('league', 'League'),
        ('round_robin', 'Round Robin'),
        ('mixed', 'Mixed/Custom'),
    )
    STATUS_CHOICES = (
        ('draft', 'Draft'),
        ('published', 'Published'),
        ('closed', 'Registration Closed'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    )

    turf = models.ForeignKey('booking.Turf', on_delete=models.CASCADE, related_name='tournaments')
    unit = models.ForeignKey('tournaments.TournamentUnit', on_delete=models.SET_NULL, blank=True, null=True,
                             related_name='tournaments')
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)
    short_description = models.CharField(max_length=300, blank=True)
    description = models.TextField(blank=True)
    rules = models.TextField(blank=True)
    contact_phone = models.CharField(max_length=20, blank=True)
    contact_email = models.EmailField(blank=True)
    start_date = models.DateField()
    end_date = models.DateField()

    registration_open = models.BooleanField(default=True)
    max_teams = models.PositiveIntegerField(default=10)  # <= set default 10 as you asked
    team_size_min = models.PositiveIntegerField(default=5)
    team_size_max = models.PositiveIntegerField(default=8)
    entry_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    prize_pool = models.CharField(max_length=200, blank=True)
    bracket_type = models.CharField(max_length=20, choices=BRACKET_CHOICES, default='knockout')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    banner = models.ImageField(upload_to='tournaments/', blank=True, null=True)

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-start_date']

    def __str__(self):
        return self.title

    @property
    def spots_left(self):
        confirmed = self.registrations.filter(payment__status='success').count()
        return max(self.max_teams - confirmed, 0)

    def is_registration_open(self):
        return self.registration_open and self.status in ('published',) and self.spots_left > 0
    def clean(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({"end_date": "End date cannot be before start date."})
        if self.team_size_min and self.team_size_max and self.team_size_min > self.team_size_max:
            raise ValidationError({"team_size_min": "Team size min cannot exceed max."})

    def save(self, *args, **kwargs):
        self.full_clean()  # ensures clean() is called when saving from anywhere
        return super().save(*args, **kwargs)

class TournamentRegistration(models.Model):
    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name='registrations')
    team_name = models.CharField(max_length=150)
    captain_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    players = models.TextField(blank=True, help_text="One per line or comma-separated")
    notes = models.TextField(blank=True)
    payment = models.OneToOneField(Payment, on_delete=models.PROTECT, related_name='tournament_registration')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('tournament', 'team_name')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.team_name} @ {self.tournament.title}"

    @property
    def is_confirmed(self):
        return self.payment.status == 'success'
