from django.db import models
from django.contrib.auth.models import User


class Task(models.Model):
    STATUS_CHOICES = [
        ('queued', 'Queued'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    OFFLOAD_CHOICES = [
        ('vehicle', 'Vehicle'),
        ('edge', 'Edge Server'),
        ('cloud', 'Cloud Server'),
    ]
    task_id = models.CharField(max_length=50, unique=True)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tasks')
    task_type = models.CharField(max_length=50)
    priority = models.CharField(max_length=10, choices=[('low','Low'),('normal','Normal'),('high','High'),('critical','Critical')], default='normal')
    data_size = models.FloatField(default=1.0, help_text='MB')
    cpu_required = models.FloatField(default=10.0, help_text='% CPU')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='queued')
    offload_target = models.CharField(max_length=10, choices=OFFLOAD_CHOICES, default='edge')
    ddqn_decision = models.CharField(max_length=10, default='EDGE')
    latency = models.FloatField(null=True, blank=True, help_text='ms')
    energy = models.FloatField(null=True, blank=True, help_text='J')
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Task {self.task_id} [{self.status}] → {self.offload_target}"


class CloudServer(models.Model):
    name = models.CharField(max_length=100)
    region = models.CharField(max_length=100)
    capacity = models.IntegerField(default=1000)
    current_load = models.FloatField(default=0.0)
    latency_base = models.FloatField(default=50.0, help_text='Base latency ms')
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} ({self.region})"


class OrchestrationLog(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='orchestration_logs')
    action = models.CharField(max_length=200)
    performed_by = models.CharField(max_length=100, default='DDQN-Orchestrator')
    timestamp = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"Orch: {self.action} for {self.task.task_id}"


class DDQNLog(models.Model):
    task_id = models.CharField(max_length=50)
    decision = models.CharField(max_length=10, choices=[('EDGE', 'Edge'), ('CLOUD', 'Cloud')])
    latency = models.FloatField()
    reward = models.FloatField()
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"DDQN Log {self.task_id} - Reward: {self.reward}"
