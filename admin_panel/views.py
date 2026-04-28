from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.db.models import Count, Avg
from django.utils import timezone

from vehicles.models import VehicleProfile, HazardReport, AlertNotification
from edge_computing.models import EdgeServer, DDQNDecision, SystemMetric
from blockchain_module.models import Block, Transaction
from task_offloading.models import Task
from security_module.models import SecurityAuditLog
from .models import SystemNode, BroadcastAlert
from edge_computing.ddqn_engine import get_system_performance_stats
import threading
from vehicles.management.commands.simulate_iov_data import run_simulation_loop

# Global Simulator Control
SIMULATOR_THREAD = None
SIMULATOR_STOP_EVENT = threading.Event()


def admin_required(func):
    """Decorator: only allow admin users or superusers."""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('vehicles:login')
        
        # Check if superuser (bypass profile check)
        if request.user.is_superuser:
            return func(request, *args, **kwargs)
            
        profile = getattr(request.user, 'vehicle_profile', None)
        if not profile or profile.role != 'admin':
            messages.error(request, 'Admin access required.')
            return redirect('vehicles:dashboard')
        return func(request, *args, **kwargs)
    wrapper.__name__ = func.__name__
    return wrapper


@admin_required
def admin_dashboard_view(request):
    # Stats
    total_users = VehicleProfile.objects.filter(role='user').count()
    total_hazards = HazardReport.objects.count()
    pending_hazards = HazardReport.objects.filter(status='pending').count()
    total_blocks = Block.objects.count()
    total_txs = Transaction.objects.count()
    edge_servers = EdgeServer.objects.all()
    system_nodes = SystemNode.objects.all()
    perf_stats = get_system_performance_stats()
    recent_audit = SecurityAuditLog.objects.order_by('-timestamp')[:10]

    # Task distribution
    edge_tasks = Task.objects.filter(offload_target='edge').count()
    cloud_tasks = Task.objects.filter(offload_target='cloud').count()

    # DDQN stats
    total_decisions = DDQNDecision.objects.count()
    avg_latency = DDQNDecision.objects.aggregate(avg=Avg('latency_result'))['avg'] or 0
    avg_energy = DDQNDecision.objects.aggregate(avg=Avg('energy_result'))['avg'] or 0

    context = {
        'total_users': total_users,
        'total_hazards': total_hazards,
        'pending_hazards': pending_hazards,
        'total_blocks': total_blocks,
        'total_txs': total_txs,
        'edge_servers': edge_servers,
        'system_nodes': system_nodes,
        'perf_stats': perf_stats,
        'recent_audit': recent_audit,
        'edge_tasks': edge_tasks,
        'cloud_tasks': cloud_tasks,
        'total_decisions': total_decisions,
        'avg_latency': round(avg_latency, 2),
        'avg_energy': round(avg_energy, 4),
    }
    return render(request, 'admin_panel/dashboard.html', context)


@admin_required
def user_list_view(request):
    profiles = VehicleProfile.objects.select_related('user').all()
    return render(request, 'admin_panel/user_list.html', {'profiles': profiles})


@admin_required
def hazard_list_view(request):
    status_filter = request.GET.get('status', 'all')
    hazards = HazardReport.objects.select_related('reporter').order_by('-created_at')
    if status_filter != 'all':
        hazards = hazards.filter(status=status_filter)
    return render(request, 'admin_panel/hazard_list.html', {
        'hazards': hazards, 'status_filter': status_filter
    })


@admin_required
def approve_hazard_view(request, hazard_id):
    hazard = get_object_or_404(HazardReport, id=hazard_id)
    if request.method == 'POST':
        action = request.POST.get('action')
        admin_notes = request.POST.get('admin_notes', '')
        hazard.admin_notes = admin_notes

        if action == 'approve':
            hazard.status = 'approved'
            hazard.save()

            # Broadcast to all users
            all_users = User.objects.filter(vehicle_profile__role='user')
            for user in all_users:
                AlertNotification.objects.get_or_create(
                    hazard_report=hazard,
                    recipient=user,
                )
            hazard.is_broadcasted = True
            hazard.save()

            BroadcastAlert.objects.create(
                title=f"⚠️ Hazard Alert: {hazard.location}",
                message=hazard.message,
                severity='critical' if hazard.severity in ['high','critical'] else 'warning',
                sent_by=request.user.username,
                recipient_count=all_users.count(),
            )

            messages.success(request, f'Hazard #{hazard_id} approved and broadcasted to {all_users.count()} users.')

        elif action == 'reject':
            hazard.status = 'rejected'
            hazard.save()
            messages.warning(request, f'Hazard #{hazard_id} rejected.')

        return redirect('admin_panel:hazard_list')

    return render(request, 'admin_panel/approve_hazard.html', {'hazard': hazard})


@admin_required
def blockchain_view(request):
    blocks = Block.objects.order_by('-index')[:30]
    txs = Transaction.objects.order_by('-created_at')[:30]
    return render(request, 'admin_panel/blockchain.html', {'blocks': blocks, 'txs': txs})


@admin_required
def performance_view(request):
    perf_stats = get_system_performance_stats()
    edge_servers = EdgeServer.objects.all()
    recent_decisions = DDQNDecision.objects.order_by('-created_at')[:20]
    metrics = SystemMetric.objects.order_by('-recorded_at')[:20]

    avg_latency = DDQNDecision.objects.aggregate(avg=Avg('latency_result'))['avg'] or 0
    avg_energy = DDQNDecision.objects.aggregate(avg=Avg('energy_result'))['avg'] or 0

    context = {
        'perf_stats': perf_stats,
        'edge_servers': edge_servers,
        'recent_decisions': recent_decisions,
        'metrics': metrics,
        'avg_latency': round(avg_latency, 2),
        'avg_energy': round(avg_energy, 4),
    }
    return render(request, 'admin_panel/performance.html', context)


@admin_required
def node_management_view(request):
    if request.method == 'POST':
        name = request.POST.get('name', '')
        node_type = request.POST.get('node_type', 'edge')
        ip = request.POST.get('ip_address', '127.0.0.1')
        location = request.POST.get('location', '')
        SystemNode.objects.create(name=name, node_type=node_type, ip_address=ip, location=location)
        messages.success(request, f'Node "{name}" added.')
        return redirect('admin_panel:nodes')

    nodes = SystemNode.objects.all()
    return render(request, 'admin_panel/nodes.html', {'nodes': nodes})


@admin_required
def audit_log_view(request):
    logs = SecurityAuditLog.objects.order_by('-timestamp')[:100]
    return render(request, 'admin_panel/audit_log.html', {'logs': logs})


@admin_required
def broadcast_view(request):
    if request.method == 'POST':
        title = request.POST.get('title', '')
        msg = request.POST.get('message', '')
        severity = request.POST.get('severity', 'warning')

        all_users = User.objects.filter(vehicle_profile__role='user')

        # Create dummy hazard for broadcast or direct broadcast
        BroadcastAlert.objects.create(
            title=title,
            message=msg,
            severity=severity,
            sent_by=request.user.username,
            recipient_count=all_users.count(),
        )
        messages.success(request, f'Broadcast sent to {all_users.count()} users!')
        return redirect('admin_panel:dashboard')

    return render(request, 'admin_panel/broadcast.html')


# --- AJAX Endpoints for Real-time Dashboard --- #

from vehicles.models import VehicleData
from task_offloading.models import DDQNLog

@admin_required
def get_simulation_data(request):
    """Returns data for live feeds and graphs."""
    # 1. Live Vehicle Feed (Last 15)
    live_vehicles = VehicleData.objects.all()[:15]
    vehicle_list = []
    for v in live_vehicles:
        vehicle_list.append({
            'vehicle_id': v.vehicle_id,
            'speed': round(v.speed, 1),
            'location': f"{v.latitude:.4f}, {v.longitude:.4f}",
            'hazard': v.hazard_detected,
            'time': v.timestamp.strftime('%H:%M:%S')
        })

    # 2. DDQN Reward Graph (Last 20)
    ddqn_logs = DDQNLog.objects.all()[:20]
    reward_data = []
    for log in reversed(ddqn_logs): # chronological for graph
        reward_data.append({
            'task_id': log.task_id,
            'decision': log.decision,
            'reward': round(log.reward, 4),
            'latency': round(log.latency, 2),
            'timestamp': log.timestamp.strftime('%H:%M:%S')
        })

    # 3. System Activity (Mix of everything)
    activity = []
    hazards = HazardReport.objects.order_by('-created_at')[:5]
    for h in hazards:
        activity.append({
            'type': 'hazard',
            'msg': f"New Hazard at {h.location} ({h.severity})",
            'time': h.created_at.strftime('%H:%M:%S')
        })
    
    tasks = Task.objects.order_by('-created_at')[:5]
    for t in tasks:
        activity.append({
            'type': 'task',
            'msg': f"Task {t.task_id} {t.status} @ {t.offload_target.upper()}",
            'time': t.created_at.strftime('%H:%M:%S')
        })
    
    # Sort activity by time (proxy)
    activity = sorted(activity, key=lambda x: x['time'], reverse=True)[:10]

    # Node stats (Simulated CPU/Delay)
    nodes = []
    for node in SystemNode.objects.all():
        nodes.append({
            'name': node.name,
            'cpu': random.randint(15, 85),
            'delay': random.randint(5, 45) if node.node_type == 'edge' else random.randint(60, 150),
            'status': 'LIVE' if random.random() > 0.1 else 'MAINTENANCE'
        })


    return JsonResponse({
        'vehicles': vehicle_list,
        'rewards': reward_data,
        'activity': activity,
        'nodes': nodes,
        'is_sim_running': SIMULATOR_THREAD is not None and SIMULATOR_THREAD.is_alive()
    })


@admin_required
def toggle_simulation(request):
    """Starts or stops the background simulation thread."""
    global SIMULATOR_THREAD, SIMULATOR_STOP_EVENT
    
    action = request.GET.get('action')
    
    if action == 'start':
        if SIMULATOR_THREAD is None or not SIMULATOR_THREAD.is_alive():
            SIMULATOR_STOP_EVENT.clear()
            SIMULATOR_THREAD = threading.Thread(
                target=run_simulation_loop, 
                args=(SIMULATOR_STOP_EVENT,),
                daemon=True
            )
            SIMULATOR_THREAD.start()
            return JsonResponse({'status': 'running'})
        else:
            return JsonResponse({'status': 'already_running'})
            
    elif action == 'stop':
        if SIMULATOR_THREAD and SIMULATOR_THREAD.is_alive():
            SIMULATOR_STOP_EVENT.set()
            return JsonResponse({'status': 'stopping'})
        else:
            return JsonResponse({'status': 'already_stopped'})
            
    return JsonResponse({'status': 'invalid_action'}, status=400)


import random
