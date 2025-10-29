import random
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.conf import settings
from .models import Post
from .forms import SignupForm, PostForm

try:
    from twilio.rest import Client
except Exception:
    Client = None

def send_otp_sms(mobile, otp):
    sid = settings.TWILIO_ACCOUNT_SID
    token = settings.TWILIO_AUTH_TOKEN
    from_number = settings.TWILIO_FROM_NUMBER
    if not sid or not token or not from_number or Client is None:
        print('Dev: Twilio not configured or client missing. OTP would be:', otp)
        return False
    client = Client(sid, token)
    to_number = f'+91{mobile}'
    body = f'Your Django Blog OTP: {otp}'
    client.messages.create(body=body, from_=from_number, to=to_number)
    return True

def home(request):
    posts = Post.objects.order_by('-created_date')
    return render(request, 'blog/home.html', {'posts': posts})

def signup_view(request):
    if request.method == 'POST':
        form = SignupForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            mobile = form.cleaned_data['mobile']
            if User.objects.filter(username=username).exists():
                return render(request, 'blog/signup.html', {'form': form, 'error': 'Username already exists'})
            otp = random.randint(1000, 9999)
            request.session['signup_data'] = {'username': username, 'password': password, 'mobile': mobile, 'otp': otp}
            send_otp_sms(mobile, otp)
            return redirect('verify_otp')
    else:
        form = SignupForm()
    return render(request, 'blog/signup.html', {'form': form})

def verify_otp_view(request):
    data = request.session.get('signup_data')
    if not data:
        return redirect('signup')
    if request.method == 'POST':
        entered = request.POST.get('otp')
        if str(data.get('otp')) == str(entered):
            user = User.objects.create_user(username=data['username'], password=data['password'])
            request.session.pop('signup_data', None)
            return redirect('login')
        else:
            return render(request, 'blog/verify_otp.html', {'error': 'Invalid OTP'})
    return render(request, 'blog/verify_otp.html')

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('home')
        else:
            return render(request, 'blog/login.html', {'error': 'Invalid credentials'})
    return render(request, 'blog/login.html')

def logout_view(request):
    logout(request)
    return redirect('home')

@login_required
def post_create(request):
    if request.method == 'POST':
        form = PostForm(request.POST)
        if form.is_valid():
            Post.objects.create(author=request.user, title=form.cleaned_data['title'], text=form.cleaned_data['text'])
            return redirect('home')
    else:
        form = PostForm()
    return render(request, 'blog/post_create.html', {'form': form})

@login_required
def post_edit(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if post.author != request.user:
        return render(request, 'blog/error.html', {'message': 'You cannot edit this post!'})
    if request.method == 'POST':
        form = PostForm(request.POST)
        if form.is_valid():
            post.title = form.cleaned_data['title']
            post.text = form.cleaned_data['text']
            post.save()
            return redirect('home')
    else:
        form = PostForm(initial={'title': post.title, 'text': post.text})
    return render(request, 'blog/post_edit.html', {'form': form, 'post': post})

@login_required
def post_delete(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if post.author != request.user:
        return render(request, 'blog/error.html', {'message': 'You cannot delete this post!'})
    if request.method == 'POST':
        post.delete()
        return redirect('home')
    return render(request, 'blog/error.html', {'message': 'Invalid request'})
