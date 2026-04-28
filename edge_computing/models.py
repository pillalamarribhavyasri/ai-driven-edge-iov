from django.db import models


class EdgeServer(models.Model):
    STATUS_CHOICES = [('online', 'Online'), ('offline', 'Offline'), ('overloaded', 'Overloaded')]
    name = models.CharField(max_length=100)
    server_id = models.CharField(max_length=20, unique=True)
    location = models.CharField(max_length=200)
    capacity = models.IntegerField(default=100)
    current_load = models.FloatField(default=0.0)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='online')
    ip_address = models.GenericIPAddressField(default='192.168.1.1')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def load_percentage(self):
        return (self.current_load / self.capacity) * 100 if self.capacity > 0 else 0

    def __str__(self):
        return f"{self.name} [{self.status}] Load:{self.load_percentage():.1f}%"


class DDQNDecision(models.Model):
    DECISION_CHOICES = [('EDGE', 'Edge Processing'), ('CLOUD', 'Cloud Offloading')]
    task_id = models.CharField(max_length=50)
    task_priority = models.CharField(max_length=10, choices=[('low','Low'),('normal','Normal'),('high','High'),('critical','Critical')])
    task_size = models.FloatField(help_text='Task size in MB')
    edge_server = models.ForeignKey(EdgeServer, on_delete=models.SET_NULL, null=True, blank=True)
    server_load = models.FloatField()
    distance = models.FloatField(help_text='Distance in km')
    network_latency = models.FloatField(help_text='Latency in ms')
    decision = models.CharField(max_length=10, choices=DECISION_CHOICES)
    q_value_edge = models.FloatField(default=0.0)
    q_value_cloud = models.FloatField(default=0.0)
    reward = models.FloatField(default=0.0)
    latency_result = models.FloatField(default=0.0, help_text='Actual latency ms')
    energy_result = models.FloatField(default=0.0, help_text='Energy in joules')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Task {self.task_id} → {self.decision} (Latency:{self.latency_result:.2f}ms)"


class SystemMetric(models.Model):
    edge_server = models.ForeignKey(EdgeServer, on_delete=models.CASCADE)
    cpu_usage = models.FloatField()
    memory_usage = models.FloatField()
    network_bandwidth = models.FloatField()
    tasks_processed = models.IntegerField(default=0)
    avg_latency = models.FloatField(default=0.0)
    energy_consumed = models.FloatField(default=0.0)
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-recorded_at']

    def __str__(self):
        return f"Metric@{self.edge_server.name} CPU:{self.cpu_usage}%"
