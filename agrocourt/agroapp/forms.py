"""
Forms for the AgriManage Django project.

- UserRegistrationForm: powers register.html (extends UserCreationForm)
- LoginForm:            powers login.html     (extends AuthenticationForm)
- ProfileForm:          edit the farm-specific Profile fields
"""

from django import forms
from django.contrib.auth.forms import (
    AuthenticationForm,
    UserCreationForm,
)
from django.contrib.auth.models import User

from .models import Profile


# ---------------------------------------------------------------------------
# Registration form (register.html)
# ---------------------------------------------------------------------------
class UserRegistrationForm(UserCreationForm):
    """Create a new User account.

    Field names MUST match the `name=` attributes used in register.html:
        first_name, last_name, username, email, farm_name, password1, password2
    """

    farm_name = forms.CharField(
        max_length=120,
        required=False,
        widget=forms.TextInput(
            attrs={
                "id": "id_farm_name",
                "placeholder": "Green Valley Farm",
            }
        ),
        help_text="Optional. Name of your farm.",
    )

    class Meta:
        model = User
        fields = ("first_name", "last_name", "username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Email is required in the template, so enforce it here too
        self.fields["email"].required = True
        self.fields["email"].label = "Email address"

        # First / last name are optional
        self.fields["first_name"].required = False
        self.fields["last_name"].required = False

        # Mirror the input ids / placeholders used in register.html so that
        # re-rendering the form on a validation error keeps the same look.
        self.fields["first_name"].widget.attrs.update(
            {"id": "id_first_name", "placeholder": "Jane"}
        )
        self.fields["last_name"].widget.attrs.update(
            {"id": "id_last_name", "placeholder": "Okafor"}
        )
        self.fields["username"].widget.attrs.update(
            {"id": "id_username", "placeholder": "e.g. farmer_jane",
             "autocomplete": "username"}
        )
        self.fields["email"].widget.attrs.update(
            {"id": "id_email", "placeholder": "jane@farm.com",
             "autocomplete": "email"}
        )
        self.fields["password1"].widget.attrs.update(
            {"id": "id_password1", "placeholder": "Create a password",
             "autocomplete": "new-password"}
        )
        self.fields["password2"].widget.attrs.update(
            {"id": "id_password2", "placeholder": "Re-enter password",
             "autocomplete": "new-password"}
        )

    def clean_email(self):
        """Emails must be unique (case-insensitive)."""
        email = self.cleaned_data.get("email", "").strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "An account with this email already exists."
            )
        return email

    def save(self, commit=True):
        """Save the User, then persist the optional farm_name onto the
        auto-created Profile (see models.py signal)."""
        user = super().save(commit=commit)
        farm_name = self.cleaned_data.get("farm_name", "").strip()
        if commit and farm_name:
            # Profile is auto-created by the post_save signal on User.
            user.profile.farm_name = farm_name
            user.profile.save()
        return user


# ---------------------------------------------------------------------------
# Login form (login.html)
# ---------------------------------------------------------------------------
class LoginForm(AuthenticationForm):
    """Thin wrapper around Django's AuthenticationForm so we can attach
    the same ids / placeholders / autocomplete attrs used in login.html."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {
                "id": "id_username",
                "placeholder": "e.g. farmer_jane",
                "autocomplete": "username",
            }
        )
        self.fields["password"].widget.attrs.update(
            {
                "id": "id_password",
                "placeholder": "Enter your password",
                "autocomplete": "current-password",
            }
        )


# ---------------------------------------------------------------------------
# Profile edit form (optional, used by a future profile page)
# ---------------------------------------------------------------------------
class ProfileForm(forms.ModelForm):
    """Edit the farm-specific Profile fields attached to a User."""

    class Meta:
        model = Profile
        fields = ("farm_name", "phone", "region", "farm_type", "profile_picture")
        widgets = {
            "farm_name": forms.TextInput(attrs={"placeholder": "Green Valley Farm"}),
            "phone":     forms.TextInput(attrs={"placeholder": "+1 555 0100"}),
            "region":    forms.TextInput(attrs={"placeholder": "State / Province"}),
        }


# ---------------------------------------------------------------------------
# Land details form (onboarding after first login, also used for editing)
# ---------------------------------------------------------------------------
class LandDetailsForm(forms.ModelForm):
    """Collects the user's land information.

    Powers the post-registration onboarding form (land_details.html) AND the
    'edit my land details' flow — the same form, same view, same template.
    On save, marks `land_details_completed = True` so the dashboard knows the
    user no longer needs to be redirected here.
    """

    class Meta:
        model = Profile
        fields = (
            "land_location",
            "area_acres",
            "soil_type",
            "irrigation",
            "primary_crop",
            "sowing_date",
        )
        widgets = {
            "land_location": forms.TextInput(
                attrs={
                    "id": "id_land_location",
                    "placeholder": "e.g. Coimbatore, Tamil Nadu",
                    "autocomplete": "off",
                }
            ),
            "area_acres": forms.NumberInput(
                attrs={
                    "id": "id_area_acres",
                    "placeholder": "e.g. 5.5",
                    "step": "0.01",
                    "min": "0",
                }
            ),
            "soil_type": forms.Select(attrs={"id": "id_soil_type"}),
            "irrigation": forms.Select(attrs={"id": "id_irrigation"}),
            "primary_crop": forms.TextInput(
                attrs={
                    "id": "id_primary_crop",
                    "placeholder": "e.g. Paddy, Maize, Tomato",
                }
            ),
            "sowing_date": forms.DateInput(
                attrs={"id": "id_sowing_date", "type": "date"},
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Land location and area are the two pieces we truly need for weather +
        # stats; everything else is helpful but optional.
        self.fields["land_location"].required = True
        self.fields["area_acres"].required = True
        self.fields["land_location"].label = "Land location"
        self.fields["area_acres"].label = "Land area (acres)"
        self.fields["soil_type"].label = "Soil type"
        self.fields["irrigation"].label = "Irrigation method"
        self.fields["primary_crop"].label = "Primary crop"
        self.fields["sowing_date"].label = "Sowing date (optional)"

    def save(self, commit=True):
        """Persist land details and flip the completion flag on."""
        profile = super().save(commit=False)
        profile.land_details_completed = True
        if commit:
            profile.save()
        return profile