from django.db import models
from django.contrib.auth.models import User


class VehicleProfile(models.Model):
    ROLE_CHOICES = [('user', 'User'), ('admin', 'Admin')]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='vehicle_profile')
    vehicle_id = models.CharField(max_length=20, unique=True)
    vehicle_type = models.CharField(max_length=50, default='Car')
    location = models.CharField(max_length=200, blank=True)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='user')
    is_active = models.BooleanField(default=True)
    registered_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.vehicle_id} ({self.user.username})"


class HazardReport(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    SEVERITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]

    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='hazard_reports')
    message = models.TextField()
    location = models.CharField(max_length=300)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES, default='medium')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    admin_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_broadcasted = models.BooleanField(default=False)
    blockchain_tx_hash = models.CharField(max_length=64, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Hazard@{self.location} by {self.reporter.username} [{self.status}]"


class AlertNotification(models.Model):
    hazard_report = models.ForeignKey(HazardReport, on_delete=models.CASCADE, related_name='alerts')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_alerts')
    is_read = models.BooleanField(default=False)
    sent_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Alert to {self.recipient.username} for {self.hazard_report}"


class Message(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    content = models.TextField()
    task_type = models.CharField(max_length=50, default='general')
    priority = models.CharField(max_length=10, choices=[('low','Low'),('normal','Normal'),('high','High')], default='normal')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Message from {self.sender.username} [{self.priority}]"


class VehicleData(models.Model):
    vehicle_id = models.CharField(max_length=20)
    latitude = models.FloatField()
    longitude = models.FloatField()
    speed = models.FloatField()
    hazard_detected = models.BooleanField(default=False)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']
        verbose_name_plural = "Vehicle Data"

    def __str__(self):
        return f"{self.vehicle_id} @ {self.timestamp}"
