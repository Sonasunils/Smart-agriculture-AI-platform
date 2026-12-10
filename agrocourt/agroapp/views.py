


from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required

from .forms import LoginForm, UserRegistrationForm, LandDetailsForm
from .models import Field,Profile
from .weather import weather_for_profile
from django.contrib.auth import login as auth_login





# ---------------------------------------------------------------------------
# Register view
# ---------------------------------------------------------------------------
def register(request):
    """Create a new account, log the user in, then send them to the dashboard.

    The dashboard itself redirects brand-new users (whose Profile has
    `land_details_completed=False`) to the land details form, so we don't
    need to branch here.
    """
    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request,
                f"Welcome to AgriManage, {user.first_name or user.username}! 🌱 "
                "Let's set up your land details.",
            )
            return redirect("dashboard")
    else:
        form = UserRegistrationForm()

    return render(request, "register.html", {"form": form})


# ---------------------------------------------------------------------------
# Login view
def login(request):
    """Render + process the agriculture-themed login form."""

    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        form = LoginForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()

            auth_login(request, user)

            messages.success(
                request,
                f"Welcome back, {user.first_name or user.username}!",
            )

            return redirect("home")

        else:
            form = LoginForm()

        return render(request, "login.html", {"form": form})
    else:
        form = LoginForm()

    return render(request, "login.html", {"form": form})


# ---------------------------------------------------------------------------
# Land details view (first-time onboarding AND later editing)
# ---------------------------------------------------------------------------
@login_required(login_url="login")
def  edit_land_details(request):
    """Collect / edit the user's land information.

    - GET : pre-fill the form with the user's existing Profile values
            (empty for a brand-new user, populated when editing).
    - POST: validate, save, flip `land_details_completed=True`, geocode the
            location via weather.py, then redirect to the dashboard.

    The same template is used for first-time onboarding and editing; the
    template uses `profile.land_details_completed` to switch the heading
    ("Tell us about your land" vs. "Edit your land details").
    """
    profile = request.user.profile

    if request.method == "POST":
        form = LandDetailsForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()  # sets land_details_completed = True inside the form
            messages.success(
                request,
                "🌾 Land details saved. Your dashboard now reflects your farm.",
            )
            return redirect("login")
    else:
        form = LandDetailsForm(instance=profile)

    return render(
        request,
        "edit_landdetails.html",
        {"form": form, "profile": profile},
    )


# ---------------------------------------------------------------------------
# Dashboard / home view
# ---------------------------------------------------------------------------
@login_required(login_url="login")
def home(request):
    """Home page.

    First-time gate: if the user hasn't completed the land details form yet,
    bounce them to it. Returning users (who have filled it) see their
    personalised dashboard with live weather for their land location.
    """
    user = request.user
    profile, created = Profile.objects.get_or_create(user=user)

    # --- First-time onboarding gate -------------------------------------
    if not profile.land_details_completed:
        return redirect("land_details")

    # --- Real data from the database ------------------------------------
    user_fields = Field.objects.filter(owner=user)
    fields_count = user_fields.count()
    crops_count = (
        user_fields.exclude(current_crop="")
        .values_list("current_crop", flat=True)
        .distinct()
        .count()
    )

    stats = {
        "fields": fields_count,
        "crops": crops_count,
        "tasks_open": 0,          # TODO: Task.objects.filter(owner=user, status__in=["todo","doing"]).count()
        "revenue_month": "0.00",  # TODO: aggregate from your Sales/Revenue model
        "area_acres": profile.area_acres or 0,
    }

    tasks = [
        # Sample rows — swap for a real Task model queryset when ready.
        # Each dict: {title, field, due, status} with status in {todo,doing,done}.
    ]

    # --- Live weather for the user's land location ----------------------
    weather = weather_for_profile(profile)

    context = {
        "stats": stats,
        "tasks": tasks,
        "weather": weather,
        "land": {
            "location": profile.land_location,
            "area_acres": profile.area_acres,
            "soil_type": profile.get_soil_type_display(),
            "irrigation": profile.get_irrigation_display(),
            "primary_crop": profile.primary_crop,
            "sowing_date": profile.sowing_date,
        },
    }
    return render(request, "home.html", context)

def logout_view(request):
    """Log the user out and redirect to the login page."""
    from django.contrib.auth import logout
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("login")