from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
import uuid, random

from .models import Task, CloudServer, OrchestrationLog
from edge_computing.ddqn_engine import run_ddqn_decision
from edge_computing.models import EdgeServer, DDQNDecision
from blockchain_module.blockchain_service import add_transaction_to_blockchain


@login_required
def task_list_view(request):
    tasks = Task.objects.filter(owner=request.user).order_by('-created_at')
    return render(request, 'task_offloading/task_list.html', {'tasks': tasks})


@login_required
def submit_task_view(request):
    if request.method == 'POST':
        task_type = request.POST.get('task_type', 'general')
        priority = request.POST.get('priority', 'normal')
        data_size = float(request.POST.get('data_size', 1.0))
        cpu_required = float(request.POST.get('cpu_required', 10.0))

        # Get best edge server
        edge_server = EdgeServer.objects.filter(status='online').order_by('current_load').first()
        server_load = edge_server.load_percentage() if edge_server else random.uniform(30, 80)
        distance_km = random.uniform(1, 20)
        network_latency = random.uniform(10, 50)

        # DDQN decision
        ddqn_result = run_ddqn_decision(
            task_priority=priority,
            server_load=server_load,
            distance_km=distance_km,
            network_latency_ms=network_latency,
            task_size_mb=data_size,
        )

        decision = ddqn_result['decision']
        offload_target = 'edge' if decision == 'EDGE' else 'cloud'

        task_id = f"TASK-{uuid.uuid4().hex[:10].upper()}"

        task = Task.objects.create(
            task_id=task_id,
            owner=request.user,
            task_type=task_type,
            priority=priority,
            data_size=data_size,
            cpu_required=cpu_required,
            status='processing',
            offload_target=offload_target,
            ddqn_decision=decision,
            latency=ddqn_result['latency_result'],
            energy=ddqn_result['energy_result'],
        )

        # Set to completed after processing
        task.status = 'completed'
        task.completed_at = timezone.now()
        task.save()

        # Save DDQN decision
        DDQNDecision.objects.create(
            task_id=task_id,
            task_priority=priority,
            task_size=data_size,
            edge_server=edge_server,
            server_load=server_load,
            distance=distance_km,
            network_latency=network_latency,
            decision=decision,
            q_value_edge=ddqn_result['q_value_edge'],
            q_value_cloud=ddqn_result['q_value_cloud'],
            reward=ddqn_result['reward'],
            latency_result=ddqn_result['latency_result'],
            energy_result=ddqn_result['energy_result'],
        )

        # Orchestration log
        OrchestrationLog.objects.create(
            task=task,
            action=f"Task offloaded to {offload_target.upper()} via DDQN decision",
            notes=f"Q_edge:{ddqn_result['q_value_edge']} Q_cloud:{ddqn_result['q_value_cloud']} "
                  f"Latency:{ddqn_result['latency_result']}ms Energy:{ddqn_result['energy_result']}J"
        )

        # Blockchain record
        payload = {
            'task_id': task_id,
            'type': task_type,
            'priority': priority,
            'offload_target': offload_target,
            'ddqn_decision': decision,
            'latency': ddqn_result['latency_result'],
            'energy': ddqn_result['energy_result'],
        }
        add_transaction_to_blockchain('task', request.user.username, payload)

        messages.success(request, f"Task {task_id} → {offload_target.upper()} ({decision}). "
                                   f"Latency: {ddqn_result['latency_result']}ms | "
                                   f"Energy: {ddqn_result['energy_result']}J")
        return redirect('tasks:list')

    return render(request, 'task_offloading/submit_task.html')


@login_required
def task_detail_view(request, task_id):
    task = Task.objects.get(task_id=task_id, owner=request.user)
    logs = OrchestrationLog.objects.filter(task=task)
    return render(request, 'task_offloading/task_detail.html', {'task': task, 'logs': logs})
