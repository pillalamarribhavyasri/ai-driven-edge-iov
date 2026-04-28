from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.utils import timezone
import uuid

from .models import VehicleProfile, HazardReport, AlertNotification, Message
from blockchain_module.blockchain_service import add_transaction_to_blockchain
from edge_computing.ddqn_engine import run_ddqn_decision
from task_offloading.models import Task
from security_module.models import SecurityAuditLog
from blockchain_module.models import Transaction
from admin_panel.models import BroadcastAlert

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from django.views.decorators.csrf import csrf_exempt


def log_audit(user, action, description, request=None, success=True):
    ip = None
    if request:
        x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
        ip = x_forwarded.split(',')[0] if x_forwarded else request.META.get('REMOTE_ADDR')
    try:
        SecurityAuditLog.objects.create(user=user, action=action, description=description, ip_address=ip, success=success)
    except Exception:
        pass


def generate_vehicle_id():
    return f"VH-{uuid.uuid4().hex[:12].upper()}"


def register_view(request):
    if request.user.is_authenticated:
        return redirect('vehicles:dashboard')

    form_data = {
        'username': '',
        'email': '',
        'vehicle_type': 'Car',
        'location': '',
    }

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        password2 = request.POST.get('password2', '')
        email = request.POST.get('email', '').strip()
        vehicle_type = request.POST.get('vehicle_type', 'Car')
        location = request.POST.get('location', '').strip()

        form_data.update({
            'username': username,
            'email': email,
            'vehicle_type': vehicle_type,
            'location': location,
        })

        if not username or not password:
            messages.error(request, 'Username and password are required.')
            return render(request, 'vehicles/register.html', form_data)

        if password != password2:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'vehicles/register.html', form_data)

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already taken.')
            return render(request, 'vehicles/register.html', form_data)

        try:
            with transaction.atomic():
                user = User.objects.create_user(username=username, email=email, password=password)
                vehicle_id = generate_vehicle_id()
                defaults = {
                    'vehicle_id': vehicle_id,
                    'vehicle_type': vehicle_type,
                    'location': location,
                    'role': 'user',
                }
                profile, created = VehicleProfile.objects.get_or_create(user=user, defaults=defaults)

                while VehicleProfile.objects.filter(vehicle_id=vehicle_id).exclude(pk=profile.pk).exists():
                    vehicle_id = generate_vehicle_id()
                profile.vehicle_id = vehicle_id
                profile.vehicle_type = vehicle_type
                profile.location = location
                profile.role = 'user'
                profile.save()

            log_audit(user, 'login', f'User {username} registered successfully.', request)
            login(request, user)
            messages.success(request, f'Welcome {username}! Your Vehicle ID: {vehicle_id}')
            return redirect('vehicles:dashboard')
        except IntegrityError:
            messages.error(request, 'Registration failed. Try again.')

    return render(request, 'vehicles/register.html', form_data)


def login_view(request):
    if request.user.is_authenticated:
        return redirect('vehicles:dashboard')

    if request.method == 'POST':
        username = request.POST.get('username', '')
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)

        if user:
            login(request, user)
            log_audit(user, 'login', f'User {username} logged in.', request)
            # Redirect admin to admin panel
            if hasattr(user, 'vehicle_profile') and user.vehicle_profile.role == 'admin':
                return redirect('admin_panel:dashboard')
            return redirect('vehicles:dashboard')
        else:
            log_audit(None, 'login', f'Failed login attempt for {username}.', request, success=False)
            messages.error(request, 'Invalid username or password.')

    return render(request, 'vehicles/login.html')


def logout_view(request):
    if request.user.is_authenticated:
        log_audit(request.user, 'logout', f'User {request.user.username} logged out.', request)
    logout(request)
    return redirect('vehicles:login')


@login_required
def dashboard_view(request):
    user = request.user
    profile = getattr(user, 'vehicle_profile', None)

    # Redirect admin
    if profile and profile.role == 'admin':
        return redirect('admin_panel:dashboard')

    hazard_reports = HazardReport.objects.filter(reporter=user).order_by('-created_at')[:5]
    unread_alerts = AlertNotification.objects.filter(recipient=user, is_read=False)
    all_alerts = AlertNotification.objects.filter(recipient=user).order_by('-sent_at')[:8]
    recent_tasks = Task.objects.filter(owner=user).order_by('-created_at')[:5]
    recent_txs = Transaction.objects.filter(sender=user.username).order_by('-created_at')[:5]

    # Performance summary
    from edge_computing.models import DDQNDecision
    from edge_computing.ddqn_engine import get_system_performance_stats
    perf_stats = get_system_performance_stats()
    user_decisions = DDQNDecision.objects.order_by('-created_at')[:5]

    context = {
        'profile': profile,
        'hazard_reports': hazard_reports,
        'unread_alerts': unread_alerts,
        'all_alerts': all_alerts,
        'recent_tasks': recent_tasks,
        'recent_txs': recent_txs,
        'perf_stats': perf_stats,
        'user_decisions': user_decisions,
    }
    return render(request, 'vehicles/dashboard.html', context)


@login_required
def submit_hazard_view(request):
    if request.method == 'POST':
        msg = request.POST.get('message', '').strip()
        location = request.POST.get('location', '').strip()
        severity = request.POST.get('severity', 'medium')
        lat = request.POST.get('latitude') or None
        lng = request.POST.get('longitude') or None

        if not msg or not location:
            messages.error(request, 'Message and location are required.')
            return render(request, 'vehicles/submit_hazard.html')

        # DDQN decision for processing
        from edge_computing.models import EdgeServer, DDQNDecision
        edge_server = EdgeServer.objects.filter(status='online').first()
        server_load = edge_server.load_percentage() if edge_server else 50.0
        priority_map = {'low': 'low', 'medium': 'normal', 'high': 'high', 'critical': 'critical'}
        task_priority = priority_map.get(severity, 'normal')

        ddqn_result = run_ddqn_decision(
            task_priority=task_priority,
            server_load=server_load,
            distance_km=5.0,
            network_latency_ms=20.0,
            task_size_mb=0.5,
        )

        # Create hazard report
        hazard = HazardReport.objects.create(
            reporter=request.user,
            message=msg,
            location=location,
            severity=severity,
            latitude=float(lat) if lat else None,
            longitude=float(lng) if lng else None,
        )

        # Blockchain transaction
        payload = {
            'hazard_id': hazard.id,
            'reporter': request.user.username,
            'message': msg,
            'location': location,
            'severity': severity,
            'ddqn_decision': ddqn_result['decision'],
            'timestamp': str(timezone.now()),
        }
        tx, block, pbft = add_transaction_to_blockchain('hazard', request.user.username, payload)

        if block:
            hazard.blockchain_tx_hash = tx.tx_hash
            hazard.save()

        # Save DDQN decision record
        task_id = f"HAZ-{hazard.id}"
        DDQNDecision.objects.create(
            task_id=task_id,
            task_priority=task_priority,
            task_size=0.5,
            edge_server=edge_server,
            server_load=server_load,
            distance=5.0,
            network_latency=20.0,
            decision=ddqn_result['decision'],
            q_value_edge=ddqn_result['q_value_edge'],
            q_value_cloud=ddqn_result['q_value_cloud'],
            reward=ddqn_result['reward'],
            latency_result=ddqn_result['latency_result'],
            energy_result=ddqn_result['energy_result'],
        )

        log_audit(request.user, 'hazard_submit', f'Hazard reported at {location}. DDQN:{ddqn_result["decision"]}', request)

        messages.success(request, f'Hazard report submitted! DDQN processed via {ddqn_result["decision"]}. '
                                   f'TX Hash: {tx.tx_hash[:16]}...')
        return redirect('vehicles:dashboard')

    return render(request, 'vehicles/submit_hazard.html')


@login_required
def view_alerts_view(request):
    alerts = AlertNotification.objects.filter(recipient=request.user).order_by('-sent_at')
    broadcasts = BroadcastAlert.objects.order_by('-sent_at')[:20]
    # Mark all alerts as read
    alerts.filter(is_read=False).update(is_read=True)
    return render(request, 'vehicles/alerts.html', {
        'alerts': alerts,
        'broadcasts': broadcasts,
    })


@login_required
def send_message_view(request):
    if request.method == 'POST':
        content = request.POST.get('content', '').strip()
        priority = request.POST.get('priority', 'normal')
        task_type = request.POST.get('task_type', 'general')

        if not content:
            messages.error(request, 'Message content is required.')
            return render(request, 'vehicles/send_message.html')

        Message.objects.create(
            sender=request.user,
            content=content,
            priority=priority,
            task_type=task_type,
        )

        # Add to blockchain
        payload = {'sender': request.user.username, 'content': content, 'type': task_type}
        add_transaction_to_blockchain('message', request.user.username, payload)

        log_audit(request.user, 'data_access', f'Message sent: {task_type}', request)
        messages.success(request, 'Message sent and recorded on blockchain!')
        return redirect('vehicles:dashboard')

    return render(request, 'vehicles/send_message.html')


@login_required
def blockchain_history_view(request):
    from blockchain_module.models import Block, Transaction
    txs = Transaction.objects.filter(sender=request.user.username).order_by('-created_at')
    return render(request, 'vehicles/blockchain_history.html', {'transactions': txs})


@login_required
def my_hazards_view(request):
    hazards = HazardReport.objects.filter(reporter=request.user).order_by('-created_at')
    return render(request, 'vehicles/my_hazards.html', {'hazards': hazards})


# --- API --- #

@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def send_vehicle_data(request):
    """
    POST /api/send-data/
    Input: { "vehicle_id": "VH001", "speed": 45, "location": "17.3850,78.4867", "hazard": false }
    """
    try:
        data = request.data
        v_id = data.get('vehicle_id', 'UNKNOWN')
        speed = float(data.get('speed', 0))
        loc_str = data.get('location', '0,0')
        hazard_detected = data.get('hazard', False)

        try:
            lat, lng = map(float, loc_str.split(','))
        except:
            lat, lng = 17.3850, 78.4867

        # 1. Store Vehicle Data
        v_data = VehicleData.objects.create(
            vehicle_id=v_id,
            latitude=lat,
            longitude=lng,
            speed=speed,
            hazard_detected=hazard_detected
        )

        # 2. Trigger Alert if hazard
        if hazard_detected:
            # Find an admin user to assign as reporter
            admin_user = User.objects.filter(is_superuser=True).first()
            if admin_user:
                hr = HazardReport.objects.create(
                    reporter=admin_user,
                    message=f"AUTOTRIGGER: Hazard detected by {v_id}",
                    location=f"Lat:{lat}, Lng:{lng}",
                    latitude=lat,
                    longitude=lng,
                    severity='high',
                    status='pending'
                )
                # Notify all users (simulation)
                for u in User.objects.all():
                    AlertNotification.objects.create(hazard_report=hr, recipient=u)

        # 3. Simulate DDQN Task Generation
        priority = 'high' if hazard_detected else 'normal'
        priority_weight = {
            'critical': 1.0,
            'high': 0.75,
            'normal': 0.50,
            'low': 0.25
        }.get(priority, 0.5)

        # Simulate network delay (Bonus)
        delay = random.uniform(0.005, 0.1) # 5ms - 100ms
        
        from edge_computing.models import EdgeServer
        edge_server = EdgeServer.objects.filter(status='online').first()
        server_load = edge_server.load_percentage() if edge_server else 50.0

        ddqn_result = run_ddqn_decision(
            task_priority=priority,
            server_load=server_load,
            distance_km=random.uniform(1, 10),
            network_latency_ms=delay * 1000,
            task_size_mb=random.uniform(0.1, 2.0),
        )

        latency = ddqn_result['latency_result']
        # Reward formula: reward = (1 / latency) * priority_weight
        # To avoid division by zero or very small latency blowing up the reward:
        reward = (100.0 / (latency + 1.0)) * priority_weight

        # 4. Store DDQN Log
        DDQNLog.objects.create(
            task_id=f"AUTO-{v_id}-{v_data.id}",
            decision=ddqn_result['decision'],
            latency=latency,
            reward=reward
        )

        return Response({
            "status": "success",
            "message": "Data received",
            "decision": ddqn_result['decision'],
            "latency": latency,
            "reward": round(reward, 4)
        }, status=status.HTTP_201_CREATED)

    except Exception as e:
        return Response({"status": "error", "message": str(e)}, status=status.HTTP_400_BAD_REQUEST)


import random
