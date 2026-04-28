from django.db import models


class SystemNode(models.Model):
    NODE_TYPE_CHOICES = [('edge', 'Edge Server'), ('cloud', 'Cloud Server'), ('vehicle', 'Vehicle Node')]
    STATUS_CHOICES = [('online', 'Online'), ('offline', 'Offline'), ('maintenance', 'Maintenance')]
    name = models.CharField(max_length=100)
    node_type = models.CharField(max_length=10, choices=NODE_TYPE_CHOICES)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='online')
    ip_address = models.GenericIPAddressField(default='127.0.0.1')
    location = models.CharField(max_length=200, blank=True)
    cpu_load = models.FloatField(default=0.0)
    memory_load = models.FloatField(default=0.0)
    uptime_hours = models.FloatField(default=0.0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} [{self.node_type.upper()}] - {self.status}"


class BroadcastAlert(models.Model):
    title = models.CharField(max_length=200)
    message = models.TextField()
    severity = models.CharField(max_length=10, choices=[
        ('info','Info'),('warning','Warning'),('critical','Critical')
    ], default='warning')
    sent_by = models.CharField(max_length=100)
    sent_at = models.DateTimeField(auto_now_add=True)
    recipient_count = models.IntegerField(default=0)

    def __str__(self):
        return f"Broadcast: {self.title} [{self.severity}]"
