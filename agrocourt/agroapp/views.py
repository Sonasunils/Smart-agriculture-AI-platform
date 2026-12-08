from django.shortcuts import render
from django.contrib.auth.decorators import login_required

from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib import messages

from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib import messages

def register(request):

    if request.method == 'POST':

        username = request.POST.get('username')
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')

        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')

        if password1 != password2:
            messages.error(request, 'Passwords do not match')

        elif User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists')

        elif User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered')

        else:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password1,
                first_name=first_name,
                last_name=last_name
            )

            messages.success(request, 'Registration successful!')
            return redirect('login')

    return render(request, 'register.html')



# Create your views here.

from django.contrib.auth.models import User
from django.contrib.auth import login as auth_login

def login(request):

    if request.method == 'POST':

        username = request.POST.get('username')
        password = request.POST.get('password')

        try:
            user = User.objects.get(username=username)

            if user.check_password(password):

                auth_login(request, user)

                messages.success(request, 'Login successful!')
                return redirect('home')

            else:
                messages.error(request, 'Incorrect password')

        except User.DoesNotExist:
            messages.error(request, 'Username does not exist')

    return render(request, 'login.html')



@login_required
def home(request):
    return render(request, 'home.html')
