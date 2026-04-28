from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib import messages
import random

from .models import EdgeServer, DDQNDecision, SystemMetric
from .ddqn_engine import run_ddqn_decision, get_system_performance_stats


@login_required
def edge_dashboard_view(request):
    servers = EdgeServer.objects.all()
    recent_decisions = DDQNDecision.objects.order_by('-created_at')[:20]
    perf_stats = get_system_performance_stats()

    # Aggregate stats
    total_decisions = DDQNDecision.objects.count()
    edge_count = DDQNDecision.objects.filter(decision='EDGE').count()
    cloud_count = DDQNDecision.objects.filter(decision='CLOUD').count()

    context = {
        'servers': servers,
        'recent_decisions': recent_decisions,
        'perf_stats': perf_stats,
        'total_decisions': total_decisions,
        'edge_count': edge_count,
        'cloud_count': cloud_count,
    }
    return render(request, 'edge_computing/edge_dashboard.html', context)


@login_required
def run_ddqn_view(request):
    """Run DDQN decision for a manual task."""
    if request.method == 'POST':
        task_priority = request.POST.get('task_priority', 'normal')
        server_load = float(request.POST.get('server_load', 50))
        distance_km = float(request.POST.get('distance_km', 5))
        network_latency = float(request.POST.get('network_latency', 20))
        task_size = float(request.POST.get('task_size', 1.0))

        result = run_ddqn_decision(task_priority, server_load, distance_km, network_latency, task_size)

        edge_server = EdgeServer.objects.filter(status='online').first()
        task_id = f"MANUAL-{request.user.id}-{random.randint(1000,9999)}"

        DDQNDecision.objects.create(
            task_id=task_id,
            task_priority=task_priority,
            task_size=task_size,
            edge_server=edge_server,
            server_load=server_load,
            distance=distance_km,
            network_latency=network_latency,
            decision=result['decision'],
            q_value_edge=result['q_value_edge'],
            q_value_cloud=result['q_value_cloud'],
            reward=result['reward'],
            latency_result=result['latency_result'],
            energy_result=result['energy_result'],
        )

        messages.success(request, f"DDQN Decision: {result['decision']} | Latency: {result['latency_result']}ms | "
                                   f"Energy: {result['energy_result']}J | Reward: {result['reward']}")
        return redirect('edge:dashboard')

    servers = EdgeServer.objects.filter(status='online')
    return render(request, 'edge_computing/run_ddqn.html', {'servers': servers})


@login_required
def system_metrics_view(request):
    metrics = SystemMetric.objects.order_by('-recorded_at')[:50]
    return render(request, 'edge_computing/metrics.html', {'metrics': metrics})


def api_performance_view(request):
    """API endpoint for live performance chart data."""
    stats = get_system_performance_stats()
    decisions = list(DDQNDecision.objects.order_by('-created_at')[:10].values(
        'decision', 'latency_result', 'energy_result', 'reward', 'created_at'
    ))
    for d in decisions:
        d['created_at'] = d['created_at'].strftime('%H:%M:%S')
    return JsonResponse({'stats': stats, 'decisions': decisions})
