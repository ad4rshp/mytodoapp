from datetime import date
from functools import wraps
import json

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.http import HttpResponse, JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from .models import Task


def _api_login_required(view_func):
    """Return 401 JSON for unauthenticated API calls instead of a login redirect."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({'error': 'Authentication required.'}, status=401)
        return view_func(request, *args, **kwargs)
    return _wrapped


def _parse_json_body(request):
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None, JsonResponse({'error': 'Invalid JSON payload.'}, status=400)
    if not isinstance(data, dict):
        return None, JsonResponse({'error': 'Expected a JSON object.'}, status=400)
    return data, None


def _parse_due_date(value):
    if value is None or value == '':
        return None, None
    if not isinstance(value, str):
        return None, JsonResponse({'error': 'Due date must be a YYYY-MM-DD string.'}, status=400)
    try:
        return date.fromisoformat(value), None
    except ValueError:
        return None, JsonResponse({'error': 'Invalid due date format. Expected YYYY-MM-DD.'}, status=400)


def _serialize_task(task):
    return {
        'id': task.id,
        'description': task.description,
        'due_date': task.due_date.isoformat() if task.due_date else None,
        'status': task.status,
        'complete_date': task.complete_date.isoformat() if task.complete_date else None,
    }


def get_csrf_token(request):
    return JsonResponse({'csrftoken': get_token(request)})


@login_required
def index(request):
    return render(request, 'todoapp.html')


@require_http_methods(["GET", "POST"])
def signup_view_func(request):
    if request.user.is_authenticated:
        return redirect('todo_list')

    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created successfully.')
            return redirect('todo_list')
        return render(request, 'signup.html', {'form': form})

    return render(request, 'signup.html', {'form': UserCreationForm()})


@require_http_methods(["GET", "POST"])
def login_view_func(request):
    if request.user.is_authenticated:
        return redirect('todo_list')

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if user is not None:
                login(request, user)
                messages.success(request, f'Signed in as {user.username}.')
                return redirect('todo_list')
        return render(request, 'login.html', {'form': form})

    return render(request, 'login.html', {'form': AuthenticationForm()})


@login_required
@require_POST
def custom_logout_view(request):
    logout(request)
    messages.info(request, 'You have been signed out.')
    return redirect('login')


@_api_login_required
@require_http_methods(["GET", "POST"])
def tasks_api_list_create(request):
    if request.method == 'GET':
        tasks = Task.objects.filter(user=request.user).order_by('-created_at')
        return JsonResponse([_serialize_task(task) for task in tasks], safe=False)

    data, error_response = _parse_json_body(request)
    if error_response:
        return error_response

    raw_description = data.get('description')
    if not isinstance(raw_description, str) or not raw_description.strip():
        return JsonResponse({'error': 'Description is required.'}, status=400)
    description = raw_description.strip()

    due_date, error_response = _parse_due_date(data.get('due_date'))
    if error_response:
        return error_response

    status = data.get('status', Task.STATUS_IN_PROGRESS)
    if status not in Task.VALID_STATUSES:
        return JsonResponse({'error': 'Invalid task status.'}, status=400)

    task = Task.objects.create(
        user=request.user,
        description=description,
        due_date=due_date,
        status=status,
        complete_date=date.today() if status == Task.STATUS_COMPLETE else None,
    )
    return JsonResponse(_serialize_task(task), status=201)


@_api_login_required
@require_http_methods(["GET", "PUT", "PATCH", "DELETE"])
def tasks_api_retrieve_update_delete(request, pk):
    task = Task.objects.filter(pk=pk, user=request.user).first()
    if not task:
        return JsonResponse({'error': 'Task not found.'}, status=404)

    if request.method == 'GET':
        return JsonResponse(_serialize_task(task))

    if request.method == 'DELETE':
        task.delete()
        return HttpResponse(status=204)

    data, error_response = _parse_json_body(request)
    if error_response:
        return error_response

    if 'description' in data:
        new_description = data['description']
        if not isinstance(new_description, str) or not new_description.strip():
            return JsonResponse({'error': 'Description cannot be empty.'}, status=400)
        task.description = new_description.strip()

    if 'due_date' in data:
        due_date, error_response = _parse_due_date(data['due_date'])
        if error_response:
            return error_response
        task.due_date = due_date

    if 'status' in data:
        new_status = data['status']
        if new_status not in Task.VALID_STATUSES:
            return JsonResponse({'error': 'Invalid task status.'}, status=400)
        if new_status != task.status:
            task.status = new_status
            task.complete_date = date.today() if new_status == Task.STATUS_COMPLETE else None

    task.save()
    return JsonResponse(_serialize_task(task))
