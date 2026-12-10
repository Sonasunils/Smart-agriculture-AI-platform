"""
Models for the AgriManage Django project.

Adds a Profile model that extends Django's built-in User with the
farm-specific fields used by register.html (farm_name) and the rest
of the application (phone, region, farm_type).
"""

from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver



class Profile(models.Model):
    """Extra information about a farm user, attached 1-to-1 to Django's User."""

    FARM_TYPE_CHOICES = [
        ("crop",       "Crop / Arable"),
        ("livestock",  "Livestock"),
        ("mixed",      "Mixed (crops & livestock)"),
        ("dairy",      "Dairy"),
        ("poultry",    "Poultry"),
        ("horticulture", "Horticulture / Fruits & Vegetables"),
        ("aquaculture","Aquaculture / Fishery"),
        ("other",      "Other"),
    ]

    SOIL_TYPE_CHOICES = [
        ("clay",     "Clay"),
        ("sandy",    "Sandy"),
        ("loamy",    "Loamy"),
        ("silty",    "Silty"),
        ("peaty",    "Peaty"),
        ("chalky",   "Chalky"),
        ("black",    "Black / Vertisol"),
        ("red",      "Red / Laterite"),
        ("other",    "Other"),
    ]

    IRRIGATION_CHOICES = [
        ("rainfed",  "Rainfed (no irrigation)"),
        ("drip",     "Drip irrigation"),
        ("sprinkler","Sprinkler irrigation"),
        ("flood",    "Flood / furrow irrigation"),
        ("mixed",    "Mixed"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    farm_name = models.CharField(
        max_length=120,
        blank=True,
        help_text="Name of the farm, e.g. Green Valley Farm.",
    )
    phone = models.CharField(
        max_length=20,
        blank=True,
        help_text="Contact phone number, including country code.",
    )
    region = models.CharField(
        max_length=120,
        blank=True,
        help_text="State / province / district where the farm is located.",
    )
    farm_type = models.CharField(
        max_length=20,
        choices=FARM_TYPE_CHOICES,
        blank=True,
        default="",
    )
    profile_picture = models.ImageField(
        upload_to="profile_pics/",
        blank=True,
        null=True,
        help_text="Optional profile or farm logo image.",
    )

    # --- Land details (filled in after first login) ----------------------
    # Together these power the onboarding form and the weather lookup.
    land_location = models.CharField(
        max_length=160,
        blank=True,
        help_text="Village / town + district for the farm's land.",
    )
    latitude = models.DecimalField(
        max_digits=9, decimal_places=6, blank=True, null=True,
        help_text="Auto-filled from the location the user enters.",
    )
    longitude = models.DecimalField(
        max_digits=9, decimal_places=6, blank=True, null=True,
        help_text="Auto-filled from the location the user enters.",
    )
    area_acres = models.DecimalField(
        max_digits=10, decimal_places=2, blank=True, null=True,
        help_text="Total land area in acres.",
    )
    soil_type = models.CharField(
        max_length=20, choices=SOIL_TYPE_CHOICES, blank=True, default="",
    )
    irrigation = models.CharField(
        max_length=20, choices=IRRIGATION_CHOICES, blank=True, default="rainfed",
    )
    primary_crop = models.CharField(
        max_length=120, blank=True,
        help_text="Main crop currently grown on the land.",
    )
    sowing_date = models.DateField(blank=True, null=True)
    land_details_completed = models.BooleanField(
        default=False,
        help_text="True once the user has filled the land details form.",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Profile"
        verbose_name_plural = "Profiles"

    def __str__(self):
        return f"{self.user.username} – {self.farm_name or 'Unnamed farm'}"

    @property
    def has_land_details(self):
        """True if the user has completed the land-details onboarding form."""
        return self.land_details_completed


# ---------------------------------------------------------------------------
# Signal: create / save a Profile automatically whenever a User is created
# ---------------------------------------------------------------------------
@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    """Auto-create a Profile row for every new User."""
    if created:
        Profile.objects.get_or_create(user=instance)


@receiver(post_save, sender=User)
def save_profile(sender, instance, **kwargs):
    """Make sure the Profile row always exists when the User is saved."""
    if not hasattr(instance, "profile"):
        Profile.objects.create(user=instance)
    instance.profile.save()


class Field(models.Model):
    """A parcel of land belonging to a farm. (Starter model for the app.)"""

    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="fields",
    )
    name = models.CharField(max_length=120, help_text="e.g. North 40")
    area_acres = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    location = models.CharField(max_length=200, blank=True)
    current_crop = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} ({self.area_acres} ac) – {self.owner.username}"